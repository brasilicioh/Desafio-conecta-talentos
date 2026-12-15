"""Treina o modelo de risco de cancelamento (v5) e gera previsoes_atuais.csv.

Executar pela raiz do repositório:

    pip install -r ia/requirements.txt
    python ia/scripts/preparacao/preparar_snapshots.py   # base de treino (só quando os dados mudarem)
    python ia/scripts/treinar_e_gerar_previsoes.py       # treina, valida, calibra e gera as previsões
    python ia/scripts/treinar_e_gerar_previsoes.py --so-prever   # reaproveita o modelo salvo
    # o backend importa previsoes_atuais.csv com backend/scripts/importar_dados.py

O que mudou do v4 para o v5 (detalhes e motivos em ia/MODELO.md):
  1. Alvo: pedido de cancelamento nos próximos 90 dias (era 30). É o horizonte que o desafio pergunta.
  2. Pedidos por "Encerramento da unidade" saem do treino: não deixam sinal e só confundiam o modelo.
  3. Mesma regra de variáveis do v4 (todas as colunas do snapshot entram) + 5 variáveis novas: chamados
     repetidos, % de títulos pagos com atraso, dias até o fim da vigência, pedidos parciais anteriores e
     problemas graves por ponto. Uma lista enxuta (~19) foi testada e NÃO melhorou o resultado (MODELO.md).
  4. Mesmos algoritmos, pesos e calibração do v4 (HistGB + LightGBM + XGBoost, média calibrada por Platt).
     Embargo da validação passou de 1 para 3 snapshots, porque o rótulo agora cobre 90 dias.
  5. Explicação por família (rede, atendimento, financeiro, contrato) + ação e time responsável.
  6. Clientes que já cancelaram só alguns pontos continuam na base (antes ficavam sem nota).

Como evita vazamento temporal (igual ao v4)
  - Validação em janelas expansivas: treina no passado, valida nas datas seguintes, com embargo.
  - As variáveis de variação só olham para trás (snapshot anterior do mesmo cliente).
  - A calibração usa só previsões fora da amostra (as da validação temporal).

Saída
  ia/dados/processados/previsoes_atuais.csv -> cliente_id, score, probabilidade_90d, nivel, previsao,
      motivo_principal, fatores, acao_sugerida, time_responsavel, pedido_em_andamento, data_referencia
  ia/saidas/treino_v5/ -> metricas.json, metricas_por_janela.csv, importancia.csv,
      importancia_por_familia.csv, modelos.joblib
"""
import json
import sys
import warnings
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))
from scripts import explicacoes as ex  # noqa: E402
from scripts.preparacao import preparar_snapshots as ps  # noqa: E402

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
# Score 0-100 = posição do cliente no ranking de risco entre os ativos (igual ao v4):
# 70% baixo | 20% médio | 7% alto | 3% crítico. previsao=1 vale para alto + crítico (top 10%).
# A probabilidade calibrada de pedir cancelamento em 90 dias fica em probabilidade_90d.
CORTES_PERCENTIL = [0, 0.70, 0.90, 0.97, 1.0]
CORTES_SCORE = [0, 30, 60, 80, 100]
FRACAO_ALERTA = 0.10
# 3 janelas de validação de 3 snapshots cada. v5: embargo de 3 snapshots (90 dias), porque o rótulo de um
# snapshot de treino olha 90 dias à frente e não pode se sobrepor às datas de validação.
N_FOLDS, BLOCO, EMBARGO = 3, 3, 3
SEMENTE = 42
SAIDA = RAIZ / "saidas" / "treino_v5"
CSV_PREVISOES = RAIZ / "dados" / "processados" / "previsoes_atuais.csv"

ID, DATA = "cliente_id", "data_referencia"
ALVO = "cancelou_90d"                                  # v5 (era cancelou_30d)
ALVO_QUALQUER = "cancelou_90d_qualquer_motivo"
CATS = ["segmento_empresa", "area_atuacao", "tipo_contrato", "sla_base", "porte_empresa", "faixa_colaboradores", "uf"]
# Tudo que não pode virar variável: identificadores, rótulos e qualquer coisa sobre o futuro.
EXCLUIR = {ID, DATA, ALVO, ALVO_QUALQUER, "motivo_pedido_futuro", "fim_janela_previsao", "municipio"}
DELTAS = ["chamados_90d", "chamados_fora_sla_90d", "problemas_zabbix_90d", "problemas_severidade_alta_90d",
          "valor_em_atraso", "contas_atrasadas", "pontos_ativos", "valor_faturado_90d"]  # iguais ao v4


