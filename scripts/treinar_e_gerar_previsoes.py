"""Treina o modelo de risco de cancelamento e gera previsoes_atuais.csv (lido por servidor.py).

Executar pela raiz do repositório:

    pip install pandas numpy scikit-learn joblib openpyxl lightgbm xgboost     # lightgbm/xgboost são opcionais
    python treinar_e_gerar_previsoes.py              # treina, valida, calibra e gera as previsões
    python treinar_e_gerar_previsoes.py --so-prever  # reaproveita o modelo salvo e só regera o CSV

Como evita vazamento temporal
  - A base snapshots_clientes.csv NÃO é alterada.
  - Validação em janelas expansivas: treina no passado, valida nas datas seguintes, com 1 snapshot de embargo.
  - As variáveis novas (razões e variações) só olham para trás (snapshot anterior do mesmo cliente).
  - A calibração usa só previsões fora da amostra (as da validação temporal).

Saída
  previsoes_atuais.csv  -> cliente_id, score (0-100), probabilidade_30d, nivel, previsao, fatores, data_referencia
  saida_treino_v4/      -> metricas.json, importancia.csv, modelos.joblib
"""
import json
import sys
import warnings
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))
from scripts.preparacao import preparar_snapshots as ps  # reaproveita a mesma montagem de snapshots do treino anterior

warnings.filterwarnings("ignore")
try:
    import lightgbm as lgb
except ImportError:
    lgb = None
try:
    import xgboost as xgb
except ImportError:
    xgb = None

# ----------------------------------------------------------------------------- CONFIGURAÇÃO
DATA_REFERENCIA_ATUAL = "2026-09-01"   # dia seguinte à data de corte (31/08/2026): inclui o último dia
# Score 0-100 = posição do cliente no ranking de risco entre os ativos, em faixas que casam com os níveis do
# dashboard (30/60/80): 70% baixo | 20% médio | 7% alto | 3% crítico. previsao=1 vale para alto + crítico (top 10%).
# A probabilidade real de cancelamento em 30 dias fica na coluna probabilidade_30d.
CORTES_PERCENTIL = [0, 0.70, 0.90, 0.97, 1.0]
CORTES_SCORE = [0, 30, 60, 80, 100]
FRACAO_ALERTA = 0.10                   # usada só no relatório de validação (recall nos 10% de maior risco)
N_FOLDS, BLOCO, EMBARGO = 3, 3, 1      # 3 janelas de validação de 3 snapshots cada, 1 snapshot de embargo
SEMENTE = 42
SAIDA = RAIZ / "saidas" / "treino_v4"
CSV_PREVISOES = RAIZ / "dados" / "processados" / "previsoes_atuais.csv"

ID, DATA, ALVO = "cliente_id", "data_referencia", "cancelou_30d"
CATS = ["segmento_empresa", "area_atuacao", "tipo_contrato", "sla_base", "porte_empresa", "faixa_colaboradores", "uf"]
EXCLUIR = {ID, DATA, ALVO, "fim_janela_previsao", "municipio"}
DELTAS = ["chamados_90d", "chamados_fora_sla_90d", "problemas_zabbix_90d", "problemas_severidade_alta_90d",
          "valor_em_atraso", "contas_atrasadas", "pontos_ativos", "valor_faturado_90d"]
ROTULOS = {
    "chamados_90d": "chamados em 90 dias", "chamados_fora_sla_90d": "chamados fora do SLA (90d)",
    "taxa_fora_sla": "% de chamados fora do SLA", "problemas_zabbix_90d": "problemas de rede (90d)",
    "problemas_severidade_alta_90d": "problemas graves de rede (90d)", "valor_em_atraso": "valor em atraso (R$)",
    "contas_atrasadas": "títulos em atraso", "dias_atraso_medio": "dias médios de atraso",
    "pontos_encerrados_90d": "pontos encerrados (90d)", "pontos_ativos": "pontos ativos",
    "delta_chamados_90d": "variação de chamados vs. mês anterior", "delta_problemas_zabbix_90d": "variação de problemas de rede",
    "delta_pontos_ativos": "variação de pontos ativos", "delta_valor_em_atraso": "variação do valor em atraso",
    "problemas_por_ponto": "problemas de rede por ponto", "chamados_por_ponto": "chamados por ponto",
    "ocupacao_contrato": "uso da capacidade contratada", "dias_desde_cadastro": "dias desde o cadastro",
}


