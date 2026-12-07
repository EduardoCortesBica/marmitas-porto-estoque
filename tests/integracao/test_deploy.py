import importlib
import os
import sys
import tempfile
import unittest
from unittest.mock import patch

from app import create_app
from app.data.produtos import conectar


class TestDeploy(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.banco = os.path.join(self.temp.name, "teste.sqlite3")
        self.ambiente = {"MARMITAS_SECRET_KEY": "chave-isolada-de-teste-com-mais-de-32-caracteres",
                         "MARMITAS_HTTPS": "0", "MARMITAS_PROXY": "0"}

    def criar_app(self, **ambiente):
        with patch.dict(os.environ, {**self.ambiente, **ambiente}):
            return create_app({"TESTING": True, "DATABASE": self.banco})

    def test_health_publico_e_banco_indisponivel(self):
        app = self.criar_app()
        cliente = app.test_client()
        resposta = cliente.get("/health")
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.get_json(), {"status": "ok"})
        with conectar(self.banco) as db:
            db.execute("DROP TABLE Produtos")
        resposta = cliente.get("/health")
        self.assertEqual(resposta.status_code, 503)
        self.assertEqual(resposta.get_json(), {"status": "indisponível"})
        self.assertNotIn(self.banco, resposta.get_data(as_text=True))

    def test_health_nao_cria_banco_ausente(self):
        app = self.criar_app()
        ausente = os.path.join(self.temp.name, "ausente.sqlite3")
        app.config["DATABASE"] = ausente
        self.assertEqual(app.test_client().get("/health").status_code, 503)
        self.assertFalse(os.path.exists(ausente))

    def test_proxy_https_cookie_csrf_e_ip(self):
        app = self.criar_app(MARMITAS_HTTPS="1", MARMITAS_PROXY="1")
        cliente = app.test_client()
        self.assertEqual(cliente.get("/login").status_code, 403)
        cabecalhos = {"X-Forwarded-Proto": "https", "X-Forwarded-For": "198.51.100.2, 203.0.113.7"}
        resposta = cliente.get("/login", headers=cabecalhos)
        self.assertEqual(resposta.status_code, 200)
        cookie = resposta.headers["Set-Cookie"]
        self.assertIn("Secure", cookie)
        self.assertIn("HttpOnly", cookie)
        self.assertIn("SameSite=Lax", cookie)
        self.assertEqual(cliente.post("/login", headers=cabecalhos).status_code, 400)
        with cliente.session_transaction() as sessao:
            token = sessao["csrf_token"]
        cliente.post("/login", data={"csrf_token": token, "nome_usuario": "inexistente", "senha": "x"}, headers=cabecalhos)
        with conectar(self.banco) as db:
            self.assertEqual(db.execute("SELECT origem FROM TentativasLogin").fetchone()[0], "203.0.113.7")
        self.assertEqual(cliente.get("/health", headers=cabecalhos).status_code, 200)
        self.assertEqual(cliente.get("/produtos", headers=cabecalhos).status_code, 302)

    def test_proxy_desligado_ignora_cabecalho(self):
        cliente = self.criar_app().test_client()
        cliente.get("/login")
        with cliente.session_transaction() as sessao:
            token = sessao["csrf_token"]
        cliente.post("/login", data={"csrf_token": token, "nome_usuario": "x", "senha": "x"},
                     headers={"X-Forwarded-For": "203.0.113.7"})
        with conectar(self.banco) as db:
            self.assertEqual(db.execute("SELECT origem FROM TentativasLogin").fetchone()[0], "127.0.0.1")

    def test_proxy_exige_https(self):
        with self.assertRaises(RuntimeError):
            self.criar_app(MARMITAS_PROXY="1")

    def test_wsgi_exporta_aplicacao(self):
        sys.modules.pop("wsgi", None)
        with patch("app.create_app", return_value=object()) as fabrica:
            modulo = importlib.import_module("wsgi")
            self.assertIs(modulo.application, fabrica.return_value)
        sys.modules.pop("wsgi", None)
