"""Algoritmos candidatos para a bancada (experimentos.py).

Todos têm a mesma assinatura:  modelo(Xtr, ytr, Xte, cats, pesos) -> notas de risco (maior = mais risco)
  Xtr/Xte: DataFrames com as variáveis da configuração; cats: colunas categóricas; pesos: peso por linha ou None.

A escolha dos candidatos segue o mapa "Choosing the right estimator" do scikit-learn para classificação com
dados rotulados e < 100 mil amostras: LinearSVC -> (não deu certo) KNeighbors -> SVC / Ensemble Classifiers.
Acrescentamos regressão logística (o modelo linear probabilístico de referência), Naive Bayes, rede neural (MLP)
e os gradient boostings (HistGradientBoosting, LightGBM, XGBoost, CatBoost).
"""
import numpy as np
import pandas as pd
from sklearn.ensemble import ExtraTreesClassifier, HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.svm import SVC, LinearSVC

try:
    import lightgbm as lgb
except ImportError:
    lgb = None
try:
    import xgboost as xgb
except ImportError:
    xgb = None
try:
    import catboost as cb
except ImportError:
    cb = None

SEMENTE = 42


# ----------------------------------------------------------------------------- PREPARAÇÃO
def _peso_classe(y, modo="raiz"):
    neg, pos = (y == 0).sum(), max((y == 1).sum(), 1)
    fator = {"raiz": np.sqrt(neg / pos), "balanceado": neg / pos, "nenhum": 1.0}[modo]
    return np.where(y == 1, fator, 1.0)


def _pesos(y, pesos, modo="raiz"):
    w = _peso_classe(y, modo)
    return w if pesos is None else w * pesos


def codificar_arvore(Xtr, Xte, cats):
    """Categóricas viram códigos inteiros (mesmo mapa em treino e teste); infinito vira ausente."""
    Xtr, Xte = Xtr.copy(), Xte.copy()
    for c in cats:
        cat = sorted(set(Xtr[c].astype(str)) | set(Xte[c].astype(str)))
        Xtr[c] = pd.Categorical(Xtr[c].astype(str), categories=cat).codes
        Xte[c] = pd.Categorical(Xte[c].astype(str), categories=cat).codes
    f = lambda X: X.astype("float64").replace([np.inf, -np.inf], np.nan)
    return f(Xtr), f(Xte)


def preparar_linear(Xtr, Xte, cats):
    """Para modelos lineares, kNN, SVM e MLP: log com sinal (contagens e valores são muito assimétricos),
    mediana nos ausentes, padronização, corte em ±5 desvios e one-hot nas categóricas."""
    num = [c for c in Xtr.columns if c not in cats]

    def tf(X):
        Z = X[num].astype("float64").replace([np.inf, -np.inf], np.nan)
        return np.sign(Z) * np.log1p(np.abs(Z))

    Ztr, Zte = tf(Xtr), tf(Xte)
    med = Ztr.median()
    Ztr, Zte = Ztr.fillna(med), Zte.fillna(med)
    mu, dp = Ztr.mean(), Ztr.std().replace(0, 1).fillna(1)
    Ztr, Zte = ((Ztr - mu) / dp).clip(-5, 5), ((Zte - mu) / dp).clip(-5, 5)
    if cats:
        dum = pd.get_dummies(pd.concat([Xtr[cats], Xte[cats]]).astype(str), dtype=float)
        Ztr = pd.concat([Ztr.reset_index(drop=True), dum.iloc[:len(Xtr)].reset_index(drop=True)], axis=1)
        Zte = pd.concat([Zte.reset_index(drop=True), dum.iloc[len(Xtr):].reset_index(drop=True)], axis=1)
    return Ztr.fillna(0).to_numpy(), Zte.fillna(0).to_numpy()


