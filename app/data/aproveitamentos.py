from app.data.produtos import conectar


def registrar(banco, id_produto, quantidade, descricao, hoje, validar_produto):
    """Confere o estoque e grava as duas alterações na mesma transação."""
    with conectar(banco) as conexao:
        conexao.execute("BEGIN IMMEDIATE")
        produto = conexao.execute(
            "SELECT * FROM Produtos WHERE id_produto = ?", (id_produto,)
        ).fetchone()
        validar_produto(produto, quantidade, hoje)
        conexao.execute(
            "UPDATE Produtos SET quantidade = quantidade - ? WHERE id_produto = ?",
            (quantidade, id_produto),
        )
        conexao.execute(
            "INSERT INTO Aproveitamentos (id_produto, quantidade, data_aproveitamento, descricao) VALUES (?, ?, ?, ?)",
            (id_produto, quantidade, hoje.isoformat(), descricao),
        )


def listar(banco):
    with conectar(banco) as conexao:
        return conexao.execute(
            """SELECT a.*, p.nome, p.unidade FROM Aproveitamentos a
               JOIN Produtos p ON p.id_produto = a.id_produto
               ORDER BY a.data_aproveitamento DESC, a.id_aproveitamento DESC"""
        ).fetchall()
