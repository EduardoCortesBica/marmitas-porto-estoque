from datetime import date
from collections import Counter


def classificar(produtos, hoje=None):
    hoje = hoje or date.today()
    resultado = []
    for produto in produtos:
        item = dict(produto)
        dias = (date.fromisoformat(item["data_validade"]) - hoje).days
        item["dias_restantes"] = dias
        if dias < 0:
            item.update(situacao="Vencido", classe="vencido", simbolo="✕")
        elif dias <= 7:
            item.update(situacao="Próximo ao vencimento", classe="proximo", simbolo="⚠")
        else:
            item.update(situacao="Dentro da validade", classe="valido", simbolo="✓")
        resultado.append(item)
    return sorted(resultado, key=lambda item: (item["data_validade"], item["nome"], item["id_produto"]))


def indicadores(produtos):
    classificados = classificar(produtos)
    totais = Counter(produto["classe"] for produto in classificados)
    return {
        "total": len(classificados),
        "valido": totais["valido"],
        "proximo": totais["proximo"],
        "vencido": totais["vencido"],
    }