# ----------------------------------------------------------------------------- GRADIENT BOOSTING (v5)
PARAM_V5 = {
    "hist_gb": dict(max_iter=300, learning_rate=0.04, max_leaf_nodes=15, min_samples_leaf=40, l2_regularization=5.0),
    "lightgbm": dict(n_estimators=400, learning_rate=0.03, num_leaves=15, min_child_samples=40, subsample=0.8,
                     subsample_freq=1, colsample_bytree=0.7, reg_lambda=5.0),
    "xgboost": dict(n_estimators=400, learning_rate=0.03, max_depth=4, subsample=0.8, colsample_bytree=0.7,
                    min_child_weight=3, reg_lambda=5.0),
}


def ajustar_hgb(Xtr, ytr, Xte, cats, pesos, peso_classe="raiz", **kw):
    a, b = codificar_arvore(Xtr, Xte, cats)
    p = {**PARAM_V5["hist_gb"], **kw}
    m = HistGradientBoostingClassifier(categorical_features=[c in cats for c in Xtr.columns], random_state=SEMENTE, **p)
    m.fit(a, ytr, sample_weight=_pesos(ytr, pesos, peso_classe))
    return m.predict_proba(b)[:, 1]


def ajustar_lgbm(Xtr, ytr, Xte, cats, pesos, peso_classe="raiz", **kw):
    a, b = codificar_arvore(Xtr, Xte, cats)
    p = {**PARAM_V5["lightgbm"], **kw}
    m = lgb.LGBMClassifier(random_state=SEMENTE, verbose=-1, n_jobs=2, **p)
    m.fit(a, ytr, sample_weight=_pesos(ytr, pesos, peso_classe), categorical_feature=[c for c in cats] or "auto")
    return m.predict_proba(b)[:, 1]


def ajustar_xgb(Xtr, ytr, Xte, cats, pesos, peso_classe="raiz", **kw):
    a, b = codificar_arvore(Xtr, Xte, cats)
    p = {**PARAM_V5["xgboost"], **kw}
    m = xgb.XGBClassifier(tree_method="hist", random_state=SEMENTE, n_jobs=2, **p)
    m.fit(a, ytr, sample_weight=_pesos(ytr, pesos, peso_classe))
    return m.predict_proba(b)[:, 1]


def gbm_v5(Xtr, ytr, Xte, cats, pesos):
    """Exatamente o ensemble do v5 (sem a calibração, que não muda a ordem de cada modelo)."""
    return np.mean([f(Xtr, ytr, Xte, cats, pesos) for f in (ajustar_hgb, ajustar_lgbm, ajustar_xgb)], axis=0)


def catboost(Xtr, ytr, Xte, cats, pesos, **kw):
    a, b = codificar_arvore(Xtr, Xte, cats)
    p = dict(iterations=600, learning_rate=0.03, depth=4, l2_leaf_reg=5, verbose=False, random_seed=SEMENTE, thread_count=2)
    p.update(kw)
    for c in cats:  # CatBoost exige categorias inteiras ou texto
        a[c], b[c] = a[c].astype(int), b[c].astype(int)
    m = cb.CatBoostClassifier(**p)
    m.fit(a, ytr, sample_weight=_pesos(ytr, pesos), cat_features=[i for i, c in enumerate(Xtr.columns) if c in cats])
    return m.predict_proba(b)[:, 1]


# ----------------------------------------------------------------------------- OUTROS ENSEMBLES DE ÁRVORES
def floresta(Xtr, ytr, Xte, cats, pesos, n=500, folha=20, max_features="sqrt"):
    a, b = codificar_arvore(Xtr, Xte, cats)
    a, b = a.fillna(-1), b.fillna(-1)
    m = RandomForestClassifier(n_estimators=n, min_samples_leaf=folha, max_features=max_features,
                               class_weight="balanced_subsample", n_jobs=2, random_state=SEMENTE)
    m.fit(a, ytr, sample_weight=pesos)
    return m.predict_proba(b)[:, 1]


