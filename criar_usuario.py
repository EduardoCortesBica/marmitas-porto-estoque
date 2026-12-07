import getpass
import sqlite3

from app import create_app
from app.services.autenticacao import criar_usuario


def main():
    nome = input("Nome de usuário: ")
    senha = getpass.getpass("Senha (mínimo de 12 caracteres): ")
    confirmacao = getpass.getpass("Confirme a senha: ")
    if senha != confirmacao:
        print("As senhas não coincidem.")
        return
    try:
        criar_usuario(create_app().config["DATABASE"], nome, senha)
    except ValueError as erro:
        print(erro)
    except sqlite3.IntegrityError:
        print("Este nome de usuário já existe.")
    else:
        print("Usuário criado com sucesso.")


if __name__ == "__main__":
    main()
