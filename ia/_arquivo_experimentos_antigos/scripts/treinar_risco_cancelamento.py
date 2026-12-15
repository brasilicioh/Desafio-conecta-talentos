"""
Treina um modelo de risco de cancelamento a partir das planilhas do desafio
e dá a cada cliente ativo uma nota de 1 (baixo risco) a 100 (alto risco).

Instalar : pip install pandas numpy scikit-learn openpyxl joblib
Rodar    : python treinar_risco_cancelamento.py            (na raiz do repositório)
           python treinar_risco_cancelamento.py --alvo contrato   (só contrato completo)

Saídas (pasta saida_risco/):
  notas_clientes.csv  nota 1-100, probabilidade em 3 meses e principais sinais
  modelo.joblib       modelo treinado
  validacao.csv       desempenho medido em meses que o modelo não viu
"""
import argparse
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import ExtraTreesClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

HORIZONTE = pd.Timedelta(days=90)          # "cancelar nos próximos 3 meses"
CORTE = pd.Timestamp("2026-09-01")         # dia seguinte ao último dado (31/08/2026)
PRIMEIRA_DATA = pd.Timestamp("2024-12-01")  # garante 90 dias de histórico
SEMENTE = 42


# --------------------------------------------------------------------------- leitura
def iso(s):
    """Datas do Bitrix (2026-08-15T14:30:00-03:00) -> horário local sem fuso."""
    return pd.to_datetime(s.astype("string").str[:19], errors="coerce")


def br(s):
    """Datas do Omie/faturamento (15/08/2026)."""
    return pd.to_datetime(s, format="%d/%m/%Y", errors="coerce")


def carregar(pasta):
    ler = lambda nome: pd.read_excel(pasta / f"{nome}.xlsx")
    emp = ler("bitrix_empresas").set_index("ID")
    pts = ler("bitrix_pontos")
    cha = ler("bitrix_chamados_suporte")
    can = ler("bitrix_cancelamentos")
    fat = ler("bitrix_faturamento")
    omc = ler("omie_clientes")
    con = ler("omie_contas_receber")
    zab = ler("zabbix_eventos")

    emp["criado"] = iso(emp["Criado em"])

    pts["cli"] = pts["Cliente (ID da empresa)"]
    pts["ini"] = iso(pts["Data Início Contrato"])
    pts["fim"] = iso(pts["Data Fim Contrato"])

    cha["cli"] = cha["Cliente (ID da empresa)"]
    cha["abertura"] = iso(cha["Data Criação do Ticket"])
    cha["fechamento"] = iso(cha["Data de fechamento"])
    cha["prazo"] = iso(cha["[Suporte] - Prazo (SLA)"])
    cha["repetido"] = cha["Título"].str.contains("Negócio repetido", na=False)

    # Todo pedido conta, mesmo que ainda não esteja "Finalizado": o cliente já pediu.
    can["cli"] = can["Cliente (ID da empresa)"]
    can["data"] = iso(can["Criado em"])
    can["completo"] = can["[Cancelamento] - Tipo de cancelamento"].eq("Contrato completo")

    fat["cli"] = fat["Cliente (ID da empresa)"]
    fat["comp"] = br(fat["Competência a Faturar"])
    fat["vig_fim"] = br(fat["Vigência Fim"])

    # Omie não tem o ID do Bitrix: a ligação é pelo CNPJ.
    digitos = lambda s: s.astype(str).str.replace(r"\D", "", regex=True)
    cnpj_para_cli = dict(zip(digitos(emp["CNPJ"]), emp.index))
    cod_para_cli = dict(zip(omc["codigo_cliente_omie"], digitos(omc["cnpj_cpf"]).map(cnpj_para_cli)))
    con["cli"] = con["codigo_cliente_fornecedor"].map(cod_para_cli)
    for col in ("emissao", "vencimento", "pagamento"):
        con[col] = br(con[f"data_{col}"])

    # Zabbix: junta cada problema (value=1) com a sua recuperação.
    zab["quando"] = pd.to_datetime(zab["clock"], unit="s") - pd.Timedelta(hours=3)
    recuperacao = zab[zab["value"] == 0].set_index("eventid")["quando"]
    prob = zab[zab["value"] == 1].copy()
    prob["fim"] = prob["r_eventid"].map(recuperacao)
    prob["cli"] = prob["tag_CODIGO_INTEGRACAO_PONTO_ACESSO"].map(pts.set_index("Etiqueta")["cli"])
    indisponivel = prob["name"].str.lower().str.contains("indispon")
    prob["indisp"] = indisponivel

    return dict(emp=emp, pts=pts, cha=cha, can=can, fat=fat, con=con, prob=prob)


