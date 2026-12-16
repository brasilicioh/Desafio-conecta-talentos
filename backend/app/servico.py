"""Regras da API: junta o risco (modelo) com o cadastro (sistemas) e calcula agregados.

Não sabe de onde os dados vêm: usa obter_fonte() (ver app/fontes).
"""
from collections import defaultdict
from functools import lru_cache
import json
from pathlib import Path
from typing import Literal

from .config import DATA_DIR
from .fontes import obter_fonte

NIVEIS = ("crítico", "alto", "médio", "baixo")
EM_RISCO = ("alto", "crítico")
Nivel = Literal["baixo", "médio", "alto", "crítico"]
Ordenacao = Literal["score", "receita", "perda_esperada"]
ORDEM_NIVEL = {"baixo": 0, "médio": 1, "alto": 2, "crítico": 3}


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
        b = busca.strip().lower()
        itens = [c for c in itens if b in c["nome"].lower() or b in (c.get("municipio") or "").lower()
                 or str(c["id"]).startswith(b)]  # busca pelo ID do cliente (início do número)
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


def filas_por_time(limite: int) -> list[dict]:
    filas = defaultdict(list)
    for cliente in clientes_pontuados():
        if cliente["nivel"] in EM_RISCO:
            filas[cliente.get("time_responsavel") or "—"].append(cliente)
    return [
        {
            "nome": time,
            "clientes": len(itens),
            "receita_mensal": round(sum(c["receita_mensal"] for c in itens), 2),
            "fila": sorted(itens, key=lambda c: c["receita_mensal"], reverse=True)[:limite],  # maior receita primeiro
        }
        for time, itens in sorted(filas.items())
    ]


def alertas() -> list[dict] | None:
    anteriores = obter_fonte().riscos_anteriores()
    if anteriores is None:
        return None
    anteriores_por_id = {int(item["cliente_id"]): item for item in anteriores}
    alteracoes = []
    for atual in clientes_pontuados():
        anterior = anteriores_por_id.get(atual["id"])
        anterior_nivel = anterior.get("nivel", "baixo") if anterior else "baixo"
        anterior_motivo = anterior.get("motivo") if anterior else None
        tipos = []
        if anterior is None and atual["nivel"] in EM_RISCO:
            tipos.append("entrou_em_risco")
        elif anterior_nivel not in EM_RISCO and atual["nivel"] in EM_RISCO:
            tipos.append("entrou_em_risco")
        if anterior and ORDEM_NIVEL[atual["nivel"]] > ORDEM_NIVEL[anterior_nivel]:
            tipos.append("subiu_de_nivel")
        if atual["nivel"] == "crítico" and anterior_nivel != "crítico":
            tipos.append("novo_critico")
        if anterior and atual.get("motivo") != anterior_motivo:
            tipos.append("trocou_motivo")
        if tipos:
            alteracoes.append({
                "cliente_id": atual["id"],
                "nome": atual["nome"],
                "alertas": tipos,
                "nivel_anterior": anterior_nivel,
                "nivel_atual": atual["nivel"],
                "motivo_anterior": anterior_motivo,
                "motivo_atual": atual.get("motivo"),
                "score_anterior": anterior.get("score") if anterior else None,
                "score_atual": atual["score"],
                "time_responsavel": atual["time_responsavel"],
            })
    return sorted(alteracoes, key=lambda item: item["score_atual"], reverse=True)


def mapa() -> list[dict]:
    municipios = defaultdict(list)
    for cliente in clientes_pontuados():
        if cliente["nivel"] in EM_RISCO:
            codigo = cliente.get("municipio_codigo_ibge")
            chave = (codigo, cliente.get("municipio") or "—", cliente.get("uf") or "—")
            municipios[chave].append(cliente)
    return [
        {
            "codigo_ibge": codigo,
            "municipio": nome,
            "uf": uf,
            "clientes_em_risco": len(itens),
            "receita_mensal": round(sum(c["receita_mensal"] for c in itens), 2),
            "perda_esperada_anual": round(sum(c["perda_esperada_anual"] for c in itens), 2),
        }
        for (codigo, nome, uf), itens in sorted(municipios.items(), key=lambda item: (-len(item[1]), item[0][1]))
    ]


def modelo() -> dict:
    caminho = Path(DATA_DIR) / "modelo.json"
    return json.loads(caminho.read_text(encoding="utf-8"))
