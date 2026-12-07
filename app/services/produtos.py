from datetime import date
import math

UNIDADES = ("kg", "g", "L", "ml", "unidade")


def validar(formulario):
    nome = formulario.get("nome", "").strip()
    unidade = formulario.get("unidade", "").strip()
    quantidade = formulario.get("quantidade", "").strip()
    validade = formulario.get("data_validade", "").strip()
    if not all((nome, unidade, quantidade, validade)):
        raise ValueError("Preencha todos os campos.")
    if unidade not in UNIDADES:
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