# ----------------------------------------------------------------------------- VARIÁVEIS
def engenharia(df):
    """Razões e variações. Só usa o presente e o snapshot anterior do mesmo cliente (sem olhar o futuro)."""
    df = df.sort_values([ID, DATA]).copy()
    div = lambda a, b: a / b.replace(0, np.nan)
    df["taxa_fora_sla"] = div(df.chamados_fora_sla_90d, df.chamados_90d)
    df["chamados_por_ponto"] = div(df.chamados_90d, df.pontos_ativos)
    df["problemas_por_ponto"] = div(df.problemas_zabbix_90d, df.pontos_ativos)
    df["ocupacao_contrato"] = div(df.pontos_ativos, df.capacidade_maxima_pontos)
    df["taxa_alta_severidade"] = div(df.problemas_severidade_alta_90d, df.problemas_zabbix_90d)
    df["atraso_sobre_aberto"] = div(df.valor_em_atraso, df.valor_total_em_aberto)
    df["faturado_por_ponto"] = div(df.valor_faturado_90d, df.pontos_faturados_90d)
    g = df.groupby(ID)
    for c in DELTAS:
        df["delta_" + c] = df[c] - g[c].shift(1)
    return df


def colunas_modelo(df):
    return [c for c in df.columns if c not in EXCLUIR]


def codificar(df, features, cats):
    X = df[features].copy()
    for c in CATS:
        X[c] = pd.Categorical(X[c], categories=cats[c]).codes.astype("int16")  # categoria desconhecida -> -1 (ausente)
    return X.astype("float64").replace([np.inf, -np.inf], np.nan)


# ----------------------------------------------------------------------------- MODELOS
def fabricar(features):
    mask = [f in CATS for f in features]
    m = {"hist_gb": lambda: HistGradientBoostingClassifier(
        max_iter=300, learning_rate=0.04, max_leaf_nodes=15, min_samples_leaf=40, l2_regularization=5.0,
        categorical_features=mask, random_state=SEMENTE)}
    if lgb:
        m["lightgbm"] = lambda: lgb.LGBMClassifier(
            n_estimators=400, learning_rate=0.03, num_leaves=15, min_child_samples=40, subsample=0.8, subsample_freq=1,
            colsample_bytree=0.7, reg_lambda=5.0, random_state=SEMENTE, verbose=-1)
    if xgb:
        m["xgboost"] = lambda: xgb.XGBClassifier(
            n_estimators=400, learning_rate=0.03, max_depth=4, subsample=0.8, colsample_bytree=0.7, min_child_weight=3,
            reg_lambda=5.0, tree_method="hist", random_state=SEMENTE, n_jobs=-1)
    return m


def ajustar(nome, fabrica, X, y):
    peso = np.where(y == 1, np.sqrt((y == 0).sum() / max((y == 1).sum(), 1)), 1.0)  # balanceamento suave
    modelo = fabrica()
    if nome == "lightgbm":
        modelo.fit(X, y, sample_weight=peso, categorical_feature=CATS)
    else:
        modelo.fit(X, y, sample_weight=peso)
    return modelo


logit = lambda p: np.log(np.clip(p, 1e-6, 1 - 1e-6) / (1 - np.clip(p, 1e-6, 1 - 1e-6)))


def recall_topo(y, p, frac):
    k = max(int(len(p) * frac), 1)
    return y[np.argsort(-p)[:k]].sum() / max(y.sum(), 1)


