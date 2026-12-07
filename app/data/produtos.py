import sqlite3
from contextlib import contextmanager


@contextmanager
def conectar(banco):
    conexao = sqlite3.connect(banco)
    try:
        conexao.row_factory = sqlite3.Row
        conexao.execute("PRAGMA foreign_keys = ON")
        with conexao:
            yield conexao
    finally:
        conexao.close()


def listar(banco):
    with conectar(banco) as conexao:
        return conexao.execute("SELECT * FROM Produtos ORDER BY nome, id_produto").fetchall()


def buscar(banco, id_produto):
    with conectar(banco) as conexao:
        return conexao.execute("SELECT * FROM Produtos WHERE id_produto = ?", (id_produto,)).fetchone()


def buscar_com_historico(conexao, id_produto):
    return conexao.execute(
        """SELECT p.*, EXISTS (SELECT 1 FROM Aproveitamentos a
           WHERE a.id_produto = p.id_produto) AS tem_historico
           FROM Produtos p WHERE p.id_produto = ?""", (id_produto,)
    ).fetchone()


def editar(banco, id_produto, formulario, validar_edicao):
    with conectar(banco) as conexao:
        conexao.execute("BEGIN IMMEDIATE")
        produto = buscar_com_historico(conexao, id_produto)
        if produto is None:
            return False
        valores = validar_edicao(formulario, produto)
        conexao.execute("UPDATE Produtos SET nome=?, quantidade=?, unidade=?, data_validade=? WHERE id_produto=?", (*valores, id_produto))
        return True


def salvar(banco, valores, id_produto=None):
    with conectar(banco) as conexao:
        if id_produto:
            cursor = conexao.execute("UPDATE Produtos SET nome=?, quantidade=?, unidade=?, data_validade=? WHERE id_produto=?", (*valores, id_produto))
            return cursor.rowcount > 0
        conexao.execute("INSERT INTO Produtos (nome, quantidade, unidade, data_validade) VALUES (?, ?, ?, ?)", valores)
        return True


def excluir(banco, id_produto):
    try:
        with conectar(banco) as conexao:
            cursor = conexao.execute("DELETE FROM Produtos WHERE id_produto = ?", (id_produto,))
            return "excluido" if cursor.rowcount else "ausente"
    except sqlite3.IntegrityError:
        return "historico"
