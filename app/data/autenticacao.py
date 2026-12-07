import hashlib
import time
import secrets
from werkzeug.security import check_password_hash
from app.data.produtos import conectar


def hash_token(token):
    return hashlib.sha256(token.encode()).hexdigest()


def autenticar(banco, nome, senha, origem):
    agora = int(time.time())
    with conectar(banco) as db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("DELETE FROM TentativasLogin WHERE inicio_janela < ? AND bloqueado_ate <= ?", (agora - 900, agora))
        tentativa = db.execute("SELECT * FROM TentativasLogin WHERE origem = ?", (origem,)).fetchone()
        if tentativa and tentativa["bloqueado_ate"] > agora:
            return None, True
        usuario = db.execute("SELECT * FROM Usuarios WHERE nome_usuario = ?", (nome,)).fetchone()
        valida = usuario is not None and usuario["senha_hash"].startswith("scrypt:") and check_password_hash(usuario["senha_hash"], senha)
        if not valida:
            falhas = (tentativa["falhas"] if tentativa and tentativa["inicio_janela"] > agora - 900 else 0) + 1
            bloqueio = agora + 900 if falhas >= 5 else 0
            db.execute("INSERT OR REPLACE INTO TentativasLogin VALUES (?, ?, ?, ?)", (origem, falhas, bloqueio, agora if not tentativa or tentativa["inicio_janela"] <= agora - 900 else tentativa["inicio_janela"]))
            return None, bool(bloqueio)
        db.execute("DELETE FROM TentativasLogin WHERE origem = ?", (origem,))
        db.execute("DELETE FROM Sessoes WHERE expira_em <= ?", (agora,))
        token = secrets.token_urlsafe(32)
        db.execute("INSERT INTO Sessoes VALUES (?, ?, ?)", (hash_token(token), usuario["id_usuario"], agora + 3600))
        return token, False


def sessao_valida(banco, token):
    if not isinstance(token, str) or len(token) > 128:
        return False
    with conectar(banco) as db:
        return db.execute("SELECT 1 FROM Sessoes WHERE token_hash = ? AND expira_em > ?", (hash_token(token), int(time.time()))).fetchone() is not None


def encerrar(banco, token):
    if isinstance(token, str):
        with conectar(banco) as db:
            db.execute("DELETE FROM Sessoes WHERE token_hash = ?", (hash_token(token),))
