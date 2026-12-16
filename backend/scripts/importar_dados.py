"""Gera os dados que a API serve (backend/app/data/*.json).

No protótipo, a API não consulta os sistemas reais: este script faz o papel das integrações.
Ele lê duas entradas, que são o CONTRATO com os outros projetos:

  1. Previsões do modelo: o CSV gerado pelo projeto ia/ (ia/dados/processados/previsoes_atuais.csv).
     Colunas usadas: cliente_id, score, probabilidade_90d, nivel, motivo_principal, fatores, acao_sugerida,
     time_responsavel, pedido_em_andamento, data_referencia.
  2. Exportações dos sistemas (as planilhas fictícias do desafio): Bitrix24 (empresas, pontos, chamados,
     faturamento, cancelamentos), Omie (clientes, contas a receber) e Zabbix (eventos).

Em produção, cada bloco abaixo vira uma chamada de API (ver app/fontes/bitrix24.py, omie.py, zabbix.py).

Uso (de dentro de backend/, com requirements-dev.txt instalado):
    python scripts/importar_dados.py
    python scripts/importar_dados.py --previsoes CAMINHO.csv --planilhas PASTA_DAS_XLSX

LGPD: só exporta o necessário para a tela. Não exporta CNPJ, nome/e-mail/telefone de solicitantes,
nome de atendentes nem endereço dos pontos.
"""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

BACKEND = Path(__file__).resolve().parents[1]
REPO = BACKEND.parent
SAIDA = BACKEND / "app" / "data"
PADRAO_PREVISOES = REPO / "ia" / "dados" / "processados" / "previsoes_atuais.csv"
PADRAO_PLANILHAS = REPO / "ia" / "dados" / "brutos" / "datasets_pacote_alunos_v1" / "dados"
PADRAO_MODELO = REPO / "ia" / "saidas" / "treino_v6"

FUSO = "America/Sao_Paulo"
DATA_CORTE = pd.Timestamp("2026-08-31 23:59:59", tz=FUSO)
MESES = pd.period_range("2024-09", "2026-08", freq="M")  # 24 meses da base
N_CHAMADOS, N_QUEDAS, N_TITULOS = 15, 20, 12          # eventos recentes guardados por cliente


# ----------------------------------------------------------------------------- utilitários
def iso_bitrix(s):
    return pd.to_datetime(s, utc=True, errors="coerce").dt.tz_convert(FUSO)


def data_br(s):
    return pd.to_datetime(s, format="%d/%m/%Y", errors="coerce").dt.tz_localize(FUSO)


def digitos(s):
    return s.astype(str).str.replace(r"\D", "", regex=True)


def txt(v):
    return None if v is None or (isinstance(v, float) and np.isnan(v)) or v is pd.NaT else v


def fmt_dt(v):
    return None if pd.isna(v) else v.isoformat(timespec="minutes")


def fmt_d(v):
    return None if pd.isna(v) else v.strftime("%Y-%m-%d")


def salvar(nome, obj):
    caminho = SAIDA / nome
    caminho.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"  {caminho.relative_to(BACKEND)}  ({caminho.stat().st_size / 1e6:.1f} MB)")


def ler(pasta, nome):
    return pd.read_excel(pasta / f"{nome}.xlsx")


# ----------------------------------------------------------------------------- blocos
def bloco_risco(caminho):
    """Previsões do modelo (projeto ia/). Formato documentado em ia/MODELO.md, seção 2."""
    p = pd.read_csv(caminho)
    prob_col = "probabilidade_90d" if "probabilidade_90d" in p else "probabilidade_30d"
    itens = []
    for r in p.to_dict("records"):
        fatores = [f.strip() for f in str(r.get("fatores") or "").split(";") if f.strip() and f.strip() != "nan"]
        itens.append({
            "cliente_id": int(r["cliente_id"]), "score": float(r["score"]), "nivel": r["nivel"],
            "probabilidade": float(r[prob_col]), "motivo": txt(r.get("motivo_principal")), "fatores": fatores,
            "acao_sugerida": txt(r.get("acao_sugerida")) or "Ligação de relacionamento para ouvir o cliente.",
            "time_responsavel": txt(r.get("time_responsavel")) or "Comercial",
            "pedido_em_andamento": bool(r.get("pedido_em_andamento", 0)),
        })
    meta = {"data_referencia": str(p["data_referencia"].iloc[0]), "horizonte_dias": 90 if prob_col.endswith("90d") else 30,
            "origem": caminho.name}
    return {"meta": meta, "clientes": itens}


