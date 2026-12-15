#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Treinamento alternativo de modelos de risco de cancelamento (Grupo Interjato).

Entrada : snapshots_clientes.csv (gerado pelo script de construção da base; NUNCA é alterado)
Saída   : pasta --saida com CSV, JSON, modelos .joblib e REPORT.md

Bibliotecas necessárias
    obrigatórias : pip install pandas numpy scipy scikit-learn joblib
    opcionais    : pip install lightgbm xgboost catboost imbalanced-learn shap
    (modelos cuja biblioteca não estiver instalada são ignorados, com aviso no log)

Execução
    python scripts/treinamento/treinamento_ia/treinar_churn_v2.py
    python treinar_churn_v2.py --rapido            # teste de fumaça (poucas buscas)
    python treinar_churn_v2.py --conjunto-features completo   # inclui cadastro "atual"

Protocolos de avaliação
    A) AGRUPADO : StratifiedGroupKFold externo por cliente (nenhum cliente em treino e teste).
                  Tuning, calibração e limiares usam só o treino de cada dobra externa
                  (validação cruzada agrupada interna).
    B) TEMPORAL : treino nas datas antigas, teste nas últimas N datas, com purga
                  (treino só inclui snapshots cujo horizonte de rótulo termina antes do teste).
                  Tuning por validação "expanding window" dentro do treino.