# ------------------------------------------------------------------ características
def foto(d, ref):
    """Uma linha por cliente ativo em `ref`, usando apenas o que existia antes de `ref`."""
    emp = d["emp"]
    saiu = d["can"].query("completo and data < @ref")["cli"]
    ids = emp.index[(emp["criado"] < ref) & ~emp.index.isin(saiu)]
    X = pd.DataFrame(index=ids)
    dias = lambda n: ref - pd.Timedelta(days=n)
    por_cli = lambda serie: serie.reindex(ids).fillna(0)
    conta = lambda df: por_cli(df.groupby("cli").size())

    # cadastro
    X["meses_de_casa"] = (ref - emp.loc[ids, "criado"]).dt.days / 30
    X["governo"] = (emp.loc[ids, "Segmento da Empresa"] == "B2G").astype(int)
    X["sla_base_horas"] = pd.to_numeric(emp.loc[ids, "SLA Base"].astype(str).str.extract(r"(\d+)")[0], errors="coerce")

    # pontos
    p = d["pts"]
    ativos = p[(p["ini"] < ref) & (p["fim"].isna() | (p["fim"] >= ref))]
    n_pontos = conta(ativos)
    X["pontos_ativos"] = n_pontos
    base = n_pontos.clip(lower=1)
    X["pontos_desligados_180d"] = conta(p[(p["fim"] < ref) & (p["fim"] >= dias(180))])

    # chamados
    c = d["cha"][d["cha"]["abertura"] < ref]
    fechado = c["fechamento"].where(c["fechamento"] < ref)
    c = c.assign(
        fora_sla=(c["prazo"] < ref) & (fechado.fillna(ref) > c["prazo"]),
        horas=(fechado.fillna(ref) - c["abertura"]).dt.total_seconds() / 3600,
    )
    c30, c90 = c[c["abertura"] >= dias(30)], c[c["abertura"] >= dias(90)]
    X["chamados_30d"] = conta(c30)
    X["chamados_90d"] = conta(c90)
    X["chamados_por_ponto_90d"] = X["chamados_90d"] / base
    X["aumento_chamados"] = X["chamados_30d"] - X["chamados_90d"] / 3
    X["chamados_abertos"] = conta(c[c["fechamento"].isna() | (c["fechamento"] >= ref)])
    X["chamados_fora_sla_90d"] = conta(c90[c90["fora_sla"]])
    X["pct_fora_sla_90d"] = X["chamados_fora_sla_90d"] / X["chamados_90d"].clip(lower=1)
    X["chamados_repetidos_90d"] = conta(c90[c90["repetido"]])
    X["visitas_90d"] = conta(c90[c90["[Suporte] Escalonamento"] == "NOI"])
    X["horas_medias_resolucao_90d"] = por_cli(c90.groupby("cli")["horas"].mean())

    # monitoramento
    z = d["prob"]
    z = z[(z["quando"] < ref) & (z["quando"] >= dias(90))]
    z = z.assign(horas=(z["fim"].where(z["fim"] < ref).fillna(ref) - z["quando"]).dt.total_seconds() / 3600)
    X["quedas_por_ponto_90d"] = conta(z[z["indisp"]]) / base
    X["horas_fora_por_ponto_90d"] = por_cli(z[z["indisp"]].groupby("cli")["horas"].sum()) / base
    X["problemas_por_ponto_90d"] = conta(z) / base
    X["aumento_problemas"] = (conta(z[z["quando"] >= dias(30)]) - conta(z) / 3) / base

    # faturamento e pagamentos
    f = d["fat"][d["fat"]["comp"] < ref]
    ult = f.sort_values("comp").groupby("cli").last()
    X["valor_mensal"] = por_cli(ult["Valor Bruto da Nota"])
    anterior = f[f["comp"] < dias(180)].sort_values("comp").groupby("cli")["Valor Bruto da Nota"].last()
    X["variacao_valor_6m"] = (X["valor_mensal"] / anterior.reindex(ids) - 1).fillna(0)
    X["dias_para_fim_vigencia"] = (ult["vig_fim"].reindex(ids) - ref).dt.days.fillna(365)

    o = d["con"][d["con"]["emissao"] < ref]
    pago = o["pagamento"].where(o["pagamento"] < ref)
    o = o.assign(atraso=(pago.fillna(ref) - o["vencimento"]).dt.days.clip(lower=0))
    o180 = o[o["vencimento"] >= dias(180)]
    vencidos = o[(o["vencimento"] < ref) & pago.isna()]
    X["titulos_vencidos"] = conta(vencidos)
    X["dias_atraso_medio_180d"] = por_cli(o180.groupby("cli")["atraso"].mean())

    # histórico de cancelamento parcial
    ca = d["can"][(d["can"]["data"] < ref) & ~d["can"]["completo"]]
    X["ja_cancelou_pontos"] = (conta(ca) > 0).astype(int)

    X = X.fillna(0)
    X.index.name = "cliente_id"
    return X