# ----------------------------------------------------------------------------- TREINO
def treinar():
    base = RAIZ / "dados" / "processados" / "snapshots_clientes.csv"
    if not base.exists():
        base = RAIZ / "dados" / "processados" / "snapshots_clientes.csv"
    df = engenharia(pd.read_csv(base))
    features = colunas_modelo(df)
    cats = {c: sorted(df[c].dropna().astype(str).unique()) for c in CATS}
    df[CATS] = df[CATS].astype(object)
    X, y = codificar(df, features, cats), df[ALVO].to_numpy()
    datas = sorted(df[DATA].unique())
    print(f"{len(df):,} amostras | {len(datas)} datas | {len(features)} variáveis | positivos: {y.sum()} ({y.mean():.2%})")

    fabricas = fabricar(features)
    oof = {n: np.full(len(df), np.nan) for n in fabricas}
    linhas = []
    for k in range(N_FOLDS):
        ini = len(datas) - BLOCO * (N_FOLDS - k)
        val_datas, tr_datas = datas[ini:ini + BLOCO], datas[:max(ini - EMBARGO, 1)]
        tr, va = df[DATA].isin(tr_datas).to_numpy(), df[DATA].isin(val_datas).to_numpy()
        for nome, fab in fabricas.items():
            p = ajustar(nome, fab, X[tr], y[tr]).predict_proba(X[va])[:, 1]
            oof[nome][va] = p
            linhas.append(dict(janela=k + 1, modelo=nome, validacao=f"{val_datas[0]}..{val_datas[-1]}",
                               ap=average_precision_score(y[va], p), auc=roc_auc_score(y[va], p),
                               recall_top5=recall_topo(y[va], p, 0.05), recall_top10=recall_topo(y[va], p, 0.10),
                               ap_base=y[va].mean()))
    met = pd.DataFrame(linhas)
    resumo = met.groupby("modelo")[["ap", "auc", "recall_top5", "recall_top10", "ap_base"]].mean()
    print("\nValidação temporal (média das janelas):\n", resumo.round(3).to_string())

    # Calibração (Platt) só com previsões fora da amostra; usa os modelos com AP >= 80% do melhor.
    avaliado = ~np.isnan(next(iter(oof.values())))
    usar = [n for n in fabricas if resumo.loc[n, "ap"] >= 0.8 * resumo.ap.max()]
    calib = {n: LogisticRegression(C=1e6).fit(logit(oof[n][avaliado]).reshape(-1, 1), y[avaliado]) for n in usar}
    ens = np.mean([calib[n].predict_proba(logit(oof[n][avaliado]).reshape(-1, 1))[:, 1] for n in usar], axis=0)
    ya = y[avaliado]
    limiar = float(np.quantile(ens, 1 - FRACAO_ALERTA))
    ap_ens, auc_ens = average_precision_score(ya, ens), roc_auc_score(ya, ens)
    print(f"\nEnsemble ({', '.join(usar)}): AP={ap_ens:.3f} (base {ya.mean():.3f}) AUC={auc_ens:.3f} "
          f"recall top{FRACAO_ALERTA:.0%}={recall_topo(ya, ens, FRACAO_ALERTA):.2f} ")

    # Modelo final: treina em todos os snapshots rotulados.
    finais = {n: ajustar(n, fabricas[n], X, y) for n in usar}
    estat = {"mediana": X.median().to_dict(), "desvio": X.std().replace(0, 1).fillna(1).to_dict()}
    imp = None
    if "lightgbm" in finais:
        imp = pd.Series(finais["lightgbm"].booster_.feature_importance("gain"), index=features)
    elif "xgboost" in finais:
        imp = pd.Series(finais["xgboost"].feature_importances_, index=features)
    if imp is None:  # só HistGradientBoosting: importância por permutação na última janela
        va = df[DATA].isin(datas[-BLOCO:]).to_numpy()
        pi = permutation_importance(finais["hist_gb"], X[va], y[va], scoring="average_precision", n_repeats=5, random_state=SEMENTE)
        imp = pd.Series(np.clip(pi.importances_mean, 0, None), index=features)
    SAIDA.mkdir(exist_ok=True)
    imp.sort_values(ascending=False).rename("importancia").to_csv(SAIDA / "importancia.csv")
    met.to_csv(SAIDA / "metricas_por_janela.csv", index=False)
    (SAIDA / "metricas.json").write_text(json.dumps(dict(
        resumo=resumo.round(4).to_dict("index"), modelos_usados=usar, ap_ensemble=ap_ens, auc_ensemble=auc_ens,
        taxa_positivos=float(y.mean()), limiar=limiar, fracao_alerta=FRACAO_ALERTA), indent=2, ensure_ascii=False))
    art = dict(modelos=finais, calib=calib, features=features, cats=cats, limiar=limiar, base=float(y.mean()),
               estat=estat, imp=imp.to_dict(), usar=usar)
    joblib.dump(art, SAIDA / "modelos.joblib")
    print(f"Modelos salvos em {SAIDA}/")
    return art


