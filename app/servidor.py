"""API do dashboard de risco de cancelamento (Grupo Interjato).
Lê as planilhas .xlsx como se fossem um banco de dados e serve JSON + o index.html.

    pip install flask pandas openpyxl
    python servidor.py            ->  http://localhost:5000

Os dados brutos ficam em dados/brutos/datasets_pacote_alunos_v1/dados.
Se uma planilha mudar, a API recarrega sozinha. Na 1ª execução leva ~30 s (cache em .cache_api).
Quando o modelo de IA estiver pronto, gere dados/processados/previsoes_atuais.csv (cliente_id,score[,fatores]).
"""
import os, re, threading, time
from pathlib import Path
import pandas as pd
from flask import Flask, jsonify, request, send_from_directory

BASE = Path(__file__).resolve().parent.parent
DADOS = Path(os.environ.get("DADOS_DIR", BASE / "dados" / "brutos" / "datasets_pacote_alunos_v1" / "dados"))
CACHE = BASE / ".cache_api"
CORTE = pd.Timestamp("2026-08-31")
ARQ = {"empresas": "bitrix_empresas", "pontos": "bitrix_pontos", "chamados": "bitrix_chamados_suporte",
       "canc": "bitrix_cancelamentos", "fat": "bitrix_faturamento", "oc": "omie_clientes",
       "cr": "omie_contas_receber", "zbx": "zabbix_eventos"}
app = Flask(__name__)


def _ler(k):
    xl, pk = DADOS / f"{ARQ[k]}.xlsx", CACHE / f"{k}.pkl"
    if pk.exists() and pk.stat().st_mtime >= xl.stat().st_mtime:
        return pd.read_pickle(pk)
    d = pd.read_excel(xl)
    CACHE.mkdir(exist_ok=True)
    d.to_pickle(pk)
    return d


_bx = lambda s: pd.to_datetime(s, utc=True, errors="coerce").dt.tz_convert("America/Fortaleza").dt.tz_localize(None)
_br = lambda s: pd.to_datetime(s, format="%d/%m/%Y", errors="coerce")
_dig = lambda s: s.astype(str).str.replace(r"\D", "", regex=True)


def montar():
    r = {k: _ler(k) for k in ARQ}
    E = r["empresas"].rename(columns={"ID": "id", "Nome da empresa": "nome", "Área de atuação Empresa": "area",
        "Segmento da Empresa": "segmento", "Status do Contrato": "status", "UF": "uf", "Município": "municipio",
        "Porte": "porte", "SLA Base": "sla", "Ordem de Priorização (Suporte)": "prioridade",
        "Capacidade Máxima de Pontos": "capacidade", "Tipo de contrato": "tipo_contrato"})
    E["cnpj_n"] = _dig(E["CNPJ"])
    P = r["pontos"].rename(columns={"ID": "pid", "Nome do Ponto": "nome", "Cliente (ID da empresa)": "cid",
        "Município do Ponto": "municipio", "Ponto Ativo": "ativo", "Etiqueta": "etiqueta"})
    C = r["chamados"].rename(columns={"Cliente (ID da empresa)": "cid", "[Suporte] - Problema": "problema",
        "Etapa": "etapa", "Protocolo": "protocolo"})
    C["criado"], C["fechado"], C["prazo"] = _bx(C["Data Criação do Ticket"]), _bx(C["Data de fechamento"]), _bx(C["[Suporte] - Prazo (SLA)"])
    C["aberto"] = C.fechado.isna()
    C["fora_sla"] = (C.fechado > C.prazo) | (C.aberto & (C.prazo < CORTE))
    F = r["fat"].rename(columns={"Cliente (ID da empresa)": "cid", "Valor Bruto da Nota": "valor"})
    F["comp"], F["fim"] = _br(F["Competência a Faturar"]), _br(F["Vigência Fim"])
    OC = r["oc"]; OC["cnpj_n"] = _dig(OC["cnpj_cpf"])
    cid_omie = OC.set_index("codigo_cliente_omie").cnpj_n.map(E.drop_duplicates("cnpj_n").set_index("cnpj_n").id)
    CR = r["cr"]; CR["cid"] = CR.codigo_cliente_fornecedor.map(cid_omie); CR["venc"] = _br(CR.data_vencimento)
    Z = r["zbx"]; Z = Z[Z.value == 1].copy()
    Z["cid"] = Z["tag_CODIGO_INTEGRACAO_PONTO_ACESSO"].map(P.drop_duplicates("etiqueta").set_index("etiqueta").cid)
    Z["t"] = pd.to_datetime(Z.clock, unit="s")
    CN = r["canc"].rename(columns={"Cliente (ID da empresa)": "cid", "[Cancelamento] - Motivo do cancelamento": "motivo",
        "[Sugerido] Categoria do motivo": "categoria", "[Sugerido] Valor mensal impactado": "valor"})
    CN["data"] = _bx(CN["Criado em"])

    j = CORTE - pd.Timedelta(days=90)
    a = pd.DataFrame(index=E.id)
    a["pontos_ativos"] = P[P.ativo.astype(str).str.lower().isin(["sim", "s", "true", "1"])].groupby("cid").size()
    c90 = C[C.criado > j]
    a["chamados_90d"] = c90.groupby("cid").size()
    a["fora_sla_90d"] = c90[c90.fora_sla].groupby("cid").size()
    a["chamados_abertos"] = C[C.aberto].groupby("cid").size()
    z90 = Z[Z.t > j]
    a["problemas_90d"] = z90.groupby("cid").size()
    a["problemas_graves_90d"] = z90[z90.severity >= 4].groupby("cid").size()
    a["faturamento_mensal"] = F[F.comp > CORTE - pd.Timedelta(days=100)].groupby("cid").valor.mean()
    at = CR[CR.status_titulo == "ATRASADO"]
    a["titulos_atrasados"] = at.groupby("cid").size()
    a["valor_em_atraso"] = at.groupby("cid").valor_documento.sum()
    a["dias_fim_contrato"] = (F.groupby("cid").fim.max() - CORTE).dt.days
    z = ["pontos_ativos", "chamados_90d", "fora_sla_90d", "chamados_abertos", "problemas_90d", "problemas_graves_90d", "titulos_atrasados", "valor_em_atraso"]
    a[z] = a[z].fillna(0)
    CL = E.set_index("id")[["nome", "area", "segmento", "status", "uf", "municipio", "porte", "sla", "prioridade", "capacidade", "tipo_contrato", "CNPJ"]].join(a)
    return dict(E=E, P=P, C=C, F=F, CR=CR, Z=Z, CN=CN, CL=CL)