# ----------------------------------------------------------------------------- VARIÁVEIS
def engenharia(df):
    """Razões e variações. Só usa o presente e o snapshot anterior do mesmo cliente (sem olhar o futuro)."""
    df = df.sort_values([ID, DATA]).copy()
    div = lambda a, b: a / b.replace(0, np.nan)
    # Iguais ao v4:
    df["taxa_fora_sla"] = div(df.chamados_fora_sla_90d, df.chamados_90d)
    df["chamados_por_ponto"] = div(df.chamados_90d, df.pontos_ativos)
    df["problemas_por_ponto"] = div(df.problemas_zabbix_90d, df.pontos_ativos)
    df["ocupacao_contrato"] = div(df.pontos_ativos, df.capacidade_maxima_pontos)
    df["taxa_alta_severidade"] = div(df.problemas_severidade_alta_90d, df.problemas_zabbix_90d)
    df["atraso_sobre_aberto"] = div(df.valor_em_atraso, df.valor_total_em_aberto)
    df["faturado_por_ponto"] = div(df.valor_faturado_90d, df.pontos_faturados_90d)
    # v5:
    df["graves_por_ponto"] = div(df.problemas_severidade_alta_90d, df.pontos_ativos)
    g = df.groupby(ID)
    for c in DELTAS:
        df["delta_" + c] = df[c] - g[c].shift(1)
    return df


def colunas_modelo(df):
    return [c for c in df.columns if c not in EXCLUIR]


def tabela_treino(df):
    """Remove as linhas cujo único pedido futuro foi por motivo sem sinal (decisão 2 do MODELO.md)."""
    so_sem_sinal = (df[ALVO_QUALQUER] == 1) & (df[ALVO] == 0)
    return df[~so_sem_sinal].reset_index(drop=True)


def codificar(df, features, cats):
    X = df[features].copy()
    for c in CATS:
        if c in X.columns:
            X[c] = pd.Categorical(X[c].astype(str), categories=cats[c]).codes.astype("int16")  # categoria desconhecida -> -1
    return X.astype("float64").replace([np.inf, -np.inf], np.nan)


# ----------------------------------------------------------------------------- MODELOS (iguais ao v4)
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
        modelo.fit(X, y, sample_weight=peso, categorical_feature=[c for c in CATS if c in X.columns])
    else:
        modelo.fit(X, y, sample_weight=peso)
    return modelo


logit = lambda p: np.log(np.clip(p, 1e-6, 1 - 1e-6) / (1 - np.clip(p, 1e-6, 1 - 1e-6)))


def recall_topo(y, p, frac):
    k = max(int(len(p) * frac), 1)
    return y[np.argsort(-p)[:k]].sum() / max(y.sum(), 1)


# ----------------------------------------------------------------------------- TREINO
def carregar_base():
    df = engenharia(pd.read_csv(RAIZ / "dados" / "processados" / "snapshots_clientes.csv"))
    df[CATS] = df[CATS].astype(object)
    return tabela_treino(df)