O conjunto de teste jamais é usado para escolher hiperparâmetros, limiares ou calibradores.
"""
from __future__ import annotations

import argparse
import json
import logging
import math
import platform
import time
import warnings
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import joblib
import numpy as np
import pandas as pd
import sklearn
from scipy.stats import loguniform, randint, uniform
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import (ExtraTreesClassifier, HistGradientBoostingClassifier,
                              RandomForestClassifier)
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, log_loss, roc_auc_score
from sklearn.model_selection import ParameterSampler, StratifiedGroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, OrdinalEncoder, QuantileTransformer

warnings.filterwarnings("ignore", category=UserWarning)
warnings.filterwarnings("ignore", category=FutureWarning)
log = logging.getLogger("churn_v2")

# ----------------------------------------------------------------------------
# CONSTANTES
# ----------------------------------------------------------------------------
ID_COL = "cliente_id"
DATE_COL = "data_referencia"
TARGET_CANDIDATES = ("cancelou_30d", "cancelou")
NON_FEATURE = {"fim_janela_previsao"}
# Cadastro cujo valor ATUAL pode não ser o histórico (risco de vazamento temporal).
STATIC_CURRENT = ["segmento_empresa", "area_atuacao", "tipo_contrato", "sla_base", "porte_empresa",
                  "faixa_colaboradores", "uf", "municipio", "capacidade_maxima_pontos"]
LAG_COLS = ["chamados_90d", "chamados_abertos_90d", "chamados_fora_sla_90d", "problemas_zabbix_90d",
            "eventos_zabbix_90d", "contas_atrasadas", "valor_em_atraso", "valor_total_em_aberto",
            "pontos_ativos", "valor_faturado_90d", "faturas_90d"]
TAXAS_ALERTA = (0.005, 0.01, 0.02, 0.03, 0.05, 0.075, 0.10, 0.15, 0.20)
TOP_FRACOES = (0.01, 0.02, 0.05, 0.10)
TOP_N_POR_DATA = (10, 25, 50)
ENSEMBLE = "ensemble_media"

# Resultados do enunciado (modelos anteriores; outro particionamento -> só referência)
BASELINES_ANTERIORES = pd.DataFrame([
    {"protocolo": "agrupado", "modelo": "regressão logística (anterior)", "ap": 0.01798, "auc": 0.64060},
    {"protocolo": "agrupado", "modelo": "random forest (anterior)", "ap": 0.01709, "auc": 0.58179},
    {"protocolo": "temporal", "modelo": "regressão logística (anterior)", "ap": 0.04417, "auc": 0.64449},
    {"protocolo": "temporal", "modelo": "random forest (anterior)", "ap": 0.02326, "auc": 0.68190},
])


# ----------------------------------------------------------------------------
# 1. CARREGAMENTO E VALIDAÇÃO
# ----------------------------------------------------------------------------
def carregar_base(caminho: Path) -> tuple[pd.DataFrame, str]:
    if not caminho.exists():
        raise FileNotFoundError(f"Base não encontrada: {caminho}")
    df = pd.read_csv(caminho, encoding="utf-8-sig", dtype={ID_COL: str})
    alvo = next((c for c in TARGET_CANDIDATES if c in df.columns), None)
    if alvo is None:
        raise ValueError(f"Coluna-alvo não encontrada (esperado: {TARGET_CANDIDATES}).")
    for c in (ID_COL, DATE_COL):
        if c not in df.columns:
            raise ValueError(f"Coluna obrigatória ausente: {c}")
    df[DATE_COL] = pd.to_datetime(df[DATE_COL], errors="raise")
    if df.duplicated([ID_COL, DATE_COL]).any():
        raise ValueError("Há snapshots duplicados (cliente, data).")
    if not set(df[alvo].dropna().unique()) <= {0, 1} or df[alvo].isna().any():
        raise ValueError("A variável-alvo deve conter apenas 0/1 sem nulos.")
    df[alvo] = df[alvo].astype(int)
    df = df.sort_values([DATE_COL, ID_COL]).reset_index(drop=True)

    pos_cli = df.groupby(ID_COL)[alvo].sum()
    if (pos_cli > 1).any():
        log.warning("%d clientes têm mais de 1 snapshot positivo.", int((pos_cli > 1).sum()))
    # snapshots posteriores ao positivo do mesmo cliente seriam pós-evento
    primeira_pos = df[df[alvo] == 1].groupby(ID_COL)[DATE_COL].min()
    pos_evento = df[df[ID_COL].map(primeira_pos).lt(df[DATE_COL])]
    if len(pos_evento):
        log.warning("%d snapshots ocorrem após o positivo do próprio cliente.", len(pos_evento))
    n_datas = df[DATE_COL].nunique()
    log.info("Base: %d linhas | %d clientes | %d datas | %d positivos (%.3f%%)",
             len(df), df[ID_COL].nunique(), n_datas, df[alvo].sum(), 100 * df[alvo].mean())
    return df, alvo


# ----------------------------------------------------------------------------
# 2. ENGENHARIA DE ATRIBUTOS (só passado do próprio cliente / mesma data)
# ----------------------------------------------------------------------------
def engenharia_atributos(df: pd.DataFrame, cadencia_dias: int) -> tuple[pd.DataFrame, list[str]]:
    """Cria atributos usando apenas snapshots ANTERIORES do mesmo cliente ou a mesma data.
    Não usa o alvo e não olha para o futuro. O DataFrame original não é modificado."""
    out = df.copy()
    novos: list[str] = []

    def add(nome: str, serie: pd.Series):
        out[nome] = serie.replace([np.inf, -np.inf], np.nan)
        novos.append(nome)

    def razao(a: str, b: str):
        if a in out and b in out:
            return out[a] / out[b].replace(0, np.nan)
        return None

    g = out.groupby(ID_COL, sort=False)
    lacuna = (out[DATE_COL] - g[DATE_COL].shift(1)).dt.days
    anterior_valido = lacuna.between(1, cadencia_dias * 1.5)
    for c in LAG_COLS:
        if c in out:
            add(f"{c}__delta", (out[c] - g[c].shift(1)).where(anterior_valido))
    for c in ("chamados_90d", "problemas_zabbix_90d", "valor_faturado_90d"):
        if c in out:
            hist = g[c].transform(lambda s: s.shift(1).expanding().mean())
            add(f"{c}__vs_hist", out[c] - hist)

    for nome, (a, b) in {
        "chamados_por_ponto": ("chamados_90d", "pontos_ativos"),
        "problemas_zabbix_por_ponto": ("problemas_zabbix_90d", "pontos_ativos"),
        "valor_faturado_por_ponto": ("valor_faturado_90d", "pontos_ativos"),
        "share_chamados_fora_sla": ("chamados_fora_sla_90d", "chamados_90d"),
        "share_chamados_escalados": ("chamados_escalados_90d", "chamados_90d"),
        "share_chamados_abertos": ("chamados_abertos_90d", "chamados_90d"),
        "share_valor_em_atraso": ("valor_em_atraso", "valor_total_em_aberto"),
    }.items():
        r = razao(a, b)
        if r is not None:
            add(nome, r)
    if "pontos_encerrados_90d" in out and "pontos_ativos" in out:
        tot = (out["pontos_ativos"] + out["pontos_encerrados_90d"]).replace(0, np.nan)
        add("share_pontos_encerrados", out["pontos_encerrados_90d"] / tot)

    for c in ("chamados_90d", "problemas_zabbix_90d", "valor_em_atraso", "valor_faturado_90d"):
        if c in out:
            add(f"{c}__rank_data", out.groupby(DATE_COL)[c].rank(pct=True))
    return out, novos


def selecionar_features(df: pd.DataFrame, alvo: str, conjunto: str) -> tuple[list[str], list[str]]:
    excl = {ID_COL, DATE_COL, alvo} | NON_FEATURE
    cols = [c for c in df.columns if c not in excl and not c.startswith("cancel")]
    if conjunto == "conservador":
        cols = [c for c in cols if c not in STATIC_CURRENT]
    cols = [c for c in cols if df[c].nunique(dropna=True) > 1]
    num = [c for c in cols if pd.api.types.is_numeric_dtype(df[c])]
    cat = [c for c in cols if c not in num]
    return num, cat


def preparar_X(df: pd.DataFrame, num: list[str], cat: list[str]) -> pd.DataFrame:
    X = df[num + cat].copy()
    X[num] = X[num].astype(float).replace([np.inf, -np.inf], np.nan)
    for c in cat:
        X[c] = X[c].astype(object).where(X[c].notna(), "__ausente__").astype(str)
    return X


# ----------------------------------------------------------------------------
# 3. MODELOS
# ----------------------------------------------------------------------------
@dataclass
class ModelSpec:
    name: str
    prep: str                      # arvore_nan | arvore_imputa | linear
    build: Callable
    space: dict
    defaults: dict
    tuned: bool = True
    baseline: bool = False
    shap_ok: bool = False


SPW = [1, 5, 20, 60]  # scale_pos_weight candidatos (prevalência ~0,6% => razão ~160)


def criar_specs(args) -> list[ModelSpec]:
    specs: list[ModelSpec] = []
    nj = args.n_jobs

    specs.append(ModelSpec(
        "hist_gb", "arvore_nan",
        lambda p, s, n: HistGradientBoostingClassifier(random_state=s, early_stopping=False, **p),
        dict(learning_rate=loguniform(0.01, 0.2), max_iter=randint(50, 400), max_leaf_nodes=randint(4, 24),
             min_samples_leaf=randint(20, 200), l2_regularization=loguniform(0.1, 50),
             max_depth=[None, 3, 4, 6], class_weight=[None, "balanced"]),
        dict(learning_rate=0.05, max_iter=150, max_leaf_nodes=8, min_samples_leaf=50,
             l2_regularization=5.0, max_depth=4, class_weight="balanced")))

    specs.append(ModelSpec(
        "extra_trees", "arvore_imputa",
        lambda p, s, n: ExtraTreesClassifier(random_state=s, n_jobs=n, **p),
        dict(n_estimators=[300, 600], max_depth=[None, 6, 10, 16], min_samples_leaf=randint(3, 40),
             max_features=["sqrt", "log2", 0.3], class_weight=[None, "balanced", "balanced_subsample"]),
        dict(n_estimators=300, max_depth=10, min_samples_leaf=10, max_features="sqrt",
             class_weight="balanced_subsample"), shap_ok=True))

    try:
        import lightgbm  # noqa: F401
        from lightgbm import LGBMClassifier
        specs.append(ModelSpec(
            "lightgbm", "arvore_nan",
            lambda p, s, n: LGBMClassifier(random_state=s, n_jobs=n, verbose=-1, subsample_freq=1,
                                           deterministic=True, force_row_wise=True, **p),
            dict(n_estimators=randint(100, 500), learning_rate=loguniform(0.01, 0.1), num_leaves=randint(4, 24),
                 min_child_samples=randint(30, 200), subsample=uniform(0.6, 0.4),
                 colsample_bytree=uniform(0.5, 0.5), reg_lambda=loguniform(0.1, 50),
                 reg_alpha=loguniform(1e-3, 5), scale_pos_weight=SPW),
            dict(n_estimators=200, learning_rate=0.03, num_leaves=8, min_child_samples=60, subsample=0.8,
                 colsample_bytree=0.7, reg_lambda=10.0, reg_alpha=0.1, scale_pos_weight=20), shap_ok=True))
    except ImportError:
        log.warning("lightgbm ausente: modelo ignorado (pip install lightgbm).")

    try:
        from xgboost import XGBClassifier
        specs.append(ModelSpec(
            "xgboost", "arvore_nan",
            lambda p, s, n: XGBClassifier(random_state=s, n_jobs=n, tree_method="hist",
                                          eval_metric="aucpr", **p),
            dict(n_estimators=randint(100, 500), max_depth=randint(2, 6), learning_rate=loguniform(0.01, 0.15),
                 subsample=uniform(0.6, 0.4), colsample_bytree=uniform(0.5, 0.5),
                 min_child_weight=loguniform(1, 30), reg_lambda=loguniform(0.5, 50),
                 reg_alpha=loguniform(1e-3, 5), scale_pos_weight=SPW),
            dict(n_estimators=200, max_depth=3, learning_rate=0.03, subsample=0.8, colsample_bytree=0.7,
                 min_child_weight=5, reg_lambda=10.0, reg_alpha=0.1, scale_pos_weight=20), shap_ok=True))
    except ImportError:
        log.warning("xgboost ausente: modelo ignorado (pip install xgboost).")

    try:
        from catboost import CatBoostClassifier
        specs.append(ModelSpec(
            "catboost", "arvore_nan",
            lambda p, s, n: CatBoostClassifier(random_seed=s, thread_count=n, verbose=0,
                                               allow_writing_files=False, **p),
            dict(iterations=randint(150, 600), depth=randint(3, 7), learning_rate=loguniform(0.01, 0.12),
                 l2_leaf_reg=loguniform(1, 30), scale_pos_weight=SPW),
            dict(iterations=300, depth=4, learning_rate=0.04, l2_leaf_reg=10, scale_pos_weight=20),
            shap_ok=True))
    except ImportError:
        log.warning("catboost ausente: modelo ignorado (pip install catboost).")

    try:
        from imblearn.ensemble import BalancedRandomForestClassifier, EasyEnsembleClassifier
        specs.append(ModelSpec(
            "balanced_rf", "arvore_imputa",
            lambda p, s, n: BalancedRandomForestClassifier(
                random_state=s, n_jobs=n, sampling_strategy="all", replacement=True, bootstrap=False, **p),
            dict(n_estimators=[200, 400], max_depth=[None, 6, 10], min_samples_leaf=randint(1, 20),
                 max_features=["sqrt", "log2"]),
            dict(n_estimators=200, max_depth=8, min_samples_leaf=5, max_features="sqrt")))
        specs.append(ModelSpec(
            "easy_ensemble", "arvore_imputa",
            lambda p, s, n: EasyEnsembleClassifier(random_state=s, n_jobs=n, **p),
            dict(n_estimators=[10, 20, 40]), dict(n_estimators=20)))
    except ImportError:
        log.warning("imbalanced-learn ausente: BalancedRF/EasyEnsemble ignorados (pip install imbalanced-learn).")

    if args.baselines:
        specs.append(ModelSpec(
            "base_logreg", "linear",
            lambda p, s, n: LogisticRegression(class_weight="balanced", max_iter=2000, random_state=s, **p),
            {}, dict(C=1.0), tuned=False, baseline=True))
        specs.append(ModelSpec(
            "base_rf", "arvore_imputa",
            lambda p, s, n: RandomForestClassifier(n_estimators=300, min_samples_leaf=5,
                                                   class_weight="balanced_subsample", random_state=s,
                                                   n_jobs=n, **p),
            {}, {}, tuned=False, baseline=True, shap_ok=True))

    if args.modelos != "todos":
        pedidos = {m.strip() for m in args.modelos.split(",")}
        specs = [s for s in specs if s.name in pedidos]
    if not specs:
        raise RuntimeError("Nenhum modelo disponível.")
    log.info("Modelos: %s", [s.name for s in specs])
    return specs


def construir_preprocessador(prep: str, num: list[str], cat: list[str]) -> ColumnTransformer:
    if prep == "linear":
        num_t = Pipeline([("imp", SimpleImputer(strategy="median", keep_empty_features=True)),
                          ("qt", QuantileTransformer(n_quantiles=200, output_distribution="normal",
                                                     random_state=0))])
        cat_t = OneHotEncoder(handle_unknown="infrequent_if_exist", min_frequency=0.01, sparse_output=False)
    else:
        num_t = (SimpleImputer(strategy="median", keep_empty_features=True)
                 if prep == "arvore_imputa" else "passthrough")  # GBMs preservam NaN
        cat_t = OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1)
    partes = []
    if num:
        partes.append(("num", num_t, num))
    if cat:
        partes.append(("cat", cat_t, cat))
    return ColumnTransformer(partes, remainder="drop", verbose_feature_names_out=False)


def montar_pipeline(spec: ModelSpec, params: dict, num, cat, seed: int, n_jobs: int) -> Pipeline:
    return Pipeline([("prep", construir_preprocessador(spec.prep, num, cat)),
                     ("clf", spec.build(params, seed, n_jobs))])


def n_amostras(space: dict, n_iter: int) -> int:
    if space and all(isinstance(v, list) for v in space.values()):
        return min(n_iter, int(np.prod([len(v) for v in space.values()])))
    return n_iter


# ----------------------------------------------------------------------------
# 4. MÉTRICAS, CALIBRAÇÃO E LIMIARES
# ----------------------------------------------------------------------------
def safe_ap(y, s) -> float:
    y = np.asarray(y)
    return float(average_precision_score(y, s)) if y.sum() > 0 else float("nan")


def safe_auc(y, s) -> float:
    y = np.asarray(y)
    return float(roc_auc_score(y, s)) if 0 < y.sum() < len(y) else float("nan")


def f_beta(p: float, r: float, beta: float) -> float:
    b2 = beta ** 2
    return (1 + b2) * p * r / (b2 * p + r) if (b2 * p + r) > 0 else 0.0


class Platt:
    """Calibração sigmoide (Platt) sobre o logit do score; ajustada em previsões fora-da-amostra."""

    @staticmethod
    def _z(s):
        s = np.clip(np.asarray(s, float), 1e-6, 1 - 1e-6)
        return np.log(s / (1 - s)).reshape(-1, 1)

    def fit(self, s, y):
        self.m = LogisticRegression(C=1e6, max_iter=1000).fit(self._z(s), y)
        return self

    def predict(self, s):
        return self.m.predict_proba(self._z(s))[:, 1]

    @property
    def coef(self):
        return float(self.m.coef_[0, 0]), float(self.m.intercept_[0])


def tabela_calibracao(y, p, bins: int = 10) -> pd.DataFrame:
    y, p = np.asarray(y), np.asarray(p, float)
    b = pd.qcut(pd.Series(p).rank(method="first"), min(bins, len(p)), labels=False)
    t = pd.DataFrame({"bin": b, "p": p, "y": y}).groupby("bin").agg(
        n=("y", "size"), prob_media=("p", "mean"), taxa_observada=("y", "mean"), positivos=("y", "sum"))
    return t.reset_index()


def ece(y, p, bins: int = 10) -> float:
    t = tabela_calibracao(y, p, bins)
    return float((t["n"] * (t["prob_media"] - t["taxa_observada"]).abs()).sum() / t["n"].sum())


def topk(y, p, frac: float) -> dict:
    k = max(1, int(math.ceil(frac * len(y))))
    idx = np.argsort(-p, kind="stable")[:k]
    tp = int(y[idx].sum())
    prec = tp / k
    return {"k": k, "precision": prec, "recall": tp / y.sum() if y.sum() else float("nan"),
            "lift": prec / y.mean() if y.mean() > 0 else float("nan")}


def planejar_limiares(oof_prob: np.ndarray, y_oof: np.ndarray, beta: float) -> dict:
    """Escolhe limiares SOMENTE com previsões fora-da-amostra do treino."""
    melhor = (-1.0, None, None)
    for taxa in TAXAS_ALERTA:
        thr = float(np.quantile(oof_prob, 1 - taxa))
        pred = oof_prob >= thr
        tp = int((pred & (y_oof == 1)).sum())
        p = tp / max(int(pred.sum()), 1)
        r = tp / max(int(y_oof.sum()), 1)
        f = f_beta(p, r, beta)
        if f > melhor[0]:
            melhor = (f, taxa, thr)
    return {"thr_fbeta": melhor[2], "taxa_fbeta": melhor[1], "thr_top2": float(np.quantile(oof_prob, 0.98))}


def resumir(y, prob, preds: dict, clientes, datas) -> dict:
    y = np.asarray(y)
    prob = np.asarray(prob, float)
    n, prev = len(y), float(y.mean())
    r = {"n": n, "positivos": int(y.sum()), "prevalencia": prev,
         "ap": safe_ap(y, prob), "auc": safe_auc(y, prob)}
    r["ap_sobre_prevalencia"] = r["ap"] / prev if prev > 0 else float("nan")
    r["brier"] = float(brier_score_loss(y, prob))
    base = prev * (1 - prev)
    r["brier_skill"] = 1 - r["brier"] / base if base > 0 else float("nan")
    r["logloss"] = float(log_loss(y, np.clip(prob, 1e-6, 1 - 1e-6), labels=[0, 1]))
    r["ece"] = ece(y, prob)
    for f in TOP_FRACOES:
        t = topk(y, prob, f)
        r[f"precision@{int(f * 100)}%"], r[f"recall@{int(f * 100)}%"], r[f"lift@{int(f * 100)}%"] = (
            t["precision"], t["recall"], t["lift"])
    clientes = np.asarray(clientes)
    for nome, pred in preds.items():
        pred = np.asarray(pred, bool)
        tp = int((pred & (y == 1)).sum()); fp = int((pred & (y == 0)).sum())
        fn = int((~pred & (y == 1)).sum()); tn = int((~pred & (y == 0)).sum())
        p = tp / (tp + fp) if tp + fp else 0.0
        rc = tp / (tp + fn) if tp + fn else float("nan")
        r.update({f"{nome}_alertas": tp + fp, f"{nome}_precision": p, f"{nome}_recall": rc,
                  f"{nome}_f1": f_beta(p, rc, 1.0) if tp + fn else float("nan"),
                  f"{nome}_tp": tp, f"{nome}_fp": fp, f"{nome}_fn": fn, f"{nome}_tn": tn,
                  f"{nome}_clientes_alertados": int(pd.Series(clientes[pred]).nunique())})
    d = pd.DataFrame({"d": np.asarray(datas), "p": prob, "y": y})
    d["rank"] = d.groupby("d")["p"].rank(method="first", ascending=False)
    for k in TOP_N_POR_DATA:
        sel = d["rank"] <= k
        tp = int(d.loc[sel, "y"].sum())
        r[f"top{k}_por_data_precision"] = tp / max(int(sel.sum()), 1)
        r[f"top{k}_por_data_recall"] = tp / y.sum() if y.sum() else float("nan")
    return r


def tabela_taxas(y, prob) -> pd.DataFrame:
    y, prob = np.asarray(y), np.asarray(prob, float)
    linhas = []
    for taxa in TAXAS_ALERTA:
        t = topk(y, prob, taxa)
        idx = np.argsort(-prob, kind="stable")[:t["k"]]
        linhas.append({"taxa_alerta": taxa, "alertas": t["k"], "tp": int(y[idx].sum()),
                       "precision": t["precision"], "recall": t["recall"], "lift": t["lift"],
                       "prob_limiar": float(prob[idx].min())})
    return pd.DataFrame(linhas)


def ic_bootstrap_ap(y, s, clientes, n_boot: int, seed: int) -> tuple[float, float]:
    """IC95% de AP por bootstrap em blocos de cliente (respeita dependência entre snapshots)."""
    y, s = np.asarray(y), np.asarray(s, float)
    grupos = list(pd.Series(np.arange(len(y))).groupby(np.asarray(clientes)).apply(lambda x: x.values))
    rng = np.random.default_rng(seed)
    aps = []
    for _ in range(n_boot):
        sel = rng.integers(0, len(grupos), len(grupos))
        idx = np.concatenate([grupos[i] for i in sel])
        if y[idx].sum() > 0:
            aps.append(average_precision_score(y[idx], s[idx]))
    return (float(np.percentile(aps, 2.5)), float(np.percentile(aps, 97.5))) if aps else (float("nan"),) * 2


# ----------------------------------------------------------------------------
# 5. TREINO + BUSCA DE HIPERPARÂMETROS (apenas dados de treino)
# ----------------------------------------------------------------------------
def ajustar_modelo(spec: ModelSpec, Xd: pd.DataFrame, yd: np.ndarray, folds, Xt: pd.DataFrame,
                   num, cat, args, guardar_pipe: bool, log_busca: list, contexto: str) -> dict:
    t0 = time.time()
    configs = [spec.defaults]
    if spec.tuned and spec.space:
        configs += list(ParameterSampler(spec.space, n_amostras(spec.space, args.n_iter), random_state=args.seed))
    melhor = None
    for i, params in enumerate(configs):
        oof = np.full(len(yd), np.nan)
        for tr, va in folds:
            if yd[tr].sum() < 3:
                continue
            pipe = montar_pipeline(spec, params, num, cat, args.seed, args.n_jobs)
            pipe.fit(Xd.iloc[tr], yd[tr])
            oof[va] = pipe.predict_proba(Xd.iloc[va])[:, 1]
        m = ~np.isnan(oof)
        ap = safe_ap(yd[m], oof[m]) if m.any() else float("nan")
        log_busca.append({"contexto": contexto, "modelo": spec.name, "config": i, "ap_oof_treino": ap,
                          "params": json.dumps(params, default=str)})
        if not np.isnan(ap) and (melhor is None or ap > melhor["ap"]):
            melhor = {"ap": ap, "params": params, "oof": oof, "mask": m}
    if melhor is None:
        raise RuntimeError(f"{spec.name}: nenhuma configuração produziu validação válida.")
    pipe = montar_pipeline(spec, melhor["params"], num, cat, args.seed, args.n_jobs)
    pipe.fit(Xd, yd)
    out = {"params": melhor["params"], "dev_ap": melhor["ap"], "oof_raw": melhor["oof"], "oof_mask": melhor["mask"],
           "test_raw": pipe.predict_proba(Xt)[:, 1], "segundos": time.time() - t0}
    if guardar_pipe:
        out["pipe"] = pipe
    log.info("  %-14s AP(oof treino)=%.4f  [%.0fs]", spec.name, melhor["ap"], out["segundos"])
    return out


def calibrar(r: dict, yd: np.ndarray) -> dict:
    m = r["oof_mask"]
    platt = Platt().fit(r["oof_raw"][m], yd[m])
    iso = IsotonicRegression(out_of_bounds="clip", y_min=0, y_max=1).fit(r["oof_raw"][m], yd[m])
    oof_prob = np.full(len(yd), np.nan)
    oof_prob[m] = platt.predict(r["oof_raw"][m])
    return {"platt": platt, "oof_prob": oof_prob, "test_prob": platt.predict(r["test_raw"]),
            "test_iso": iso.predict(r["test_raw"])}


def rodar_particao(dev, teste, folds, specs, alvo, num, cat, args, guardar_pipe, log_busca, contexto):
    Xd, Xt = preparar_X(dev, num, cat), preparar_X(teste, num, cat)
    yd = dev[alvo].to_numpy()
    saidas = {}
    for spec in specs:
        r = ajustar_modelo(spec, Xd, yd, folds, Xt, num, cat, args, guardar_pipe, log_busca, contexto)
        r.update(calibrar(r, yd))
        r["spec"] = spec
        saidas[spec.name] = r
    membros = [n for n, r in saidas.items() if not r["spec"].baseline]
    if len(membros) >= 2:
        saidas[ENSEMBLE] = {
            "oof_prob": np.mean([saidas[n]["oof_prob"] for n in membros], axis=0),
            "oof_mask": saidas[membros[0]]["oof_mask"],
            "test_prob": np.mean([saidas[n]["test_prob"] for n in membros], axis=0),
            "test_iso": np.mean([saidas[n]["test_iso"] for n in membros], axis=0),
            "test_raw": np.full(len(teste), np.nan), "membros": membros, "params": {}, "dev_ap": float("nan")}
        m = saidas[ENSEMBLE]["oof_mask"]
        saidas[ENSEMBLE]["dev_ap"] = safe_ap(yd[m], saidas[ENSEMBLE]["oof_prob"][m])
    for nome, r in saidas.items():
        m = r["oof_mask"]
        r["plano"] = planejar_limiares(r["oof_prob"][m], yd[m], args.fbeta)
    return saidas, yd


# ----------------------------------------------------------------------------
# 6. PROTOCOLOS
# ----------------------------------------------------------------------------
def executar_agrupado(df, alvo, num, cat, specs, args, log_busca):
    log.info("== Protocolo AGRUPADO: %d dobras externas por cliente ==", args.outer_splits)
    sgkf = StratifiedGroupKFold(n_splits=args.outer_splits, shuffle=True, random_state=args.seed)
    linhas, pool = [], {}
    for k, (tr, te) in enumerate(sgkf.split(df, df[alvo], df[ID_COL])):
        dev, teste = df.iloc[tr].reset_index(drop=True), df.iloc[te].reset_index(drop=True)
        assert not (set(dev[ID_COL]) & set(teste[ID_COL])), "Cliente em treino e teste!"
        inner = StratifiedGroupKFold(n_splits=args.inner_splits, shuffle=True, random_state=args.seed + k)
        folds = list(inner.split(dev, dev[alvo], dev[ID_COL]))
        log.info("Dobra %d/%d: treino=%d (pos=%d) teste=%d (pos=%d)", k + 1, args.outer_splits,
                 len(dev), dev[alvo].sum(), len(teste), teste[alvo].sum())
        saidas, _ = rodar_particao(dev, teste, folds, specs, alvo, num, cat, args, False, log_busca, f"agrupado_f{k}")
        yt = teste[alvo].to_numpy()
        for nome, r in saidas.items():
            preds = {"fbeta": r["test_prob"] >= r["plano"]["thr_fbeta"],
                     "top2": r["test_prob"] >= r["plano"]["thr_top2"]}
            linha = resumir(yt, r["test_prob"], preds, teste[ID_COL], teste[DATE_COL])
            linha.update(protocolo="agrupado", modelo=nome, dobra=k,
                         params=json.dumps(r["params"], default=str), ap_oof_treino=r["dev_ap"])
            linhas.append(linha)
            p = pool.setdefault(nome, {c: [] for c in ("y", "prob", "raw", "iso", "fbeta", "top2", "cli", "dat")})
            p["y"].append(yt); p["prob"].append(r["test_prob"]); p["raw"].append(r["test_raw"])
            p["iso"].append(r["test_iso"]); p["fbeta"].append(preds["fbeta"]); p["top2"].append(preds["top2"])
            p["cli"].append(teste[ID_COL].to_numpy()); p["dat"].append(teste[DATE_COL].to_numpy())
    return pd.DataFrame(linhas), {n: {c: np.concatenate(v) for c, v in d.items()} for n, d in pool.items()}


def folds_temporais(dev: pd.DataFrame, n_splits: int, horizonte: pd.Timedelta):
    ud = pd.DatetimeIndex(dev[DATE_COL].unique()).sort_values()
    min_treino = max(3, len(ud) // 2)
    restantes = len(ud) - min_treino
    n_splits = max(1, min(n_splits, restantes))
    bloco = max(1, restantes // n_splits)
    folds = []
    for i in range(n_splits):
        ini = min_treino + i * bloco
        fim = len(ud) if i == n_splits - 1 else ini + bloco
        d_te = ud[ini:fim]
        tr = np.where(dev[DATE_COL] + horizonte <= d_te.min())[0]   # purga: rótulo do treino termina antes do teste
        va = np.where(dev[DATE_COL].isin(d_te))[0]
        folds.append((tr, va))
    return folds


def executar_temporal(df, alvo, num, cat, specs, args, log_busca):
    horizonte = pd.Timedelta(days=args.horizonte_dias)
    datas = pd.DatetimeIndex(df[DATE_COL].unique()).sort_values()
    datas_teste = datas[-args.temporal_test_dates:]
    ini_teste = datas_teste.min()
    dev_mask = df[DATE_COL] + horizonte <= ini_teste
    dev = df[dev_mask].reset_index(drop=True)
    teste = df[df[DATE_COL].isin(datas_teste)].reset_index(drop=True)
    log.info("== Protocolo TEMPORAL ==\n  treino: %s a %s (%d linhas, %d pos) | purgadas: %d linhas\n"
             "  teste : %s a %s (%d linhas, %d pos)",
             dev[DATE_COL].min().date(), dev[DATE_COL].max().date(), len(dev), dev[alvo].sum(),
             int((~dev_mask & ~df[DATE_COL].isin(datas_teste)).sum()),
             teste[DATE_COL].min().date(), teste[DATE_COL].max().date(), len(teste), teste[alvo].sum())
    assert dev[DATE_COL].max() + horizonte <= teste[DATE_COL].min()
    folds = folds_temporais(dev, args.temporal_inner_splits, horizonte)
    saidas, yd = rodar_particao(dev, teste, folds, specs, alvo, num, cat, args, True, log_busca, "temporal")
    yt = teste[alvo].to_numpy()
    linhas = []
    for nome, r in saidas.items():
        preds = {"fbeta": r["test_prob"] >= r["plano"]["thr_fbeta"], "top2": r["test_prob"] >= r["plano"]["thr_top2"]}
        linha = resumir(yt, r["test_prob"], preds, teste[ID_COL], teste[DATE_COL])
        lo, hi = ic_bootstrap_ap(yt, r["test_prob"], teste[ID_COL], args.bootstrap, args.seed)
        linha.update(protocolo="temporal", modelo=nome, dobra=-1, ap_ic95_inf=lo, ap_ic95_sup=hi,
                     params=json.dumps(r["params"], default=str), ap_oof_treino=r["dev_ap"])
        linhas.append(linha)
    return pd.DataFrame(linhas), saidas, dev, teste, yt, yd


def resumo_agrupado(linhas: pd.DataFrame, pool: dict, args) -> tuple[pd.DataFrame, dict]:
    out, calib = [], {}
    for nome, p in pool.items():
        preds = {"fbeta": p["fbeta"], "top2": p["top2"]}
        r = resumir(p["y"], p["prob"], preds, p["cli"], p["dat"])
        lo, hi = ic_bootstrap_ap(p["y"], p["prob"], p["cli"], args.bootstrap, args.seed)
        fol = linhas[linhas["modelo"] == nome]
        r.update(protocolo="agrupado", modelo=nome, ap_ic95_inf=lo, ap_ic95_sup=hi,
                 ap_media_dobras=fol["ap"].mean(), ap_dp_dobras=fol["ap"].std(),
                 auc_media_dobras=fol["auc"].mean(), auc_dp_dobras=fol["auc"].std())
        out.append(r)
        calib[nome] = p
    return pd.DataFrame(out), calib


def tabelas_calibracao(nome_proto: str, y, comp: dict[str, dict]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """comp[modelo] = dict(prob, raw, iso). Retorna (comparação Brier/ECE, tabela de confiabilidade)."""
    comparacao, conf = [], []
    for nome, d in comp.items():
        linha = {"protocolo": nome_proto, "modelo": nome,
                 "brier_platt": brier_score_loss(y, d["prob"]), "brier_isotonica": brier_score_loss(y, d["iso"]),
                 "ece_platt": ece(y, d["prob"]), "ece_isotonica": ece(y, d["iso"])}
        raw = np.asarray(d["raw"], float)
        linha["brier_bruto"] = brier_score_loss(y, raw) if not np.isnan(raw).any() else float("nan")
        linha["ece_bruto"] = ece(y, raw) if not np.isnan(raw).any() else float("nan")
        comparacao.append(linha)
        t = tabela_calibracao(y, d["prob"])
        t.insert(0, "modelo", nome); t.insert(0, "protocolo", nome_proto)
        conf.append(t)
    return pd.DataFrame(comparacao), pd.concat(conf, ignore_index=True)


# ----------------------------------------------------------------------------
# 7. EXPLICABILIDADE E EXPORTAÇÃO
# ----------------------------------------------------------------------------
def importancia_variaveis(saidas, teste, yt, num, cat, args, pasta: Path):
    cand = {n: r for n, r in saidas.items() if "pipe" in r}
    if not cand:
        return None
    melhor = max(cand, key=lambda n: -1 if np.isnan(cand[n]["dev_ap"]) else cand[n]["dev_ap"])  # escolha só com treino
    pipe = cand[melhor]["pipe"]
    X = preparar_X(teste, num, cat)
    log.info("Importância por permutação (modelo escolhido pelo AP de treino: %s)", melhor)
    pi = permutation_importance(pipe, X, yt, scoring="average_precision", n_repeats=args.perm_repeats,
                                random_state=args.seed, n_jobs=1)
    imp = pd.DataFrame({"variavel": X.columns, "queda_ap_media": pi.importances_mean,
                        "queda_ap_dp": pi.importances_std}).sort_values("queda_ap_media", ascending=False)
    imp.insert(0, "modelo", melhor)
    imp.to_csv(pasta / "importancia_permutacao.csv", index=False)

    shap_df = None
    if args.shap:
        try:
            import shap
            shap_cands = {n: r for n, r in cand.items() if r["spec"].shap_ok}
            if shap_cands:
                ms = max(shap_cands, key=lambda n: -1 if np.isnan(shap_cands[n]["dev_ap"]) else shap_cands[n]["dev_ap"])
                pp = shap_cands[ms]["pipe"]
                rng = np.random.default_rng(args.seed)
                pos = np.where(yt == 1)[0]
                neg = rng.choice(np.where(yt == 0)[0], size=min(2000, int((yt == 0).sum())), replace=False)
                idx = np.concatenate([pos, neg])
                Xt = pp.named_steps["prep"].transform(X.iloc[idx])
                nomes = pp.named_steps["prep"].get_feature_names_out()
                sv = shap.TreeExplainer(pp.named_steps["clf"]).shap_values(Xt)
                if isinstance(sv, list):
                    sv = sv[1]
                sv = np.asarray(sv)
                if sv.ndim == 3:
                    sv = sv[..., 1]
                shap_df = pd.DataFrame({"modelo": ms, "variavel": nomes, "shap_abs_medio": np.abs(sv).mean(0)}
                                       ).sort_values("shap_abs_medio", ascending=False)
                shap_df.to_csv(pasta / "importancia_shap.csv", index=False)
        except Exception as e:  # SHAP é opcional
            log.warning("SHAP não executado: %s", e)
    return imp, shap_df, melhor


def pontuar_risco(artefato: dict, df_novo: pd.DataFrame) -> pd.DataFrame:
    """Uso futuro: aplica um modelo exportado. df_novo deve ter as colunas-base da tabela de snapshots
    (as features derivadas devem ser geradas com engenharia_atributos sobre o histórico do cliente)."""
    X = preparar_X(df_novo, artefato["num"], artefato["cat"])
    bruto = artefato["pipeline"].predict_proba(X)[:, 1]
    a, b = artefato["platt_coef"], artefato["platt_intercept"]
    z = np.log(np.clip(bruto, 1e-6, 1 - 1e-6) / (1 - np.clip(bruto, 1e-6, 1 - 1e-6)))
    prob = 1 / (1 + np.exp(-(a * z + b)))
    ref = np.sort(artefato["oof_prob_referencia"])
    score = 100 * np.searchsorted(ref, prob, side="right") / len(ref)   # percentil de risco 0-100
    return pd.DataFrame({"prob_calibrada": prob, "pontuacao_risco_0_100": score,
                         "alerta": prob >= artefato["limiares"]["thr_fbeta"]})


def exportar_modelos(saidas, num, cat, pasta: Path, args):
    destino = pasta / "modelos"
    destino.mkdir(exist_ok=True)
    for nome, r in saidas.items():
        if "pipe" not in r:
            continue
        a, b = r["platt"].coef
        m = r["oof_mask"]
        joblib.dump({"modelo": nome, "pipeline": r["pipe"], "num": num, "cat": cat, "params": r["params"],
                     "platt_coef": a, "platt_intercept": b, "limiares": r["plano"],
                     "oof_prob_referencia": r["oof_prob"][m], "versao_sklearn": sklearn.__version__,
                     "seed": args.seed, "aviso": "Treinado só com o período de treino temporal; "
                                                 "refaça o ajuste com todos os dados antes de usar em produção."},
                    destino / f"{nome}.joblib")
    if ENSEMBLE in saidas:
        (destino / f"{ENSEMBLE}.json").write_text(json.dumps(
            {"membros": saidas[ENSEMBLE]["membros"], "regra": "média das probabilidades calibradas (Platt)",
             "limiares": saidas[ENSEMBLE]["plano"]}, indent=2), encoding="utf-8")


# ----------------------------------------------------------------------------
# 8. RELATÓRIO
# ----------------------------------------------------------------------------
def md_tabela(df: pd.DataFrame, casas: int = 4) -> str:
    if df is None or df.empty:
        return "_(sem dados)_\n"
    cab = "| " + " | ".join(map(str, df.columns)) + " |\n|" + "---|" * len(df.columns) + "\n"
    linhas = []
    for _, row in df.iterrows():
        cel = []
        for v in row:
            cel.append(f"{v:.{casas}f}" if isinstance(v, (float, np.floating)) and not pd.isna(v)
                       else ("" if pd.isna(v) else str(v)))
        linhas.append("| " + " | ".join(cel) + " |")
    return cab + "\n".join(linhas) + "\n"


def tabela_principal(res: pd.DataFrame) -> pd.DataFrame:
    cols = ["modelo", "ap", "ap_ic95_inf", "ap_ic95_sup", "ap_sobre_prevalencia", "auc", "brier_skill", "ece",
            "precision@2%", "recall@2%", "precision@5%", "recall@5%",
            "fbeta_alertas", "fbeta_precision", "fbeta_recall", "top10_por_data_precision"]
    t = res[[c for c in cols if c in res.columns]].copy()
    return t.sort_values("ap", ascending=False)


def gerar_relatorio(pasta: Path, args, info: dict, res_g, res_t, folds_g, comp_g, comp_t, tx_g, tx_t,
                    imp, melhor_busca):
    L = []
    L.append("# Relatório — abordagem alternativa de treinamento (risco de cancelamento)\n")
    L.append(f"Gerado automaticamente. Semente: `{args.seed}`. Conjunto de features: `{args.conjunto_features}`.\n")
    L.append("## 1. Estratégia\n"
             "- **Modelos**: gradient boosting regularizado (HistGB, LightGBM, XGBoost, CatBoost), ExtraTrees, "
             "Balanced Random Forest e EasyEnsemble (subamostragem por árvore/ensemble, sem dados sintéticos) e um "
             "ensemble por média de probabilidades calibradas. Baselines (regressão logística e RF) rodam no *mesmo* "
             "protocolo para comparação justa.\n"
             "- **Desbalanceamento**: pesos de classe / `scale_pos_weight` / subamostragem por ensemble. Nenhum "
             "oversampling sintético (SMOTE etc.), evitando exemplos temporalmente incoerentes.\n"
             "- **Atributos**: apenas passado do próprio cliente (deltas contra o snapshot anterior, desvio contra a "
             "média histórica, razões por ponto, participação de SLA/escalonamento/atraso) e ranks dentro da mesma "
             "data. Nenhum atributo usa o alvo ou o futuro.\n"
             "- **Hiperparâmetros**: busca aleatória com AP fora-da-amostra *somente* nos dados de treino (CV agrupada "
             "interna no protocolo A; janela expansiva com purga no B).\n"
             "- **Calibração**: Platt ajustada em previsões fora-da-amostra do treino; isotônica reportada como "
             "diagnóstico. **Limiares**: escolhidos por F-beta nas previsões fora-da-amostra do treino (taxas de alerta "
             "candidatas) e por taxa fixa de 2%.\n")
    L.append("## 2. Protocolos\n"
             f"- **Agrupado**: {args.outer_splits} dobras externas estratificadas por cliente; asserção explícita de "
             "que nenhum cliente aparece em treino e teste.\n"
             f"- **Temporal**: {info['temporal']}\n"
             f"- Prevalência da base: {info['prevalencia']:.4%} ({info['positivos']} positivos em {info['linhas']} linhas). "
             "**AP de um classificador aleatório ≈ prevalência.**\n")
    L.append("## 3. Resultados — protocolo agrupado (previsões das dobras externas empilhadas)\n")
    L.append(md_tabela(tabela_principal(res_g)))
    L.append("\nAP e AUC por dobra (média ± dp):\n")
    L.append(md_tabela(res_g[["modelo", "ap_media_dobras", "ap_dp_dobras", "auc_media_dobras", "auc_dp_dobras"]]
                       .sort_values("ap_media_dobras", ascending=False)))
    L.append("\n## 4. Resultados — protocolo temporal (teste nas datas mais recentes)\n")
    L.append(md_tabela(tabela_principal(res_t)))
    L.append("\nIC95% de AP por bootstrap em blocos de cliente. Com poucos positivos os intervalos são largos: "
             "diferenças pequenas entre modelos **não** são evidência de superioridade.\n")
    L.append("\n## 5. Comparação com os modelos anteriores (valores do enunciado)\n")
    L.append(md_tabela(BASELINES_ANTERIORES, 5))
    L.append("\n> Os números anteriores vêm de outros particionamentos; a comparação rigorosa é com as linhas "
             "`base_logreg` e `base_rf` acima, treinadas nos mesmos splits.\n")
    L.append("## 6. Calibração (Brier/ECE; menor é melhor)\n\n### Agrupado\n")
    L.append(md_tabela(comp_g.drop(columns=["protocolo"])))
    L.append("\n### Temporal\n")
    L.append(md_tabela(comp_t.drop(columns=["protocolo"])))
    L.append("\nScores brutos de modelos com pesos de classe/subamostragem **não** são probabilidades; use a coluna "
             "Platt. Com ~100 positivos a isotônica tende a sobreajustar.\n")
    L.append("## 7. Análise de limiares (taxa de alerta → precisão/recall)\n\n### Temporal — melhor modelo por AP\n")
    if tx_t is not None:
        L.append(md_tabela(tx_t))
    L.append("\nTabelas completas por modelo em `analise_limiares_*.csv`.\n")
    L.append("## 8. Importância das variáveis\n")
    if imp is not None:
        L.append(f"Permutação (queda de AP no teste temporal), modelo `{imp[2]}` — escolhido pelo AP de treino:\n")
        L.append(md_tabela(imp[0].head(15)))
        if imp[1] is not None:
            L.append(f"\nSHAP (|valor| médio), modelo `{imp[1]['modelo'].iloc[0]}`:\n")
            L.append(md_tabela(imp[1].head(15)))
    L.append("\n## 9. Melhores hiperparâmetros (protocolo temporal)\n")
    L.append(md_tabela(melhor_busca, 4))
    L.append("\n## 10. Limitações\n"
             "- Poucos positivos: métricas ruidosas; considere repetir com outras sementes (`--seed`).\n"
             "- Snapshots do mesmo cliente são dependentes; por isso bootstrap por cliente e CV agrupada.\n"
             "- Uma janela de 90 dias repetida a cada 30 dias gera sobreposição entre snapshots consecutivos.\n"
             "- Atributos cadastrais *atuais* podem conter informação posterior (use `--conjunto-features "
             "conservador`, o padrão, para evitar; `completo` serve de ablação).\n"
             "- Importância ≠ causalidade; recomendações de retenção exigem validação própria.\n")
    L.append("## 11. Reprodutibilidade\n"
             f"Python {platform.python_version()}, scikit-learn {sklearn.__version__}, pandas {pd.__version__}, "
             f"numpy {np.__version__}. Parâmetros em `config_execucao.json`.\n")
    (pasta / "REPORT.md").write_text("\n".join(L), encoding="utf-8")


# ----------------------------------------------------------------------------
# 9. ORQUESTRAÇÃO
# ----------------------------------------------------------------------------
def _json_default(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return None if np.isnan(o) else float(o)
    if isinstance(o, (np.ndarray,)):
        return o.tolist()
    if isinstance(o, (pd.Timestamp,)):
        return str(o)
    return str(o)


def parse_args():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    raiz = Path(__file__).resolve().parents[3]
    ap.add_argument("--base", type=Path, default=raiz / "dados" / "processados" / "snapshots_clientes.csv")
    ap.add_argument("--saida", type=Path, default=raiz / "saidas" / "treino_v2")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--n-iter", type=int, default=12, help="configurações aleatórias por modelo")
    ap.add_argument("--outer-splits", type=int, default=5)
    ap.add_argument("--inner-splits", type=int, default=3)
    ap.add_argument("--temporal-test-dates", type=int, default=5, help="nº de últimas datas no teste temporal")
    ap.add_argument("--temporal-inner-splits", type=int, default=3)
    ap.add_argument("--horizonte-dias", type=int, default=30)
    ap.add_argument("--cadencia-dias", type=int, default=30)
    ap.add_argument("--conjunto-features", choices=["conservador", "completo"], default="conservador")
    ap.add_argument("--modelos", default="todos", help="lista separada por vírgulas ou 'todos'")
    ap.add_argument("--sem-baselines", dest="baselines", action="store_false")
    ap.add_argument("--fbeta", type=float, default=1.0, help="beta do F usado para escolher o limiar")
    ap.add_argument("--n-jobs", type=int, default=-1)
    ap.add_argument("--bootstrap", type=int, default=300)
    ap.add_argument("--perm-repeats", type=int, default=10)
    ap.add_argument("--sem-shap", dest="shap", action="store_false")
    ap.add_argument("--rapido", action="store_true", help="teste de fumaça: poucas buscas")
    args = ap.parse_args()
    if args.rapido:
        args.n_iter, args.outer_splits, args.bootstrap, args.perm_repeats = 2, 3, 50, 3
    return args


def main():
    args = parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", datefmt="%H:%M:%S")
    np.random.seed(args.seed)
    args.saida.mkdir(parents=True, exist_ok=True)

    df_orig, alvo = carregar_base(args.base)                       # base original nunca é gravada
    df, novos = engenharia_atributos(df_orig, args.cadencia_dias)
    num, cat = selecionar_features(df, alvo, args.conjunto_features)
    log.info("Features: %d numéricas (%d derivadas) + %d categóricas", len(num), len(novos), len(cat))
    specs = criar_specs(args)
    log_busca: list = []

    linhas_g, pool = executar_agrupado(df, alvo, num, cat, specs, args, log_busca)
    res_g, pool_cal = resumo_agrupado(linhas_g, pool, args)
    res_t, saidas_t, dev_t, teste_t, yt, yd = executar_temporal(df, alvo, num, cat, specs, args, log_busca)

    # calibração e limiares
    cg, fg = [], []
    for n, p in pool_cal.items():
        c, f = tabelas_calibracao("agrupado", p["y"], {n: p})
        cg.append(c); fg.append(f)
    comp_g, conf_g = pd.concat(cg, ignore_index=True), pd.concat(fg, ignore_index=True)
    comp_t, conf_t = tabelas_calibracao("temporal", yt, {n: {"prob": r["test_prob"], "raw": r["test_raw"],
                                                           "iso": r["test_iso"]} for n, r in saidas_t.items()})
    tx = []
    for n, p in pool_cal.items():
        t = tabela_taxas(p["y"], p["prob"]); t.insert(0, "modelo", n); t.insert(0, "protocolo", "agrupado"); tx.append(t)
    for n, r in saidas_t.items():
        t = tabela_taxas(yt, r["test_prob"]); t.insert(0, "modelo", n); t.insert(0, "protocolo", "temporal"); tx.append(t)
    tx = pd.concat(tx, ignore_index=True)
    melhor_t = res_t.sort_values("ap", ascending=False)["modelo"].iloc[0]

    imp = importancia_variaveis(saidas_t, teste_t, yt, num, cat, args, args.saida)
    exportar_modelos(saidas_t, num, cat, args.saida, args)

    # exportação
    s = args.saida
    linhas_g.to_csv(s / "resultados_agrupado_por_dobra.csv", index=False)
    res_g.to_csv(s / "resultados_agrupado.csv", index=False)
    res_t.to_csv(s / "resultados_temporal.csv", index=False)
    pd.concat([res_g, res_t], ignore_index=True).to_csv(s / "resultados_comparacao.csv", index=False)
    pd.concat([comp_g, comp_t]).to_csv(s / "calibracao_comparacao.csv", index=False)
    pd.concat([conf_g, conf_t]).to_csv(s / "calibracao_confiabilidade.csv", index=False)
    tx[tx["protocolo"] == "agrupado"].to_csv(s / "analise_limiares_agrupado.csv", index=False)
    tx[tx["protocolo"] == "temporal"].to_csv(s / "analise_limiares_temporal.csv", index=False)
    pd.DataFrame(log_busca).to_csv(s / "busca_hiperparametros.csv", index=False)
    info = {"temporal": (f"treino de {dev_t[DATE_COL].min().date()} a {dev_t[DATE_COL].max().date()} "
                         f"({int(dev_t[alvo].sum())} positivos); teste de {teste_t[DATE_COL].min().date()} a "
                         f"{teste_t[DATE_COL].max().date()} ({int(yt.sum())} positivos); purga de {args.horizonte_dias} dias."),
            "prevalencia": float(df[alvo].mean()), "positivos": int(df[alvo].sum()), "linhas": len(df)}
    config = {**{k: str(v) for k, v in vars(args).items()}, "features_numericas": num, "features_categoricas": cat,
              "features_derivadas": novos, "versoes": {"python": platform.python_version(),
                                                       "sklearn": sklearn.__version__, "pandas": pd.__version__}}
    (s / "config_execucao.json").write_text(json.dumps(config, indent=2, default=_json_default), encoding="utf-8")
    (s / "resultados.json").write_text(json.dumps({
        "info": info, "agrupado": res_g.to_dict("records"), "temporal": res_t.to_dict("records"),
        "baselines_anteriores_enunciado": BASELINES_ANTERIORES.to_dict("records")}, indent=2,
        default=_json_default), encoding="utf-8")

    busca_t = pd.DataFrame(log_busca)
    busca_t = busca_t[busca_t["contexto"] == "temporal"].sort_values("ap_oof_treino", ascending=False) \
        .groupby("modelo").head(1)[["modelo", "ap_oof_treino", "params"]]
    gerar_relatorio(s, args, info, res_g, res_t, linhas_g, comp_g, comp_t, None,
                    tx[(tx["protocolo"] == "temporal") & (tx["modelo"] == melhor_t)].drop(columns=["protocolo", "modelo"]),
                    imp, busca_t)

    log.info("\nResumo (AP | AUC):\n%s", pd.concat([
        res_g[["protocolo", "modelo", "ap", "auc"]], res_t[["protocolo", "modelo", "ap", "auc"]]]).round(4).to_string(index=False))
    log.info("Concluído. Saídas em: %s (REPORT.md, CSV, JSON, modelos/)", s.resolve())


if __name__ == "__main__":
    main()