def bloco_modelo(pasta):
    """Métricas comparativas (v4, v5, v6) e exemplo de backtest do modelo atual (v6)."""
    resumo = pd.read_csv(pasta / "backtest_resumo.csv")
    resumo = resumo[resumo["verdade"] == "cancelou_90d"]
    comparacao = []
    for versao, marcador in (("v4", "v4 original"), ("v5", "v5 final"), ("v6", "v6 final")):
        linhas = resumo[resumo["config"].str.contains(marcador, case=False, regex=False)]
        if linhas.empty:
            if versao != "v6":  # versões antigas são só comparação: avisa e segue
                print(f"Aviso: {marcador!r} não está em backtest_resumo.csv; /api/modelo sai sem o {versao}.")
                continue
            raise ValueError(f"Não encontrei a configuração {marcador!r} em backtest_resumo.csv.")
        r = linhas.iloc[0]
        comparacao.append({
            "versao": versao,
            "auc": float(r["auc_media"]),
            "recall_top10": float(r["recall_top10"]),
            "acertos_top50": int(r["acertos_top50"]),
        })

    importancia_df = pd.read_csv(pasta / "importancia_por_familia.csv")
    nome_coluna = "familia" if "familia" in importancia_df else importancia_df.columns[0]
    importancia = [
        {"familia": str(r[nome_coluna]), "peso": float(r["importancia"])}
        for _, r in importancia_df.iterrows()
    ]
    metricas = json.loads((pasta / "metricas.json").read_text(encoding="utf-8"))
    exemplo_df = pd.read_csv(pasta / "backtest_2026-05-25_top30.csv")
    exemplo = [
        {
            "cliente_id": int(r["cliente_id"]),
            "posicao": int(r["posicao"]),
            "pediu_cancelamento_90d": bool(r["pediu_cancelamento_90d"]),
            "motivo_do_pedido": txt(r["motivo_do_pedido"]),
        }
        for _, r in exemplo_df.iterrows()
    ]
    return {
        "horizonte_dias": int(metricas["horizonte_dias"]),
        "comparacao": comparacao,
        "importancia_por_familia": importancia,
        "exemplo_backtest": exemplo,
    }


def bloco_clientes(emp, pts, fat):
    """Cadastro (Bitrix24 CRM + SPA Pontos + SPA Faturamento)."""
    ativos = pts[pts["Ponto Ativo"].astype(str).str.lower().eq("sim")].groupby("Cliente (ID da empresa)").size()
    fat = fat.assign(comp=data_br(fat["Competência a Faturar"]), vig=data_br(fat["Vigência Fim"]))
    ultimo_mes = fat.groupby("Cliente (ID da empresa)")["comp"].transform("max")
    receita = fat[fat["comp"] == ultimo_mes].groupby("Cliente (ID da empresa)")["Valor Bruto da Nota"].sum()
    vigencia = fat.groupby("Cliente (ID da empresa)")["vig"].max()
    criado = iso_bitrix(emp["Criado em"])
    out = []
    for i, r in enumerate(emp.to_dict("records")):
        cid = int(r["ID"])
        out.append({
            "id": cid, "nome": r["Nome da empresa"], "segmento": txt(r["Segmento da Empresa"]),
            "area": txt(r["Área de atuação Empresa"]), "municipio": txt(r["Município"]), "uf": txt(r["UF"]),
            "empresa_grupo": txt(r["Empresa do Contrato"]), "cadastrado_por": txt(r["Cadastrado por"]),
            "tipo_contrato": txt(r["Tipo de contrato"]), "sla_base": txt(r["SLA Base"]),
            "prioridade_suporte": None if pd.isna(r["Ordem de Priorização (Suporte)"]) else int(r["Ordem de Priorização (Suporte)"]),
            "status_contrato": txt(r["Status do Contrato"]),
            "municipio_codigo_ibge": None if pd.isna(r["Código IBGE Município"]) else int(r["Código IBGE Município"]),
            "pontos_ativos": int(ativos.get(cid, 0)), "capacidade_pontos": int(r["Capacidade Máxima de Pontos"] or 0),
            "receita_mensal": round(float(receita.get(cid, 0)), 2),
            "vigencia_fim": fmt_d(vigencia.get(cid, pd.NaT)), "cliente_desde": fmt_d(criado.iloc[i]),
        })
    return out


