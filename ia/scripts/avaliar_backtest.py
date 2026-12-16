"""Teste no passado ("backtest"): compara o v4 e o v5 nas mesmas datas, com a mesma régua.

Pergunta: se tivéssemos rodado o modelo na data C, quantos dos clientes que pediram cancelamento
nos 90 dias seguintes estariam no topo da lista?

Para cada data de corte C (uma a cada 30 dias, de 2025-08-28 a 2026-05-25):
  - cada configuração treina SÓ com snapshots cujo rótulo já era conhecido em C
    (data + horizonte <= C: 30 dias no v4, 90 dias no v5);
  - pontua os clientes da base em C (todos os elegíveis, inclusive quem já cancelou pontos);
  - mede contra o que aconteceu de fato em [C, C + 90 dias).
Clientes que uma configuração não pontua (o v4 ignora quem já cancelou pontos) ficam no fim da fila.

Configurações (cada linha acrescenta UMA mudança à anterior, para ver o efeito de cada uma):
  A  v4 original ............ precisa de ia/_arquivo_v4/ (removido; ver o histórico do git). Sem ela, A e B são pulados
  B  + horizonte 90 dias .... mesmas variáveis do v4, alvo cancelou_90d_qualquer_motivo
  C  + sem "Encerramento" ... alvo cancelou_90d (linhas só com encerramento saem do treino)
  D  v5 ..................... + 5 variáveis novas (chamados repetidos, % títulos atrasados, vigência,
                              pedidos parciais anteriores, graves por ponto). Versão anterior.
  E  lista enxuta ........... mesmos GBMs com só ~19 variáveis-chave (testado e NÃO adotado)
  F  referência ............. regressão logística com as ~19 variáveis-chave (modelo simples, para comparar)
  G  v6 (FINAL) ............. Random Forest + Extra Trees + regressão logística, média de rankings, sem as
                              variáveis de cadastro (scripts/modelo_v6.py). É o modelo em produção.

Simplificação: aqui o ensemble é a média das probabilidades SEM a calibração de Platt (que só muda a escala,
não a ordem dentro de cada modelo). As métricas olham só a ordem dos clientes.

Uso (pela raiz do repositório; leva ~4 min):
    python ia/scripts/avaliar_backtest.py
    python ia/scripts/avaliar_backtest.py --sem-v4     # pula A e B (automático se ia/_arquivo_v4/ não existir)
Saída (ia/saidas/treino_v6/): backtest_por_data.csv, backtest_resumo.csv, backtest_intervalos.csv,
       backtest_<data>_top30.csv e backtest_<data>_exemplo.csv. Sem o código do v4 (removido na organização
       final; está no histórico do git), a saída vai para ia/saidas/treino_v6/sem_v4/ e os oficiais ficam intactos.
"""
import importlib.util
import json
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))
from scripts import explicacoes as ex  # noqa: E402
from scripts import treinar_e_gerar_previsoes as v5  # noqa: E402

warnings.filterwarnings("ignore")
ARQ_V4 = RAIZ / "_arquivo_v4"
CORTES = pd.date_range("2025-08-28", "2026-05-25", freq="30D").strftime("%Y-%m-%d").tolist()
DATA_DESTAQUE = CORTES[-1]
FRAC = 0.10
SAIDA = v5.SAIDA


def carregar_modulo(nome, caminho):
    spec = importlib.util.spec_from_file_location(nome, caminho)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def dias(a, b):
    return (pd.Timestamp(b) - pd.Timestamp(a)).days


def ensemble_gbm(fabricar, ajustar, Xtr, ytr, Xte, features):
    return np.mean([ajustar(n, f, Xtr, ytr).predict_proba(Xte)[:, 1] for n, f in fabricar(features).items()], axis=0)


# ----------------------------------------------------------------------------- CONFIGURAÇÕES
def preparar_v5():
    bruto = v5.engenharia(pd.read_csv(RAIZ / "dados" / "processados" / "snapshots_clientes.csv"))
    bruto[v5.CATS] = bruto[v5.CATS].astype(object)
    return bruto


