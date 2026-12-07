from pathlib import Path
import secrets

from flask import Flask

from app.data.database import init_db
from app.routes import pages


def create_app():
    app = Flask(__name__, instance_relative_config=True)
    app.secret_key = secrets.token_hex(32)
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    app.config["DATABASE"] = str(Path(app.instance_path) / "estoque.sqlite3")
    init_db(app.config["DATABASE"])
    app.register_blueprint(pages)
    return app
