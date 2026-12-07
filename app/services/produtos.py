from datetime import date
import math


def validar(formulario):
    nome = formulario.get("nome", "").strip()
    unidade = formulario.get("unidade", "").strip()
    quantidade = formulario.get("quantidade", "").strip()
    validade = formulario.get("data_validade", "").strip()
    if not all((nome, unidade, quantidade, validade)):
        raise ValueError("Preencha todos os campos.")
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
