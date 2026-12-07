import os
import re
import tempfile
import unittest
from datetime import date, timedelta
from unittest.mock import patch

from werkzeug.security import check_password_hash
from app import create_app
from app.data.produtos import conectar
from app.services.autenticacao import criar_usuario


class TestSistema(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.banco = os.path.join(self.temp.name, "teste.sqlite3")
        with patch.dict(os.environ, {"MARMITAS_SECRET_KEY": "chave-de-teste-isolada-com-mais-de-32-caracteres", "MARMITAS_HTTPS": "0"}):
            self.app = create_app({"TESTING": True, "DATABASE": self.banco})
        self.cliente = self.app.test_client()
        criar_usuario(self.banco, "admin", "senha de teste longa")
        self.dados = {"nome": "Arroz", "quantidade": "10", "unidade": "kg",
                      "data_validade": (date.today() + timedelta(days=5)).isoformat()}

    def token(self):
        with self.cliente.session_transaction() as sessao:
            return sessao["csrf_token"]

    def login(self):
        self.cliente.get("/login")
        return self.cliente.post("/login", data={"csrf_token": self.token(), "nome_usuario": "admin", "senha": "senha de teste longa"})

    def enviar(self, caminho, dados=None, seguir=False):
        return self.cliente.post(caminho, data={**(dados or {}), "csrf_token": self.token()}, follow_redirects=seguir)

    def criar_produto(self):
        self.cliente.get("/produtos/novo")
        self.assertEqual(self.enviar("/produtos/novo", self.dados).status_code, 302)

    def test_acesso_sem_login(self):
        for caminho in ("/", "/produtos", "/validade", "/produtos/novo", "/produtos/1/editar", "/produtos/1/excluir"):
            with self.subTest(caminho=caminho):
                self.assertEqual(self.cliente.get(caminho).status_code, 302)
        self.assertEqual(self.cliente.post("/produtos/1/aproveitar").status_code, 302)

    def indicadores_painel(self):
        resposta = self.cliente.get("/")
        self.assertEqual(resposta.status_code, 200)
        html = resposta.get_data(as_text=True)
        return {nome: int(re.search(r'id="indicador-' + nome + r'">\s*(\d+)\s*</p>', html).group(1))
                for nome in ("total", "valido", "proximo", "vencido")}

    def test_painel_sem_produtos(self):
        self.login()
        self.assertEqual(self.indicadores_painel(), {"total": 0, "valido": 0, "proximo": 0, "vencido": 0})

    def test_painel_classifica_limites_e_atualiza_apos_edicao(self):
        self.login()
        hoje = date.today()
        with conectar(self.banco) as db:
            for dias in (-1, 0, 7, 8):
                db.execute("INSERT INTO Produtos (nome, quantidade, unidade, data_validade) VALUES (?, ?, ?, ?)",
                           (f"Produto {dias}", 1, "kg", (hoje + timedelta(days=dias)).isoformat()))
        self.assertEqual(self.indicadores_painel(), {"total": 4, "valido": 1, "proximo": 2, "vencido": 1})
        self.cliente.get("/produtos/1/editar")
        self.enviar("/produtos/1/editar", {"nome": "Produto -1", "quantidade": "1", "unidade": "kg",
                                          "data_validade": (hoje + timedelta(days=8)).isoformat()})
        self.assertEqual(self.indicadores_painel(), {"total": 4, "valido": 2, "proximo": 2, "vencido": 0})

    def test_login_invalido_valido_e_logout_revoga_sessao(self):
        self.cliente.get("/login")
        r = self.enviar("/login", {"nome_usuario": "admin", "senha": "errada"})
        self.assertIn("inválidos", r.get_data(as_text=True))
        self.assertEqual(self.login().status_code, 302)
        self.assertEqual(self.cliente.get("/").status_code, 200)
        with self.cliente.session_transaction() as sessao:
            token_antigo = sessao["auth_token"]
        self.enviar("/sair")
        with self.cliente.session_transaction() as sessao:
            sessao["auth_token"] = token_antigo
        self.assertEqual(self.cliente.get("/produtos").status_code, 302)

    def test_senha_hash_e_tamanho_minimo(self):
        with self.assertRaises(ValueError):
            criar_usuario(self.banco, "outro", "curta")
        with conectar(self.banco) as db:
            senha = db.execute("SELECT senha_hash FROM Usuarios").fetchone()[0]
        self.assertTrue(senha.startswith("scrypt:"))
        self.assertNotIn("senha de teste longa", senha)
        self.assertTrue(check_password_hash(senha, "senha de teste longa"))

    def test_csrf_nos_formularios(self):
        self.cliente.get("/login")
        self.assertEqual(self.cliente.post("/login").status_code, 400)
        self.login()
        for caminho in ("/produtos/novo", "/produtos/1/editar", "/produtos/1/excluir", "/produtos/1/aproveitar", "/sair"):
            with self.subTest(caminho=caminho):
                self.assertEqual(self.cliente.post(caminho).status_code, 400)

    def test_limite_de_tentativas(self):
        self.cliente.get("/login")
        for _ in range(5):
            resposta = self.enviar("/login", {"nome_usuario": "admin", "senha": "errada"})
        self.assertIn("Aguarde", resposta.get_data(as_text=True))
        self.assertIn("Aguarde", self.enviar("/login", {"nome_usuario": "admin", "senha": "senha de teste longa"}).get_data(as_text=True))

    def test_crud_produto(self):
        self.login()
        self.criar_produto()
        self.assertIn("Arroz", self.cliente.get("/produtos").get_data(as_text=True))
        alterado = {**self.dados, "nome": "Feijão", "quantidade": "4"}
        self.assertEqual(self.enviar("/produtos/1/editar", alterado).status_code, 302)
        self.assertIn("Feijão", self.cliente.get("/produtos").get_data(as_text=True))
        self.assertEqual(self.cliente.get("/produtos/1/excluir").status_code, 200)
        self.assertIn("excluído", self.enviar("/produtos/1/excluir", seguir=True).get_data(as_text=True))
        self.assertEqual(self.cliente.get("/produtos/1/editar").status_code, 404)

    def test_rejeita_cadastro_e_edicao_invalidos(self):
        self.login()
        self.cliente.get("/produtos/novo")
        self.assertIn("quantidade", self.enviar("/produtos/novo", {**self.dados, "quantidade": "-1"}).get_data(as_text=True))
        self.criar_produto()
        self.assertIn("unidade", self.enviar("/produtos/1/editar", {**self.dados, "unidade": "caixa"}).get_data(as_text=True))
        with conectar(self.banco) as db:
            self.assertEqual(db.execute("SELECT quantidade FROM Produtos").fetchone()[0], 10)

    def test_aproveitamento_e_protecao_do_historico(self):
        self.login(); self.criar_produto()
        self.assertIn("estoque atualizado", self.enviar("/produtos/1/aproveitar", {"quantidade": "3", "descricao": "Preparo"}, True).get_data(as_text=True))
        with conectar(self.banco) as db:
            self.assertEqual(db.execute("SELECT quantidade FROM Produtos").fetchone()[0], 7)
            registro = db.execute("SELECT quantidade, data_aproveitamento, descricao FROM Aproveitamentos").fetchone()
            self.assertEqual(tuple(registro), (3, date.today().isoformat(), "Preparo"))
        self.assertIn("Preparo", self.cliente.get("/validade").get_data(as_text=True))
        for alteracao in ({"nome": "Outro"}, {"unidade": "g"}):
            resposta = self.enviar("/produtos/1/editar", {**self.dados, **alteracao}, True)
            self.assertIn("Nome e unidade não podem ser alterados", resposta.get_data(as_text=True))
        self.assertEqual(self.enviar("/produtos/1/editar", {**self.dados, "quantidade": "4"}).status_code, 302)
        self.assertIn("histórico", self.enviar("/produtos/1/excluir", seguir=True).get_data(as_text=True))

    def test_aproveitamento_invalido_nao_altera_banco(self):
        self.login(); self.criar_produto()
        for quantidade in ("-1", "0", "11"):
            with self.subTest(quantidade=quantidade):
                self.enviar("/produtos/1/aproveitar", {"quantidade": quantidade, "descricao": "Uso"})
        self.assertIn("não encontrado", self.enviar("/produtos/999/aproveitar", {"quantidade": "1", "descricao": "Uso"}, True).get_data(as_text=True))
        with conectar(self.banco) as db:
            db.execute("UPDATE Produtos SET data_validade = ? WHERE id_produto = 1", ((date.today() - timedelta(days=1)).isoformat(),))
        self.assertIn("vencido", self.enviar("/produtos/1/aproveitar", {"quantidade": "1", "descricao": "Uso"}, True).get_data(as_text=True))
        with conectar(self.banco) as db:
            self.assertEqual(db.execute("SELECT quantidade FROM Produtos").fetchone()[0], 10)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM Aproveitamentos").fetchone()[0], 0)

    def test_falha_ao_registrar_desfaz_baixa(self):
        self.login(); self.criar_produto()
        with conectar(self.banco) as db:
            db.execute("CREATE TRIGGER falha BEFORE INSERT ON Aproveitamentos BEGIN SELECT RAISE(ABORT, 'falha'); END")
        with self.assertLogs(self.app.logger, level="ERROR"):
            resposta = self.enviar("/produtos/1/aproveitar", {"quantidade": "3", "descricao": "Uso"}, True)
        self.assertIn("Não foi possível", resposta.get_data(as_text=True))
        with conectar(self.banco) as db:
            self.assertEqual(db.execute("SELECT quantidade FROM Produtos").fetchone()[0], 10)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM Aproveitamentos").fetchone()[0], 0)
