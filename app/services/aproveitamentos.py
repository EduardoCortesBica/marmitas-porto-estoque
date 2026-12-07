from datetime import date
import math

from app.data import aproveitamentos as dados


def validar_produto(produto, quantidade, hoje):
    if produto is None:
        raise ValueError("Produto não encontrado.")
    if date.fromisoformat(produto["data_validade"]) < hoje:
        raise ValueError("Não é possível aproveitar um produto vencido.")
    if quantidade > produto["quantidade"]:
        raise ValueError("A quantidade informada ultrapassa o estoque disponível.")


def registrar(banco, id_produto, formulario):
    try:
        quantidade = float(formulario.get("quantidade", "").strip().replace(",", "."))
        if not math.isfinite(quantidade) or quantidade <= 0:
            raise ValueError
    except ValueError:
        raise ValueError("Informe uma quantidade válida e positiva.")
    descricao = formulario.get("descricao", "").strip()
    if not descricao:
        raise ValueError("Informe uma breve descrição da utilização.")
    if len(descricao) > 300:
        raise ValueError("A descrição deve ter no máximo 300 caracteres.")
    dados.registrar(banco, id_produto, quantidade, descricao, date.today(), validar_produto)