def preparar_eventos(pts, ch, zbx, emp, oc, cr, canc):
    nome_ponto = pts.set_index("ID")["Nome do Ponto"]
    etiqueta_cliente = pts.set_index("Etiqueta")["Cliente (ID da empresa)"]

    ch = ch.assign(cid=ch["Cliente (ID da empresa)"], aberto=iso_bitrix(ch["Data Criação do Ticket"]),
                   fechado=iso_bitrix(ch["Data de fechamento"]), prazo=iso_bitrix(ch["[Suporte] - Prazo (SLA)"]))
    ch["fora_sla"] = (ch.fechado > ch.prazo) | (ch.fechado.isna() & (ch.prazo < DATA_CORTE))
    ch["repetido"] = ch["Título"].astype(str).str.contains("Negócio repetido", regex=False)
    ch["mes"] = ch.aberto.dt.tz_localize(None).dt.to_period("M")

    z = zbx.copy()
    z["quando"] = pd.to_datetime(z["clock"], unit="s", utc=True).dt.tz_convert(FUSO)
    rec = z[z["value"] == 0].set_index("eventid")["quando"]
    q = z[z["value"] == 1].copy()
    q["fim"] = q["r_eventid"].map(rec)
    q["cid"] = q["tag_CODIGO_INTEGRACAO_PONTO_ACESSO"].map(etiqueta_cliente)
    q["duracao_min"] = (q["fim"] - q["quando"]).dt.total_seconds() / 60
    q["mes"] = q["quando"].dt.tz_localize(None).dt.to_period("M")

    cnpj_para_id = emp.assign(c=digitos(emp["CNPJ"])).drop_duplicates("c").set_index("c")["ID"]
    omie_para_id = oc.assign(c=digitos(oc["cnpj_cpf"])).set_index("codigo_cliente_omie")["c"].map(cnpj_para_id)
    t = cr.assign(cid=cr["codigo_cliente_fornecedor"].map(omie_para_id), venc=data_br(cr["data_vencimento"]),
                  pago=data_br(cr["data_pagamento"]))
    t = t[t.cid.notna()].copy()
    t["cid"] = t.cid.astype(int)
    t["dias_atraso"] = np.where(t.pago.notna(), (t.pago - t.venc).dt.days,
                                np.where(t.venc < DATA_CORTE, (DATA_CORTE - t.venc).dt.days, 0)).clip(min=0)
    t["atrasado"] = t["dias_atraso"] > 5
    t["mes"] = t.venc.dt.tz_localize(None).dt.to_period("M")

    canc = canc.assign(cid=canc["Cliente (ID da empresa)"], quando=iso_bitrix(canc["Criado em"]))
    return nome_ponto, ch, q, t, canc


def bloco_historico(ch, q, t, fat):
    """Séries mensais por cliente (para gráficos). Formato colunar: compacto e direto para gráficos."""
    fat = fat.assign(mes=data_br(fat["Competência a Faturar"]).dt.tz_localize(None).dt.to_period("M"))
    series = {
        "quedas": q.groupby(["cid", "mes"]).size(),
        "quedas_graves": q[q.severity >= 4].groupby(["cid", "mes"]).size(),
        "horas_indisponivel": q[q.name.astype(str).str.contains("ndisponib")].groupby(["cid", "mes"])["duracao_min"].sum() / 60,
        "chamados": ch.groupby(["cid", "mes"]).size(),
        "chamados_fora_sla": ch[ch.fora_sla].groupby(["cid", "mes"]).size(),
        "chamados_repetidos": ch[ch.repetido].groupby(["cid", "mes"]).size(),
        "faturado": fat.groupby(["Cliente (ID da empresa)", "mes"])["Valor Bruto da Nota"].sum(),
        "titulos_vencidos": t.groupby(["cid", "mes"]).size(),
        "titulos_atrasados": t[t.atrasado].groupby(["cid", "mes"]).size(),
    }
    clientes = sorted(set().union(*[s.index.get_level_values(0) for s in series.values()]))
    out = {}
    for nome, s in series.items():
        tab = s.unstack(fill_value=0).reindex(index=clientes, columns=MESES, fill_value=0).fillna(0)
        for cid, linha in tab.iterrows():
            out.setdefault(str(int(cid)), {})[nome] = [round(float(v), 1) for v in linha.to_numpy()]
    return {"meses": [str(m) for m in MESES], "clientes": out}