# ----------------------------------------------------------------------------- PREVISÃO
def contribuicoes(art, X):
    """Quanto cada variável empurra o risco do cliente para cima (por cliente)."""
    for nome, m in art["modelos"].items():
        if nome == "lightgbm":
            return m.predict(X, pred_contrib=True)[:, :-1]
        if nome == "xgboost":
            return m.get_booster().predict(xgb.DMatrix(X), pred_contribs=True)[:, :-1]
    # fallback (só HistGradientBoosting): desvio do cliente vs. mediana x importância global
    est, imp = art["estat"], pd.Series(art["imp"])
    z = (X - pd.Series(est["mediana"])) / pd.Series(est["desvio"])
    return (z.fillna(0) * imp.reindex(X.columns).fillna(0)).to_numpy()


def explicar(art, X, bruto, k=3):
    C, med, textos = contribuicoes(art, X), art["estat"]["mediana"], []
    for i in range(len(X)):
        partes = []
        for j in np.argsort(-C[i])[:k]:
            if C[i, j] <= 0:
                break
            f = X.columns[j]
            if f in CATS:
                partes.append(f"{f.replace('_', ' ')}: {bruto.iloc[i][f]}")
            else:
                partes.append(f"{ROTULOS.get(f, f.replace('_', ' '))}: {X.iloc[i, j]:.4g} (mediana {med[f]:.4g})")
        textos.append("; ".join(partes))
    return textos


def para_score(prob):
    return np.interp(pd.Series(prob).rank(pct=True, method="average"), CORTES_PERCENTIL, CORTES_SCORE)


def prever(art):
    print("\nLendo planilhas para montar o snapshot atual (leva ~1 min)...")
    prep = ps.preparar_dados(ps.ler_planilhas())
    ref = pd.Timestamp(DATA_REFERENCIA_ATUAL).tz_localize(ps.FUSO_SNAPSHOTS).tz_convert("UTC")
    anterior = ps.criar_snapshot(ref - pd.Timedelta(days=ps.DIAS_PREVISAO), prep)  # só para as variações
    atual = ps.criar_snapshot(ref, prep)
    ref_txt = ref.tz_convert(ps.FUSO_SNAPSHOTS).strftime("%Y-%m-%d")
    tudo = engenharia(pd.concat([anterior, atual], ignore_index=True))
    tudo = tudo[tudo[DATA] == ref_txt].reset_index(drop=True)
    tudo[CATS] = tudo[CATS].astype(object)
    X = codificar(tudo, art["features"], art["cats"])
    prob = np.mean([art["calib"][n].predict_proba(logit(art["modelos"][n].predict_proba(X)[:, 1]).reshape(-1, 1))[:, 1]
                    for n in art["usar"]], axis=0)
    score = para_score(prob)
    out = pd.DataFrame({
        "cliente_id": pd.to_numeric(tudo[ID]).astype(int), "score": score.round(1), "probabilidade_30d": prob.round(5),
        "nivel": pd.cut(score, CORTES_SCORE[:1] + CORTES_SCORE[1:4] + [101], labels=["baixo", "médio", "alto", "crítico"], right=False).astype(str),
        "previsao": (score >= CORTES_SCORE[2]).astype(int), "fatores": explicar(art, X, tudo),
        "data_referencia": ref_txt})
    out = out.sort_values("score", ascending=False)
    out.to_csv(CSV_PREVISOES, index=False, encoding="utf-8")
    print(f"\n{CSV_PREVISOES} gerado: {len(out)} clientes ativos | sinalizados: {out.previsao.sum()}")
    print(out.nivel.value_counts().to_string())
    print(out.head(8)[["cliente_id", "score", "probabilidade_30d", "fatores"]].to_string(index=False))


if __name__ == "__main__":
    modelos = SAIDA / "modelos.joblib"
    if "--so-prever" in sys.argv:
        if not modelos.exists():
            sys.exit("Nenhum modelo salvo. Rode sem --so-prever primeiro.")
        art = joblib.load(modelos)
    else:
        art = treinar()
    prever(art)