def treinar():
    df = carregar_base()
    features = colunas_modelo(df)
    cats = {c: sorted(df[c].dropna().astype(str).unique()) for c in CATS}
    X, y = codificar(df, features, cats), df[ALVO].to_numpy()
    datas = sorted(df[DATA].unique())
    print(f"{len(df):,} amostras | {len(datas)} datas | {len(features)} variáveis | positivos: {y.sum()} ({y.mean():.2%}) "
          f"| clientes distintos com pedido: {df.loc[df[ALVO] == 1, ID].nunique()}")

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
            linhas.append(dict(janela=k + 1, modelo=nome, treino_ate=tr_datas[-1], validacao=f"{val_datas[0]}..{val_datas[-1]}",
                               ap=average_precision_score(y[va], p), auc=roc_auc_score(y[va], p),
                               recall_top5=recall_topo(y[va], p, 0.05), recall_top10=recall_topo(y[va], p, 0.10),
                               ap_base=y[va].mean()))
    met = pd.DataFrame(linhas)
    resumo = met.groupby("modelo")[["ap", "auc", "recall_top5", "recall_top10", "ap_base"]].mean()
    print("\nValidação temporal (média das janelas):\n", resumo.round(3).to_string())

    # Calibração (Platt) só com previsões fora da amostra; usa os modelos com AP >= 80% do melhor (igual ao v4).
    avaliado = ~np.isnan(next(iter(oof.values())))
    usar = [n for n in fabricas if resumo.loc[n, "ap"] >= 0.8 * resumo.ap.max()]
    calib = {n: LogisticRegression(C=1e6).fit(logit(oof[n][avaliado]).reshape(-1, 1), y[avaliado]) for n in usar}
    ens = np.mean([calib[n].predict_proba(logit(oof[n][avaliado]).reshape(-1, 1))[:, 1] for n in usar], axis=0)
    ya = y[avaliado]
    limiar = float(np.quantile(ens, 1 - FRACAO_ALERTA))
    ap_ens, auc_ens = average_precision_score(ya, ens), roc_auc_score(ya, ens)
    rec_ens = recall_topo(ya, ens, FRACAO_ALERTA)
    print(f"\nEnsemble ({', '.join(usar)}): AP={ap_ens:.3f} (base {ya.mean():.3f}) AUC={auc_ens:.3f} "
          f"recall top{FRACAO_ALERTA:.0%}={rec_ens:.2f}")

    # Modelo final: treina em todos os snapshots rotulados.
    finais = {n: ajustar(n, fabricas[n], X, y) for n in usar}
    if "lightgbm" not in finais and lgb:  # o LightGBM é usado nas explicações mesmo se ficar fora do ensemble
        finais_expl = ajustar("lightgbm", fabricas["lightgbm"], X, y)
    else:
        finais_expl = finais.get("lightgbm")
    imp = (pd.Series(finais_expl.booster_.feature_importance("gain"), index=features) if finais_expl is not None
           else pd.Series(finais[usar[0]].feature_importances_ if hasattr(finais[usar[0]], "feature_importances_")
                          else np.zeros(len(features)), index=features))
    imp = imp / imp.sum()
    SAIDA.mkdir(parents=True, exist_ok=True)
    imp.sort_values(ascending=False).rename("importancia").to_csv(SAIDA / "importancia.csv")
    imp.groupby(ex.familia_de).sum().sort_values(ascending=False).rename("importancia").to_csv(SAIDA / "importancia_por_familia.csv")
    met.to_csv(SAIDA / "metricas_por_janela.csv", index=False)
    (SAIDA / "metricas.json").write_text(json.dumps(dict(
        versao="v5", alvo=ALVO, horizonte_dias=ps.HORIZONTE_DIAS, variaveis=features,
        resumo=resumo.round(4).to_dict("index"), modelos_usados=usar, ap_ensemble=ap_ens, auc_ensemble=auc_ens,
        recall_top10_ensemble=rec_ens, taxa_positivos=float(y.mean()), limiar=limiar, fracao_alerta=FRACAO_ALERTA),
        indent=2, ensure_ascii=False))
    art = dict(modelos=finais, explicador=finais_expl, calib=calib, features=features, cats=cats, limiar=limiar,
               base=float(y.mean()), usar=usar, versao="v5")
    joblib.dump(art, SAIDA / "modelos.joblib")
    print(f"Modelos salvos em {SAIDA}/")
    return art


# ----------------------------------------------------------------------------- PREVISÃO
def probabilidade(art, X):
    return np.mean([art["calib"][n].predict_proba(logit(art["modelos"][n].predict_proba(X)[:, 1]).reshape(-1, 1))[:, 1]
                    for n in art["usar"]], axis=0)


def contribuicoes(art, X):
    """Quanto cada variável empurra o risco de cada cliente para cima (SHAP do LightGBM)."""
    m = art.get("explicador")
    if m is not None:
        return m.predict(X, pred_contrib=True)[:, :-1]
    if "xgboost" in art["modelos"]:
        return art["modelos"]["xgboost"].get_booster().predict(xgb.DMatrix(X), pred_contribs=True)[:, :-1]
    raise RuntimeError("Instale lightgbm ou xgboost para gerar as explicações.")


def explicar(art, X, bruto, k=3):
    """Motivo principal (família acionável que mais empurra o risco), até k frases e ação sugerida."""
    C = pd.DataFrame(contribuicoes(art, X), columns=X.columns)
    por_familia = C.T.groupby(ex.familia_de).sum().T  # cliente x família
    medianas = X.drop(columns=[c for c in CATS if c in X.columns]).median().to_dict()  # mediana dos clientes ativos na data da previsão
    saida = []
    for i in range(len(X)):
        linha, contrib = X.iloc[i].to_dict(), C.iloc[i].to_dict()
        textos = {}
        for fam, v in por_familia.iloc[i].sort_values(ascending=False).items():
            if v > 0 and fam in ex.FAMILIAS_ACIONAVEIS:
                t = ex.texto_familia(fam, contrib, linha, medianas)
                if t:
                    textos[fam] = t
        motivo = next(iter(textos), None)
        time, acao = ex.ACOES[motivo]
        saida.append(dict(motivo_principal=ex.NOMES_FAMILIA.get(motivo, "Sem sinal operacional forte"),
                          fatores="; ".join(list(textos.values())[:k]), acao_sugerida=acao, time_responsavel=time))
    return pd.DataFrame(saida)