def rotulo(d, ids, ref, alvo):
    can = d["can"]
    if alvo == "contrato":
        can = can[can["completo"]]
    pediram = can[(can["data"] >= ref) & (can["data"] < ref + HORIZONTE)]["cli"]
    return ids.isin(pediram).astype(int)


# --------------------------------------------------------------------------- modelos
def modelos():
    return {
        "regressao_logistica": make_pipeline(
            StandardScaler(), LogisticRegression(C=0.03, max_iter=5000)),
        "random_forest": RandomForestClassifier(
            n_estimators=500, min_samples_leaf=30, max_features="sqrt", random_state=SEMENTE, n_jobs=-1),
        "extra_trees": ExtraTreesClassifier(
            n_estimators=500, min_samples_leaf=20, max_features="sqrt", random_state=SEMENTE, n_jobs=-1),
    }


def validar(dados, features):
    """Janela crescente: treina no passado e testa 3 meses que o modelo nunca viu."""
    linhas, previsoes = [], {nome: [] for nome in modelos()}
    for ref in pd.date_range("2025-09-01", dados["ref"].max(), freq="MS"):
        # só entra no treino quem já tinha o desfecho dos 3 meses conhecido em `ref`
        treino = dados[dados["ref"] + HORIZONTE <= ref]
        teste = dados[dados["ref"] == ref]
        for nome, m in modelos().items():
            m.fit(treino[features], treino["y"])
            previsoes[nome].append(pd.DataFrame({
                "ref": ref, "y": teste["y"], "p": m.predict_proba(teste[features])[:, 1]}))
    for nome, partes in previsoes.items():
        previsoes[nome] = r = pd.concat(partes, ignore_index=True)
        por_data = r.groupby("ref")
        top = lambda g: g.nlargest(int(np.ceil(len(g) * 0.10)), "p")
        linhas.append({
            "modelo": nome,
            "auc": por_data.apply(lambda g: roc_auc_score(g.y, g.p)).mean(),
            "precisao_media": por_data.apply(lambda g: average_precision_score(g.y, g.p)).mean(),
            "taxa_base": r["y"].mean(),
            "acerto_top10pct": por_data.apply(lambda g: top(g)["y"].mean()).mean(),
            "cancelamentos_pegos_top10pct": por_data.apply(lambda g: top(g)["y"].sum() / g.y.sum()).mean(),
        })
    return pd.DataFrame(linhas).sort_values("auc", ascending=False), previsoes