_S, _L = {"sig": None, "t": 0, "d": None}, threading.Lock()


def db(forcar=False):
    with _L:
        if forcar or time.time() - _S["t"] > 3:
            sig = tuple((DADOS / f"{v}.xlsx").stat().st_mtime for v in ARQ.values())
            if forcar or sig != _S["sig"]:
                _S.update(sig=sig, d=montar())
            _S["t"] = time.time()
        return _S["d"]


def versao():
    return str(hash(_S["sig"])) + str(_RS()[1])


_R = {"m": None, "d": {}}


def _RS():  # previsões do modelo de IA (opcional)
    f = BASE / "dados" / "processados" / "previsoes_atuais.csv"
    m = f.stat().st_mtime if f.exists() else None
    if m != _R["m"]:
        _R["m"] = m
        _R["d"] = {}
        if m:
            p = pd.read_csv(f)
            _R["d"] = {int(r.cliente_id): {"score": float(r.score), "fatores": r.get("fatores")} for _, r in p.iterrows()}
    return _R["d"], m


def nivel(s):
    return None if s is None or pd.isna(s) else "crítico" if s >= 80 else "alto" if s >= 60 else "médio" if s >= 30 else "baixo"


def js(df):
    return df.astype(object).where(df.notna(), None).to_dict("records")


def datas(df, cols):
    df = df.copy()
    for c in cols:
        df[c] = df[c].dt.strftime("%Y-%m-%d %H:%M")
    return df


@app.get("/api/status")
def status():
    d = db()
    return jsonify(versao=versao(), data_corte=str(CORTE.date()), clientes=len(d["CL"]),
                   tabelas={k: len(d[k]) for k in ("E", "P", "C", "F", "CR", "Z", "CN")}, modelo_ativo=bool(_RS()[0]))


@app.post("/api/recarregar")
def recarregar():
    db(True)
    return status()