def extra_trees(Xtr, ytr, Xte, cats, pesos, n=500, folha=20, max_features="sqrt"):
    a, b = codificar_arvore(Xtr, Xte, cats)
    a, b = a.fillna(-1), b.fillna(-1)
    m = ExtraTreesClassifier(n_estimators=n, min_samples_leaf=folha, max_features=max_features,
                             class_weight="balanced_subsample", n_jobs=2, random_state=SEMENTE)
    m.fit(a, ytr, sample_weight=pesos)
    return m.predict_proba(b)[:, 1]


# ----------------------------------------------------------------------------- MODELOS DO MAPA DO SCIKIT-LEARN
def logistica(Xtr, ytr, Xte, cats, pesos, C=0.1, penalidade="l2", l1_ratio=None):
    a, b = preparar_linear(Xtr, Xte, cats)
    kw = dict(C=C, class_weight="balanced", max_iter=3000)
    if penalidade == "l1":
        kw.update(solver="liblinear", l1_ratio=1)
    elif penalidade == "elasticnet":
        kw.update(solver="saga", l1_ratio=l1_ratio)
    m = LogisticRegression(**kw).fit(a, ytr, sample_weight=pesos)
    return m.predict_proba(b)[:, 1]


def svm_linear(Xtr, ytr, Xte, cats, pesos, C=0.01):
    a, b = preparar_linear(Xtr, Xte, cats)
    m = LinearSVC(C=C, class_weight="balanced", max_iter=20000).fit(a, ytr, sample_weight=pesos)
    return m.decision_function(b)


def svm_rbf(Xtr, ytr, Xte, cats, pesos, C=0.3, gamma="scale"):
    a, b = preparar_linear(Xtr, Xte, cats)
    m = SVC(C=C, gamma=gamma, kernel="rbf", class_weight="balanced", cache_size=1000).fit(a, ytr, sample_weight=pesos)
    return m.decision_function(b)


def knn(Xtr, ytr, Xte, cats, pesos, k=100):
    a, b = preparar_linear(Xtr, Xte, cats)
    m = KNeighborsClassifier(n_neighbors=k, weights="distance", n_jobs=2).fit(a, ytr)
    return m.predict_proba(b)[:, 1]


def naive_bayes(Xtr, ytr, Xte, cats, pesos):
    a, b = preparar_linear(Xtr, Xte, cats)
    m = GaussianNB().fit(a, ytr, sample_weight=_pesos(ytr, pesos, "balanceado"))
    return m.predict_proba(b)[:, 1]


def mlp(Xtr, ytr, Xte, cats, pesos, camadas=(32,), alpha=1e-2):
    a, b = preparar_linear(Xtr, Xte, cats)
    # MLPClassifier não aceita peso por amostra em todas as versões: reamostra os positivos para equilibrar.
    rng = np.random.default_rng(SEMENTE)
    pos = np.where(ytr == 1)[0]
    extra = rng.choice(pos, size=int(len(pos) * (np.sqrt((ytr == 0).sum() / len(pos)) - 1)), replace=True)
    idx = np.concatenate([np.arange(len(ytr)), extra])
    notas = []
    for s in range(3):  # média de 3 sementes: redes pequenas variam muito
        m = MLPClassifier(hidden_layer_sizes=camadas, alpha=alpha, max_iter=300, early_stopping=True, random_state=s)
        m.fit(a[idx], ytr[idx])
        notas.append(m.predict_proba(b)[:, 1])
    return np.mean(notas, axis=0)


def com(func, **kw):
    """Fixa hiperparâmetros: com(logistica, C=1) devolve um modelo com C=1 (o nome entra na chave do cache)."""
    def f(Xtr, ytr, Xte, cats, pesos):
        return func(Xtr, ytr, Xte, cats, pesos, **kw)
    f.__name__ = func.__name__ + "(" + ",".join(f"{k}={v}" for k, v in sorted(kw.items())) + ")"
    return f