def bloco_eventos(nome_ponto, ch, q, t, canc):
    """Eventos recentes por cliente (para a linha do tempo da tela do cliente)."""
    out = {}

    def add(cid, chave, itens):
        out.setdefault(str(int(cid)), {"chamados": [], "quedas": [], "titulos": [], "pedidos_cancelamento": []})[chave] = itens

    for cid, g in ch.sort_values("aberto", ascending=False).groupby("cid"):
        add(cid, "chamados", [{
            "data": fmt_dt(r.aberto), "protocolo": str(r.Protocolo), "problema": txt(r["[Suporte] - Problema"]),
            "etapa": txt(r.Etapa), "escalonamento": txt(r["[Suporte] Escalonamento"]),
            "fechado_em": fmt_dt(r.fechado), "fora_sla": bool(r.fora_sla), "repetido": bool(r.repetido),
            "ponto": txt(nome_ponto.get(r["Pontos (ID do ponto)"])),
        } for _, r in g.head(N_CHAMADOS).iterrows()])
    for cid, g in q[q.cid.notna()].sort_values("quando", ascending=False).groupby("cid"):
        add(cid, "quedas", [{
            "inicio": fmt_dt(r["quando"]), "fim": fmt_dt(r.fim), "tipo": txt(r["name"]), "severidade": int(r.severity),
            "duracao_min": None if pd.isna(r.duracao_min) else round(float(r.duracao_min)), "ponto": txt(r.host_name),
        } for _, r in g.head(N_QUEDAS).iterrows()])
    for cid, g in t.sort_values("venc", ascending=False).groupby("cid"):
        add(cid, "titulos", [{
            "vencimento": fmt_d(r.venc), "valor": round(float(r.valor_documento), 2), "status": txt(r.status_titulo),
            "pago_em": fmt_d(r.pago), "dias_atraso": int(r.dias_atraso),
        } for _, r in g.head(N_TITULOS).iterrows()])
    for cid, g in canc.sort_values("quando", ascending=False).groupby("cid"):
        add(cid, "pedidos_cancelamento", [{
            "data": fmt_dt(r["quando"]), "tipo": txt(r["[Cancelamento] - Tipo de cancelamento"]), "etapa": txt(r.Etapa),
            "motivo": txt(r["[Sugerido] Categoria do motivo"]),
            "valor_mensal_impactado": txt(r["[Sugerido] Valor mensal impactado"]),
        } for _, r in g.iterrows()])
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--previsoes", type=Path, default=PADRAO_PREVISOES)
    ap.add_argument("--previsoes-anteriores", type=Path)
    ap.add_argument("--planilhas", type=Path, default=PADRAO_PLANILHAS)
    ap.add_argument("--modelo-dir", type=Path, default=PADRAO_MODELO)
    a = ap.parse_args()
    for caminho in (a.previsoes, a.planilhas, a.modelo_dir):
        if not caminho.exists():
            raise SystemExit(f"Não encontrei {caminho}. Confira --previsoes, --planilhas e --modelo-dir.")
    if a.previsoes_anteriores and not a.previsoes_anteriores.exists():
        raise SystemExit(f"Não encontrei {a.previsoes_anteriores}; confira --previsoes-anteriores.")

    print("Lendo planilhas (leva ~1 min por causa do Zabbix)...")
    x = {n: ler(a.planilhas, n) for n in ["bitrix_empresas", "bitrix_pontos", "bitrix_chamados_suporte",
                                          "bitrix_faturamento", "bitrix_cancelamentos", "omie_clientes",
                                          "omie_contas_receber", "zabbix_eventos"]}
    SAIDA.mkdir(parents=True, exist_ok=True)
    print("Gerando:")
    risco = bloco_risco(a.previsoes)
    risco["meta"]["importado_em"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    if a.previsoes_anteriores:
        risco_anterior = bloco_risco(a.previsoes_anteriores)
        if risco_anterior["meta"]["data_referencia"] >= risco["meta"]["data_referencia"]:
            raise SystemExit("A previsão anterior deve ter data_referencia menor que a previsão atual.")
        salvar("risco_anterior.json", risco_anterior)
    salvar("risco.json", risco)
    salvar("modelo.json", bloco_modelo(a.modelo_dir))
    salvar("clientes.json", bloco_clientes(x["bitrix_empresas"], x["bitrix_pontos"], x["bitrix_faturamento"]))
    nome_ponto, ch, q, t, canc = preparar_eventos(x["bitrix_pontos"], x["bitrix_chamados_suporte"], x["zabbix_eventos"],
                                                  x["bitrix_empresas"], x["omie_clientes"], x["omie_contas_receber"],
                                                  x["bitrix_cancelamentos"])
    salvar("historico.json", bloco_historico(ch, q, t, x["bitrix_faturamento"]))
    salvar("eventos.json", bloco_eventos(nome_ponto, ch, q, t, canc))
    print("Pronto. Faça commit de app/data/ para a Vercel publicar os dados novos.")


if __name__ == "__main__":
    main()