def config_v5(bruto, corte, alvo, filtrar, features, cats_cols, codificar, logistica=False):
    """Treina na base v5 com o alvo/variáveis dados e pontua os clientes em `corte`."""
    tr = bruto[bruto[v5.DATA].map(lambda d: dias(d, corte) >= 90)]
    if filtrar:
        tr = v5.tabela_treino(tr)
    te = bruto[bruto[v5.DATA] == corte]
    cats = {c: sorted(bruto[c].dropna().astype(str).unique()) for c in cats_cols}
    Xtr, Xte = codificar(tr, features, cats), codificar(te, features, cats)
    y = tr[alvo].to_numpy()
    if logistica:
        m = make_pipeline(SimpleImputer(strategy="median"), StandardScaler(),
                          LogisticRegression(C=0.1, class_weight="balanced", max_iter=2000)).fit(Xtr, y)
        p = m.predict_proba(Xte)[:, 1]
    else:
        p = ensemble_gbm(v5.fabricar, v5.ajustar, Xtr, y, Xte, features)
    return pd.Series(p, index=te[v5.ID].astype(str).to_numpy())


def montar_v4_features(v4, bruto_v5, colunas_v4):
    """Base v5 reduzida às colunas que o v4 conhecia, com a engenharia do v4 (configs B e C)."""
    extras = ["cancelou_90d", "cancelou_90d_qualquer_motivo"]
    df = pd.read_csv(RAIZ / "dados" / "processados" / "snapshots_clientes.csv")
    df = df[[c for c in colunas_v4 if c in df.columns and c != "cancelou_30d"] + extras]
    df = v4.engenharia(df)
    df[v4.CATS] = df[v4.CATS].astype(object)
    feats = [c for c in v4.colunas_modelo(df) if c not in extras]
    return df, feats


def codificar_v4(v4):
    def f(df, features, cats):
        X = df[features].copy()
        for c in v4.CATS:
            X[c] = pd.Categorical(X[c].astype(str), categories=cats[c]).codes.astype("int16")
        return X.astype("float64").replace([np.inf, -np.inf], np.nan)
    return f


def config_v4_original(v4, base_v4, corte):
    tr = base_v4[base_v4["data_referencia"].map(lambda d: dias(d, corte) >= 30)]
    te = base_v4[base_v4["data_referencia"] == corte]
    feats = v4.colunas_modelo(base_v4)
    cats = {c: sorted(base_v4[c].dropna().astype(str).unique()) for c in v4.CATS}
    cod = codificar_v4(v4)
    p = ensemble_gbm(v4.fabricar, v4.ajustar, cod(tr, feats, cats), tr["cancelou_30d"].to_numpy(), cod(te, feats, cats), feats)
    return pd.Series(p, index=te["cliente_id"].astype(str).to_numpy())


def base_v4_completa(v4):
    """Snapshots do v4 até a última data de corte (o CSV arquivado para em 2026-04-25; gera o que faltar)."""
    base = pd.read_csv(ARQ_V4 / "snapshots_clientes_v4.csv")
    faltam = [c for c in CORTES if c not in set(base["data_referencia"])]
    if faltam:
        print(f"  gerando snapshots v4 para {faltam} (~30 s)...")
        prep = v4.ps.preparar_dados(v4.ps.ler_planilhas())
        novos = [v4.ps.criar_snapshot(pd.Timestamp(d).tz_localize(v4.ps.FUSO_SNAPSHOTS).tz_convert("UTC"), prep) for d in faltam]
        base = pd.concat([base] + novos, ignore_index=True)
    base = v4.engenharia(base)
    base[v4.CATS] = base[v4.CATS].astype(object)
    return base


