from pathlib import Path
import os
import secrets
import hmac
from datetime import timedelta

from flask import Flask, abort, redirect, request, session, url_for
from werkzeug.middleware.proxy_fix import ProxyFix

from app.data.database import init_db
from app.routes import pages
from app.data import autenticacao


def create_app(config=None):
    app = Flask(__name__, instance_relative_config=True)
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    chave = os.environ.get("MARMITAS_SECRET_KEY")
    remoto = os.environ.get("MARMITAS_HTTPS") == "1"
    proxy = os.environ.get("MARMITAS_PROXY") == "1"
    if proxy and not remoto:
        raise RuntimeError("O proxy só pode ser ativado com MARMITAS_HTTPS=1.")
    if proxy:
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)
    if remoto and (not chave or len(chave) < 32):
        raise RuntimeError("Em HTTPS configure MARMITAS_SECRET_KEY com pelo menos 32 caracteres.")
    if not chave:
        arquivo = Path(app.instance_path) / "secret.key"
        try:
            with arquivo.open("x", encoding="utf-8") as f:
                f.write(secrets.token_hex(32))
        except FileExistsError:
            pass
        chave = arquivo.read_text(encoding="utf-8").strip()
    if len(chave) < 32:
        raise RuntimeError("A chave secreta deve ter pelo menos 32 caracteres.")
    app.secret_key = chave
    app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
                      SESSION_COOKIE_SECURE=remoto, SESSION_REFRESH_EACH_REQUEST=False,
                      PERMANENT_SESSION_LIFETIME=timedelta(hours=1))
    app.config["DATABASE"] = str(Path(app.instance_path) / "estoque.sqlite3")
    if config:
        app.config.update(config)
    init_db(app.config["DATABASE"])

    @app.before_request
    def proteger():
        if remoto and not request.is_secure:
            abort(403, "É necessário usar HTTPS.")
        if request.endpoint is None:
            return
        if request.endpoint == "static":
            return
        if request.endpoint not in ("pages.login", "pages.health", "pages.favicon"):
            token = session.get("auth_token")
            if not token or not autenticacao.sessao_valida(app.config["DATABASE"], token):
                session.pop("auth_token", None)
                return redirect(url_for("pages.login"))
        if request.method in ("POST", "PUT", "PATCH", "DELETE"):
            enviado = request.form.get("csrf_token", "")
            esperado = session.get("csrf_token", "")
            if not esperado or len(enviado) > 256 or not hmac.compare_digest(esperado.encode(), enviado.encode()):
                abort(400, "Token de segurança inválido ou expirado.")

    @app.after_request
    def impedir_cache_login(response):
        if request.endpoint == "pages.login":
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.context_processor
    def csrf_contexto():
        if "csrf_token" not in session:
            session["csrf_token"] = secrets.token_urlsafe(32)
        return {"csrf_token": session["csrf_token"]}

    app.register_blueprint(pages)
    return app
