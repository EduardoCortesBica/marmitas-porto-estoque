from datetime import date
import math

UNIDADES = ("kg", "g", "L", "ml", "unidade")


def validar(formulario, unidade_preservada=None):
    nome = formulario.get("nome", "").strip()
    unidade = formulario.get("unidade", "").strip()
    quantidade = formulario.get("quantidade", "").strip()
    validade = formulario.get("data_validade", "").strip()
    if not all((nome, unidade, quantidade, validade)):
        raise ValueError("Preencha todos os campos.")
    if unidade not in UNIDADES and unidade != unidade_preservada:
        raise ValueError("Selecione uma unidade de medida válida.")
    try:
        numero = float(quantidade.replace(",", "."))
        if not math.isfinite(numero) or numero < 0:
            raise ValueError
    except ValueError:
        raise ValueError("Informe uma quantidade válida e não negativa.")
    try:
        data = date.fromisoformat(validade)
        if data.isoformat() != validade:
            raise ValueError
    except ValueError:
        raise ValueError("Informe uma data de validade válida.")
    return nome, numero, unidade, validade


def validar_edicao(formulario, produto):
    if produto["tem_historico"]:
        if (formulario.get("nome", "") != produto["nome"] or
                formulario.get("unidade", "") != produto["unidade"]):
            raise ValueError("Nome e unidade não podem ser alterados: o produto possui histórico de aproveitamento.")
        valores = validar(formulario, unidade_preservada=produto["unidade"])
        return produto["nome"], valores[1], produto["unidade"], valores[3]
    return validar(formulario)
