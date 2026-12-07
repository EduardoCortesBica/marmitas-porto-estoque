"""Ponto de entrada WSGI; configure as variáveis antes de importar."""
from app import create_app

application = create_app()
