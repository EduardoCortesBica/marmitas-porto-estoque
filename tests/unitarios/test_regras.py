import unittest
from datetime import date, timedelta
from unittest.mock import patch

from app.services import produtos, validade, aproveitamentos


class TestProdutos(unittest.TestCase):
    def setUp(self):
        self.dados = {"nome": " Arroz ", "quantidade": "1,5", "unidade": "kg", "data_validade": "2030-02-01"}

    def test_produto_valido(self):
        self.assertEqual(produtos.validar(self.dados), ("Arroz", 1.5, "kg", "2030-02-01"))

    def test_campos_obrigatorios(self):
        for campo in self.dados:
            with self.subTest(campo=campo), self.assertRaises(ValueError):
                produtos.validar({**self.dados, campo: " "})

    def test_quantidades_invalidas(self):
        for valor in ("-1", "nan", "inf", "abc"):
            with self.subTest(valor=valor), self.assertRaises(ValueError):
                produtos.validar({**self.dados, "quantidade": valor})
        self.assertEqual(produtos.validar({**self.dados, "quantidade": "0"})[1], 0)

    def test_data_e_unidade_invalidas(self):
        for mudanca in ({"data_validade": "2030-02-30"}, {"data_validade": "20300101"}, {"unidade": "caixa"}):
            with self.subTest(mudanca=mudanca), self.assertRaises(ValueError):
                produtos.validar({**self.dados, **mudanca})

    def test_edicao_com_historico_preserva_nome_e_unidade_antiga(self):
        original = {"nome": "Arroz", "unidade": "caixa", "tem_historico": 1}
        dados = {**self.dados, "nome": "Arroz", "unidade": "caixa"}
        self.assertEqual(produtos.validar_edicao(dados, original)[2], "caixa")
        for campo in ("nome", "unidade"):
            with self.subTest(campo=campo), self.assertRaises(ValueError):
                produtos.validar_edicao({**dados, campo: "outro"}, original)


class TestValidade(unittest.TestCase):
    def test_limites_e_ordenacao(self):
        hoje = date(2026, 12, 7)
        itens = [{"id_produto": i, "nome": str(i), "data_validade": (hoje + timedelta(days=i)).isoformat()} for i in (8, -1, 7, 0)]
        resultado = validade.classificar(itens, hoje)
        self.assertEqual([(x["dias_restantes"], x["classe"]) for x in resultado],
                         [(-1, "vencido"), (0, "proximo"), (7, "proximo"), (8, "valido")])

    def test_lista_vazia(self):
        self.assertEqual(validade.classificar([], date(2026, 1, 1)), [])


class TestAproveitamento(unittest.TestCase):
    def test_quantidades_invalidas(self):
        for quantidade in ("-1", "0", "nan", "inf", "texto", ""):
            with self.subTest(quantidade=quantidade), self.assertRaises(ValueError):
                aproveitamentos.registrar("nao_usado", 1, {"quantidade": quantidade, "descricao": "Uso"})

    def test_descricao_obrigatoria_e_limite(self):
        for descricao in (" ", "x" * 301):
            with self.subTest(descricao=descricao), self.assertRaises(ValueError):
                aproveitamentos.registrar("nao_usado", 1, {"quantidade": "1", "descricao": descricao})

    def test_quantidade_valida_encaminhada(self):
        with patch("app.services.aproveitamentos.dados.registrar") as registrar:
            aproveitamentos.registrar("banco", 2, {"quantidade": "1,5", "descricao": " Uso "})
            args = registrar.call_args.args
            self.assertEqual(args[:4], ("banco", 2, 1.5, "Uso"))

    def test_produto_vencido_ou_insuficiente(self):
        hoje = date(2026, 12, 7)
        for produto, quantidade in ((None, 1), ({"data_validade": "2026-12-06", "quantidade": 5}, 1),
                                    ({"data_validade": "2026-12-07", "quantidade": 5}, 6)):
            with self.subTest(produto=produto), self.assertRaises(ValueError):
                aproveitamentos.validar_produto(produto, quantidade, hoje)
        aproveitamentos.validar_produto({"data_validade": "2026-12-07", "quantidade": 5}, 5, hoje)
