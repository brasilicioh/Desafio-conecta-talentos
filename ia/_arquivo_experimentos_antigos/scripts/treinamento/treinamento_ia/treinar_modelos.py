from pathlib import Path
import json
import joblib
import pandas as pd

from sklearn.model_selection import train_test_split
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    average_precision_score, roc_auc_score, precision_score,
    recall_score, f1_score, confusion_matrix
)
from sklearn.base import clone

RAIZ = Path(__file__).resolve().parents[3]
PASTA = RAIZ / "dados" / "processados"
SAIDA = RAIZ / "saidas" / "treino_modelos"
ARQUIVO_ENTRADA = PASTA / "snapshots_clientes.csv"
ALVO = "cancelou_30d"
COLUNAS_EXCLUIDAS = [
    "cliente_id", "data_referencia", "fim_janela_previsao", ALVO
]


def carregar_dados():
    df = pd.read_csv(ARQUIVO_ENTRADA)
    obrigatorias = set(COLUNAS_EXCLUIDAS)
    faltantes = obrigatorias - set(df.columns)
    if faltantes:
        raise ValueError(f"Colunas obrigatórias ausentes: {sorted(faltantes)}")
    if df[ALVO].nunique() != 2:
        raise ValueError("O alvo precisa conter as classes 0 e 1.")
    return df


def dividir_por_cliente(df):
    # Estratifica clientes pelo fato de terem ou não algum positivo,
    # mantendo todas as linhas de cada cliente em apenas um conjunto.
    alvo_cliente = df.groupby("cliente_id")[ALVO].max()
    clientes_treino, clientes_teste = train_test_split(
        alvo_cliente.index,
        test_size=0.20,
        random_state=42,
        stratify=alvo_cliente.values
    )

    treino = df[df["cliente_id"].isin(clientes_treino)].copy()
    teste = df[df["cliente_id"].isin(clientes_teste)].copy()

    if set(treino["cliente_id"]) & set(teste["cliente_id"]):
        raise RuntimeError("Vazamento: há clientes nos dois conjuntos.")

    return treino, teste, clientes_treino, clientes_teste


def criar_modelos(X):
    categoricas = X.select_dtypes(include=["object"]).columns.tolist()
    numericas = [c for c in X.columns if c not in categoricas]

    prep_logistica = ColumnTransformer([
        ("numericas", Pipeline([
            ("imputar", SimpleImputer(strategy="median")),
            ("escalar", StandardScaler())
        ]), numericas),
        ("categoricas", Pipeline([
            ("imputar", SimpleImputer(strategy="most_frequent")),
            ("onehot", OneHotEncoder(handle_unknown="ignore"))
        ]), categoricas)
    ])

    prep_floresta = ColumnTransformer([
        ("numericas", SimpleImputer(strategy="median"), numericas),
        ("categoricas", Pipeline([
            ("imputar", SimpleImputer(strategy="most_frequent")),
            ("onehot", OneHotEncoder(handle_unknown="ignore"))
        ]), categoricas)
    ])

    return {
        "regressao_logistica": Pipeline([
            ("preprocessamento", prep_logistica),
            ("modelo", LogisticRegression(
                max_iter=2000, class_weight="balanced",
                C=0.5, random_state=42
            ))
        ]),
        "random_forest": Pipeline([
            ("preprocessamento", prep_floresta),
            ("modelo", RandomForestClassifier(
                n_estimators=300, min_samples_leaf=3,
                class_weight="balanced_subsample",
                random_state=42, n_jobs=-1
            ))
        ])
    }


def avaliar_modelo(modelo, X_teste, y_teste):
    probabilidades = modelo.predict_proba(X_teste)[:, 1]
    predicoes = (probabilidades >= 0.5).astype(int)
    return {
        "average_precision": float(average_precision_score(y_teste, probabilidades)),
        "roc_auc": float(roc_auc_score(y_teste, probabilidades)),
        "precision_threshold_0_5": float(
            precision_score(y_teste, predicoes, zero_division=0)
        ),
        "recall_threshold_0_5": float(
            recall_score(y_teste, predicoes, zero_division=0)
        ),
        "f1_threshold_0_5": float(f1_score(y_teste, predicoes, zero_division=0)),
        "matriz_confusao": confusion_matrix(
            y_teste, predicoes, labels=[0, 1]
        ).tolist(),
        "predicoes_positivas_threshold_0_5": int(predicoes.sum())
    }, probabilidades


def treinar():
    df = carregar_dados()
    treino, teste, clientes_treino, clientes_teste = dividir_por_cliente(df)

    X_treino = treino.drop(columns=COLUNAS_EXCLUIDAS)
    y_treino = treino[ALVO].astype(int)
    X_teste = teste.drop(columns=COLUNAS_EXCLUIDAS)
    y_teste = teste[ALVO].astype(int)
    X_completo = df.drop(columns=COLUNAS_EXCLUIDAS)
    y_completo = df[ALVO].astype(int)

    modelos = criar_modelos(X_treino)
    resultado = {
        "amostras_total": int(len(df)),
        "clientes_total": int(df["cliente_id"].nunique()),
        "positivos_total": int(y_completo.sum()),
        "taxa_positiva": float(y_completo.mean()),
        "clientes_treino": int(len(clientes_treino)),
        "clientes_teste": int(len(clientes_teste)),
        "amostras_treino": int(len(treino)),
        "amostras_teste": int(len(teste)),
        "positivos_treino": int(y_treino.sum()),
        "positivos_teste": int(y_teste.sum()),
        "sobreposicao_clientes": 0,
        "modelos": {}
    }

    SAIDA.mkdir(parents=True, exist_ok=True)
    previsoes = teste[["cliente_id", "data_referencia", ALVO]].rename(
        columns={ALVO: "cancelou_real"}
    ).copy()

    for nome, pipeline in modelos.items():
        pipeline.fit(X_treino, y_treino)
        metricas, probabilidades = avaliar_modelo(
            pipeline, X_teste, y_teste
        )
        resultado["modelos"][nome] = metricas
        previsoes[f"probabilidade_{nome}"] = probabilidades

        # Salva também uma versão ajustada com todos os snapshots.
        modelo_completo = clone(pipeline)
        modelo_completo.fit(X_completo, y_completo)
        joblib.dump(modelo_completo, SAIDA / f"modelo_{nome}.joblib")

    previsoes.to_csv(
        SAIDA / "previsoes_teste.csv",
        index=False, encoding="utf-8-sig"
    )
    with open(SAIDA / "avaliacao_modelos.json", "w", encoding="utf-8") as arquivo:
        json.dump(resultado, arquivo, ensure_ascii=False, indent=2)

    print("\\n========== AVALIAÇÃO DOS MODELOS ==========")
    print(f"Amostras: {len(df):,}")
    print(f"Clientes: {df['cliente_id'].nunique():,}")
    print(f"Positivos: {int(y_completo.sum()):,} ({y_completo.mean():.2%})")
    print(f"Treino: {len(treino):,} amostras / {int(y_treino.sum())} positivos")
    print(f"Teste: {len(teste):,} amostras / {int(y_teste.sum())} positivos")
    print("\\nMétricas:")
    for nome, metricas in resultado["modelos"].items():
        print(f"\\n{nome}")
        for chave, valor in metricas.items():
            print(f"  {chave}: {valor}")

    print("\\nArquivos gerados:")
    print("- avaliacao_modelos.json")
    print("- previsoes_teste.csv")
    print("- modelo_regressao_logistica.joblib")
    print("- modelo_random_forest.joblib")


if __name__ == "__main__":
    treinar()