# ----------------------------------------------------------------------------- MÉTRICAS
def medir(score, verdade):
    s = score.reindex(verdade.index).fillna(-np.inf).to_numpy()
    y = verdade.to_numpy()
    k = int(len(y) * FRAC)
    topo = np.argsort(-s)[:k]
    s_fin = np.where(np.isinf(s), np.nanmin(s[~np.isinf(s)]) - 1, s)
    return dict(positivos=int(y.sum()), auc=roc_auc_score(y, s_fin), ap=average_precision_score(y, s_fin),
                acertos_top10=int(y[topo].sum()), recall_top10=y[topo].sum() / max(y.sum(), 1),
                precisao_top10=y[topo].mean(), acertos_top50=int(y[np.argsort(-s)[:50]].sum()))


def config_v6(bruto, corte):
    """Exatamente o modelo de produção (scripts/modelo_v6.py), treinado só com o que se sabia em `corte`."""
    from scripts import modelo_v6 as V6
    tr = v5.tabela_treino(bruto[bruto[v5.DATA].map(lambda d: dias(d, corte) >= 90)])
    te = bruto[bruto[v5.DATA] == corte]
    m = V6.EnsembleV6().fit(tr)
    return pd.Series(m.nota(te), index=te[v5.ID].astype(str).to_numpy())