def principais_sinais(modelo, X, referencia, n=3):
    """Para cada cliente: quais valores, se trocados pelo típico, mais reduziriam o risco."""
    atual = modelo.predict_proba(X)[:, 1]
    tipico = referencia.median()
    efeito = pd.DataFrame(index=X.index)
    for col in X.columns:
        efeito[col] = atual - modelo.predict_proba(X.assign(**{col: tipico[col]}))[:, 1]
    textos = []
    for cli, linha in efeito.iterrows():
        top = linha[linha > 0.002].nlargest(n)
        textos.append("; ".join(f"{c}={X.at[cli, c]:.4g}" for c in top.index))
    return textos


# ---------------------------------------------------------------------------- principal
def main():
    ap = argparse.ArgumentParser()
    raiz = Path(__file__).resolve().parents[1]
    ap.add_argument("--dados", default=raiz / "dados" / "brutos" / "datasets_pacote_alunos_v1" / "dados")
    ap.add_argument("--saida", default=raiz / "saidas" / "risco")
    ap.add_argument("--alvo", choices=["qualquer", "contrato"], default="qualquer")
    args = ap.parse_args()
    saida = Path(args.saida)
    saida.mkdir(exist_ok=True)

    print("Lendo planilhas...")
    d = carregar(Path(args.dados))

    print("Montando o histórico mês a mês...")
    partes = []
    for ref in pd.date_range(PRIMEIRA_DATA, CORTE - HORIZONTE, freq="MS"):
        X = foto(d, ref)
        partes.append(X.assign(y=rotulo(d, X.index, ref, args.alvo), ref=ref))
    dados = pd.concat(partes)
    features = [c for c in dados.columns if c not in ("y", "ref")]
    print(f"  {len(dados)} exemplos, {dados['y'].sum()} positivos ({dados['y'].mean():.1%}), "
          f"{len(features)} características")

    print("Validando em meses futuros...")
    resultado, previsoes = validar(dados, features)
    resultado.to_csv(saida / "validacao.csv", index=False)
    print(resultado.round(3).to_string(index=False))
    melhor = resultado.iloc[0]["modelo"]
    print(f"Modelo escolhido: {melhor}")

    final = modelos()[melhor].fit(dados[features], dados["y"])

    # Probabilidade calibrada com as previsões feitas fora do treino.
    fora = previsoes[melhor]
    logit = lambda p: np.log(np.clip(p, 1e-6, 1 - 1e-6) / (1 - np.clip(p, 1e-6, 1 - 1e-6)))
    calibrador = LogisticRegression(C=1e6).fit(logit(fora[["p"]].to_numpy()), fora["y"])

    hoje = foto(d, CORTE)
    bruto = final.predict_proba(hoje[features])[:, 1]
    notas = pd.DataFrame({
        "cliente_id": hoje.index,
        "nome": d["emp"].loc[hoje.index, "Nome da empresa"].values,
        # nota = posição do cliente entre todos os ativos (100 = os de maior risco)
        "nota_risco": np.ceil(pd.Series(bruto).rank(pct=True) * 100).clip(1, 100).astype(int),
        "prob_3_meses_pct": (calibrador.predict_proba(logit(bruto.reshape(-1, 1)))[:, 1] * 100).round(1),
        "principais_sinais": principais_sinais(final, hoje[features], dados[features]),
    }).assign(_ordem=bruto).sort_values("_ordem", ascending=False).drop(columns="_ordem")
    notas.to_csv(saida / "notas_clientes.csv", index=False, encoding="utf-8-sig")
    joblib.dump({"modelo": final, "calibrador": calibrador, "features": features}, saida / "modelo.joblib")

    print("\n15 clientes com maior risco:")
    print(notas.head(15).to_string(index=False))
    print(f"\nArquivos salvos em {saida}/")


if __name__ == "__main__":
    main()