def para_score(prob):
    return np.interp(pd.Series(prob).rank(pct=True, method="average"), CORTES_PERCENTIL, CORTES_SCORE)


def snapshot_atual():
    print("\nLendo planilhas para montar o snapshot atual (leva ~1 min)...")
    dados = ps.ler_planilhas()
    prep = ps.preparar_dados(dados)
    ref = pd.Timestamp(DATA_REFERENCIA_ATUAL).tz_localize(ps.FUSO_SNAPSHOTS).tz_convert("UTC")
    anterior = ps.criar_snapshot(ref - pd.Timedelta(days=ps.CADENCIA_DIAS), prep)  # só para as variações
    atual = ps.criar_snapshot(ref, prep)
    ref_txt = ref.tz_convert(ps.FUSO_SNAPSHOTS).strftime("%Y-%m-%d")
    tudo = engenharia(pd.concat([anterior, atual], ignore_index=True))
    tudo = tudo[tudo[DATA] == ref_txt].reset_index(drop=True)
    tudo[CATS] = tudo[CATS].astype(object)

    # v5: na data da previsão o status atual é conhecido. Só recebem nota os contratos ativos
    # (tira 2 clientes com pedido de cancelamento do contrato completo ainda em andamento).
    emp = dados["empresas"]
    ativos = set(ps.id_texto(emp.loc[emp["Status do Contrato"].astype(str).str.strip().eq("Ativa"), "ID"]))
    tudo = tudo[tudo[ID].astype(str).isin(ativos)].reset_index(drop=True)
    # Pedido de cancelamento (de pontos) já aberto e ainda não finalizado: o cliente já pediu, não é só risco.
    canc = dados["cancelamentos"]
    em_andamento = set(ps.id_texto(canc.loc[~canc["Etapa"].astype(str).str.strip().str.casefold().eq("finalizado"),
                                            "Cliente (ID da empresa)"]))
    tudo["pedido_em_andamento"] = tudo[ID].astype(str).isin(em_andamento).astype(int)
    return tudo, ref_txt


def prever(art):
    tudo, ref_txt = snapshot_atual()
    for f in art["features"]:  # ex.: tipo de chamado que não apareceu nos últimos 90 dias -> coluna ausente = 0
        if f not in tudo.columns:
            tudo[f] = 0
    X = codificar(tudo, art["features"], art["cats"])
    prob = probabilidade(art, X)
    score = para_score(prob)
    out = pd.concat([pd.DataFrame({
        "cliente_id": pd.to_numeric(tudo[ID]).astype(int), "score": score.round(1), "probabilidade_90d": prob.round(5),
        "nivel": pd.cut(score, CORTES_SCORE[:1] + CORTES_SCORE[1:4] + [101], labels=["baixo", "médio", "alto", "crítico"], right=False).astype(str),
        "previsao": (score >= CORTES_SCORE[2]).astype(int)}), explicar(art, X, tudo)], axis=1)
    out["pedido_em_andamento"] = tudo["pedido_em_andamento"].to_numpy()
    out["data_referencia"] = ref_txt
    out = out.sort_values("score", ascending=False)
    out.to_csv(CSV_PREVISOES, index=False, encoding="utf-8")
    print(f"\n{CSV_PREVISOES} gerado: {len(out)} clientes ativos | sinalizados: {out.previsao.sum()}")
    print(out.nivel.value_counts().to_string())
    print("\nMotivo principal entre alto + crítico:")
    print(out[out.previsao == 1].motivo_principal.value_counts().to_string())
    print(out.head(8)[["cliente_id", "score", "probabilidade_90d", "motivo_principal", "fatores"]].to_string(index=False))


if __name__ == "__main__":
    modelos = SAIDA / "modelos.joblib"
    if "--so-prever" in sys.argv:
        if not modelos.exists():
            sys.exit("Nenhum modelo salvo. Rode sem --so-prever primeiro.")
        art = joblib.load(modelos)
    else:
        art = treinar()
    prever(art)