def main():
    sem_v4 = "--sem-v4" in sys.argv or not ARQ_V4.exists()
    # Sem o v4 a comparação fica incompleta: grava numa subpasta para não sobrescrever os resultados oficiais
    # (que o backend importa e os slides citam).
    saida = SAIDA / "sem_v4" if sem_v4 else SAIDA
    if sem_v4:
        print(f"Código do v4 ausente ({ARQ_V4}): configs A e B puladas. Resultados em {saida}/ "
              f"(os arquivos oficiais em {SAIDA}/ não são alterados).")
    bruto = preparar_v5()
    configs = {}
    if not sem_v4:
        v4 = carregar_modulo("treino_v4", ARQ_V4 / "treinar_e_gerar_previsoes_v4.py")
        base_v4 = base_v4_completa(v4)
        df_b, feats_b = montar_v4_features(v4, bruto, pd.read_csv(ARQ_V4 / "snapshots_clientes_v4.csv", nrows=0).columns)
        cats_b = [c for c in v4.CATS]
        cod_b = codificar_v4(v4)
        configs["A  v4 original"] = lambda c: config_v4_original(v4, base_v4, c)
        configs["B  + horizonte 90 dias"] = lambda c: config_v5(df_b, c, "cancelou_90d_qualquer_motivo", False, feats_b, cats_b, cod_b)
        configs["C  + sem 'Encerramento'"] = lambda c: config_v5(df_b, c, "cancelou_90d", True, feats_b, cats_b, cod_b)
    # Lista do v5 congelada no arquivo de métricas dele: os snapshots ganharam colunas novas no v6 e a regra antiga
    # ("todas as colunas") deixaria de reproduzir o v5.
    feats_v5 = json.loads((RAIZ / "saidas" / "treino_v5" / "metricas.json").read_text(encoding="utf-8"))["variaveis"]
    chave = ex.variaveis_chave()
    configs["D  v5 final"] = lambda c: config_v5(bruto, c, "cancelou_90d", True, feats_v5, v5.CATS, v5.codificar)
    configs["E  lista enxuta (não adotada)"] = lambda c: config_v5(bruto, c, "cancelou_90d", True, chave, ex.CATEGORICAS, v5.codificar)
    configs["F  regressão logística (ref.)"] = lambda c: config_v5(bruto, c, "cancelou_90d", True, chave, ex.CATEGORICAS, v5.codificar, True)
    configs["G  v6 final"] = lambda c: config_v6(bruto, c)

    linhas, destaque, notas = [], {}, {}
    for corte in CORTES:
        te = bruto[bruto[v5.DATA] == corte].set_index(bruto.loc[bruto[v5.DATA] == corte, v5.ID].astype(str))
        print(f"corte {corte}: {len(te)} clientes | pedidos em 90 dias: {te['cancelou_90d'].sum()} sem encerramento, "
              f"{te['cancelou_90d_qualquer_motivo'].sum()} com qualquer motivo")
        for nome, f in configs.items():
            score = f(corte)
            notas.setdefault(nome, {})[corte] = score
            for verdade in ["cancelou_90d", "cancelou_90d_qualquer_motivo"]:
                linhas.append(dict(corte=corte, config=nome, verdade=verdade, **medir(score, te[verdade])))
            if corte == DATA_DESTAQUE:
                destaque[nome] = score
    res = pd.DataFrame(linhas)
    resumo = res.groupby(["verdade", "config"]).agg(
        auc_media=("auc", "mean"), ap_media=("ap", "mean"), positivos=("positivos", "sum"),
        acertos_top10=("acertos_top10", "sum"), precisao_top10_media=("precisao_top10", "mean"),
        acertos_top50=("acertos_top50", "sum")).reset_index()
    resumo["recall_top10"] = resumo.acertos_top10 / resumo.positivos
    saida.mkdir(parents=True, exist_ok=True)
    res.to_csv(saida / "backtest_por_data.csv", index=False)
    resumo.round(4).to_csv(saida / "backtest_resumo.csv", index=False)

    # Lista para a demo: top 30 do v6 na data de destaque e quem de fato pediu cancelamento depois.
    te = bruto[bruto[v5.DATA] == DATA_DESTAQUE].set_index(bruto.loc[bruto[v5.DATA] == DATA_DESTAQUE, v5.ID].astype(str))
    d = destaque["G  v6 final"].sort_values(ascending=False).head(30)
    top = pd.DataFrame({"cliente_id": d.index, "posicao": range(1, len(d) + 1),
                        "pediu_cancelamento_90d": te.loc[d.index, "cancelou_90d_qualquer_motivo"].to_numpy(),
                        "motivo_do_pedido": te.loc[d.index, "motivo_pedido_futuro"].to_numpy()})
    top.to_csv(saida / f"backtest_{DATA_DESTAQUE}_top30.csv", index=False)

    # Exemplo do slide "se tivéssemos rodado em <data>": posição de quem pediu cancelamento em cada versão.
    pos = te[te["cancelou_90d_qualquer_motivo"] == 1]
    exemplo = pd.DataFrame({"cliente_id": pos.index, "motivo_do_pedido": pos["motivo_pedido_futuro"].to_numpy()})
    for nome, rot in (("A  v4 original", "posicao_v4"), ("D  v5 final", "posicao_v5"), ("G  v6 final", "posicao_v6")):
        if nome in destaque:
            r = destaque[nome].reindex(te.index).rank(ascending=False, method="min")
            exemplo[rot] = r.reindex(pos.index).to_numpy()
    exemplo.sort_values("posicao_v6").to_csv(saida / f"backtest_{DATA_DESTAQUE}_exemplo.csv", index=False)

    # Intervalos de confiança (bootstrap por cliente, 2000 sorteios) para os acertos no top 10%.
    from scripts import experimentos as EXP
    ics = []
    for base in ("A  v4 original", "D  v5 final"):
        if base in notas:
            for verdade in ("cancelou_90d", "cancelou_90d_qualquer_motivo"):
                b = EXP.bootstrap(notas[base], notas["G  v6 final"], cortes=CORTES, n=2000, coluna=verdade)
                ics.append(dict(base=base, comparado="G  v6 final", verdade=verdade, **b))
    pd.DataFrame(ics).round(3).to_csv(saida / "backtest_intervalos.csv", index=False)
    print("\nIntervalos de confiança (acertos no top 10%, v6 menos a base):")
    print(pd.DataFrame(ics).round(3).to_string(index=False))

    pd.set_option("display.width", 200)
    for verdade, g in resumo.groupby("verdade"):
        print(f"\n=== Verdade: {verdade} | {len(CORTES)} datas de corte ===")
        print(g.drop(columns="verdade").round(3).to_string(index=False))
    print(f"\nSalvo em {saida}/backtest_*.csv")


if __name__ == "__main__":
    main()
