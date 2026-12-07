from werkzeug.security import generate_password_hash
from app.data.produtos import conectar


def criar_usuario(banco, nome, senha):
    nome = nome.strip()
    if not nome:
        raise ValueError("Informe um nome de usuário.")
    if len(senha) < 12:
        raise ValueError("A senha deve ter pelo menos 12 caracteres.")
    senha_hash = generate_password_hash(senha, method="scrypt")
    with conectar(banco) as db:
        db.execute("INSERT INTO Usuarios (nome_usuario, senha_hash) VALUES (?, ?)", (nome, senha_hash))