@app.get("/api/resumo")
def resumo():
    d, rs = db(), _RS()[0]
    CL, C, F = d["CL"], d["C"], d["F"]
    sc = pd.Series({i: v["score"] for i, v in rs.items()}).reindex(CL.index)
    niv = sc.map(nivel).fillna("sem score").value_counts().to_dict()
    cm = C.groupby(C.criado.dt.to_period("M")).size()
    fm = F.groupby(F.comp.dt.to_period("M")).valor.sum()
    return jsonify(data_corte=str(CORTE.date()), clientes_ativos=int((CL.status == "Ativa").sum()),
                   cancelados=int((CL.status != "Ativa").sum()), pontos_ativos=int(CL.pontos_ativos.sum()),
                   chamados_abertos=int(CL.chamados_abertos.sum()), valor_em_atraso=float(CL.valor_em_atraso.sum()),
                   faturamento_mensal=float(CL.faturamento_mensal.sum()), com_score=int(sc.notna().sum()), por_nivel=niv,
                   chamados_mes=[{"mes": str(k), "n": int(v)} for k, v in cm.items()],
                   faturamento_mes=[{"mes": str(k), "valor": round(float(v), 2)} for k, v in fm.items()],
                   ufs=sorted(CL.uf.dropna().unique().tolist()), areas=sorted(CL.area.dropna().unique().tolist()))


@app.get("/api/clientes")
def clientes():
    d, rs, q = db(), _RS()[0], request.args
    df = d["CL"].copy()
    df["score"] = df.index.map(lambda i: rs.get(i, {}).get("score"))
    df["nivel"] = df.score.map(nivel)
    if q.get("q"):
        s = q["q"].strip().lower()
        df = df[df.nome.str.lower().str.contains(re.escape(s)) | (df.index.astype(str) == s)]
    for k in ("uf", "area", "status", "segmento"):
        if q.get(k):
            df = df[df[k] == q[k]]
    if q.get("nivel"):
        df = df[df.nivel.isna()] if q["nivel"] == "sem" else df[df.nivel == q["nivel"]]
    o = q.get("ordenar", "score")
    o = o if o in df.columns else "score"
    df = df.sort_values([o, "chamados_90d"], ascending=[q.get("ordem") == "asc", False], na_position="last") if o != "nome" else df.sort_values("nome", ascending=q.get("ordem") != "desc")
    n, pg = min(int(q.get("por_pagina", 50)), 200), max(int(q.get("pagina", 1)), 1)
    cols = ["nome", "area", "uf", "status", "pontos_ativos", "chamados_90d", "fora_sla_90d", "problemas_90d", "valor_em_atraso", "faturamento_mensal", "score", "nivel"]
    pagina = df[cols].iloc[(pg - 1) * n: pg * n].reset_index()
    return jsonify(total=len(df), pagina=pg, itens=js(pagina))


@app.get("/api/clientes/<int:cid>")
def cliente(cid):
    d = db()
    if cid not in d["CL"].index:
        return jsonify(erro="cliente não encontrado"), 404
    CL, C, F, CR, Z, P, CN = (d[k] for k in ("CL", "C", "F", "CR", "Z", "P", "CN"))
    cad = CL.loc[cid].to_dict()
    ch = C[C.cid == cid].sort_values("criado", ascending=False)
    fa = F[F.cid == cid].groupby(F.comp.dt.to_period("M")).valor.sum().tail(12)
    cr = CR[CR.cid == cid]
    zz = Z[(Z.cid == cid) & (Z.t > CORTE - pd.Timedelta(days=90))]
    pt = P[P.cid == cid]
    r = _RS()[0].get(cid)
    return jsonify(id=cid, cadastro={k: (None if pd.isna(v) else (v.item() if hasattr(v, "item") else v)) for k, v in cad.items()},
        risco=None if not r else {"score": r["score"], "nivel": nivel(r["score"]), "fatores": None if pd.isna(r["fatores"]) else r["fatores"]},
        chamados_recentes=js(datas(ch[["protocolo", "problema", "etapa", "criado", "fechado", "fora_sla"]].head(8), ["criado", "fechado"]).fillna("")),
        faturamento=[{"mes": str(k), "valor": round(float(v), 2)} for k, v in fa.items()],
        titulos=cr.status_titulo.value_counts().to_dict(),
        zabbix_90d=zz.name.value_counts().to_dict(),
        pontos=js(pt[["nome", "municipio", "ativo"]].head(30)), total_pontos=len(pt),
        cancelamentos=js(datas(CN[CN.cid == cid][["data", "categoria", "motivo", "valor"]], ["data"])))


@app.get("/api/risco/<int:cid>")
def risco(cid):
    r = _RS()[0].get(cid)
    return jsonify(cliente_id=cid, score=r and r["score"], nivel=r and nivel(r["score"]), modelo_ativo=bool(_RS()[0]))


@app.get("/")
def home():
    return send_from_directory(BASE / "app", "index.html")


if __name__ == "__main__":
    print("Carregando planilhas (a 1ª vez leva ~30 s)...")
    db()
    print("Pronto: http://localhost:5000")
    app.run(host="127.0.0.1", port=5000, threaded=True)
