"""Regras da API: junta o risco (modelo) com o cadastro (sistemas) e calcula agregados.

Não sabe de onde os dados vêm: usa obter_fonte() (ver app/fontes).
"""
from collections import defaultdict
from functools import lru_cache

from .fontes import obter_fonte

NIVEIS = ("crítico", "alto", "médio", "baixo")
EM_RISCO = ("alto", "crítico")


@lru_cache
def clientes_pontuados() -> tuple[dict, ...]:
    """Clientes com nota do modelo, já com o cadastro, do maior para o menor score."""
    fonte = obter_fonte()
    cadastro, ref = fonte.clientes(), fonte.meta()["data_referencia"]
    lista = []
    for r in fonte.riscos():
        c = cadastro.get(r["cliente_id"])
        if c is None:
            continue
        item = {**c, **{k: v for k, v in r.items() if k != "cliente_id"}, "data_referencia": ref}
        item["perda_esperada_anual"] = round(r["probabilidade"] * c["receita_mensal"] * 12, 2)
        lista.append(item)
    return tuple(sorted(lista, key=lambda x: x["score"], reverse=True))


def buscar(cliente_id: int) -> dict | None:
    return next((c for c in clientes_pontuados() if c["id"] == cliente_id), None)


def filtrar(nivel=None, segmento=None, motivo=None, time=None, busca=None, ordenar="score"):
    itens = list(clientes_pontuados())
    if nivel:
        itens = [c for c in itens if c["nivel"] in nivel]
    if segmento:
        itens = [c for c in itens if c.get("segmento") == segmento]
    if motivo:
        itens = [c for c in itens if c.get("motivo") == motivo]
    if time:
        itens = [c for c in itens if c.get("time_responsavel") == time]
    if busca:
        b = busca.lower()
        itens = [c for c in itens if b in c["nome"].lower() or b in (c.get("municipio") or "").lower()]
    chave = {"score": "score", "receita": "receita_mensal", "perda_esperada": "perda_esperada_anual"}[ordenar]
    return sorted(itens, key=lambda c: c[chave], reverse=True)


def _agrupar(itens, campo):
    g = defaultdict(lambda: {"clientes": 0, "receita_mensal": 0.0})
    for c in itens:
        g[c.get(campo) or "—"]["clientes"] += 1
        g[c.get(campo) or "—"]["receita_mensal"] += c["receita_mensal"]
    return sorted(({"nome": k, "clientes": v["clientes"], "receita_mensal": round(v["receita_mensal"], 2)}
                   for k, v in g.items()), key=lambda x: -x["clientes"])


def resumo() -> dict:
    todos = clientes_pontuados()
    risco = [c for c in todos if c["nivel"] in EM_RISCO]
    return {
        "data_referencia": obter_fonte().meta()["data_referencia"],
        "total_clientes": len(todos),
        "receita_mensal_total": round(sum(c["receita_mensal"] for c in todos), 2),
        "por_nivel": {n: sum(c["nivel"] == n for c in todos) for n in NIVEIS},
        "receita_em_risco": round(sum(c["receita_mensal"] for c in risco), 2),
        "perda_esperada_anual": round(sum(c["perda_esperada_anual"] for c in todos), 2),
        "pedidos_em_andamento": sum(bool(c.get("pedido_em_andamento")) for c in todos),
        "por_motivo": _agrupar(risco, "motivo"),
        "por_time": _agrupar(risco, "time_responsavel"),
        "por_segmento": _agrupar(risco, "segmento"),
    }


def historico(cliente_id: int) -> list[dict] | None:
    h = obter_fonte().historico(cliente_id)
    if h is None:
        return None
    meses, series = h
    return [{"mes": m, **{nome: valores[i] for nome, valores in series.items()}} for i, m in enumerate(meses)]


def eventos(cliente_id: int) -> dict | None:
    return obter_fonte().eventos(cliente_id)
