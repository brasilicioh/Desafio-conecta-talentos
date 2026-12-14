
# ============================================================
# PREVISAO DE CANCELAMENTO DE CLIENTES - PYTORCH
# Grupo Interjato
# ============================================================

# Instalar, caso necessário:
# pip install pandas numpy scikit-learn torch joblib

import pandas as pd
import numpy as np
import torch
import torch.nn as nn

from torch.utils.data import TensorDataset, DataLoader

from sklearn.model_selection import StratifiedGroupKFold
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    average_precision_score
)

import joblib


# ============================================================
# 1. CONFIGURACOES
# ============================================================

torch.manual_seed(42)
np.random.seed(42)

DEVICE = torch.device(
    "cuda" if torch.cuda.is_available() else "cpu"
)

print("Dispositivo:", DEVICE)

from pathlib import Path
RAIZ = Path(__file__).resolve().parents[3]
ARQUIVO = RAIZ / "dados" / "processados" / "snapshots_clientes.csv"

EPOCHS = 1000
LEARNING_RATE = 0.001
BATCH_SIZE = 256
PATIENCE = 80

# ============================================================
# 2. CARREGAMENTO DOS DADOS
# ============================================================

df = pd.read_csv(ARQUIVO)

print("\nDimensoes da base:", df.shape)

TARGET = "cancelou_30d"

# Identificador usado para separar os clientes
GROUP = "cliente_id"

if GROUP not in df.columns:
    raise ValueError(
        f"Coluna de identificação '{GROUP}' não encontrada."
    )

if TARGET not in df.columns:
    raise ValueError(
        f"Coluna alvo '{TARGET}' não encontrada."
    )

# Colunas que não devem entrar no treinamento
COLUNAS_EXCLUIR = [
    TARGET,
    GROUP,
    "data_referencia",
    "data_inicio",
    "data_fim"
]

# Utilizar somente variáveis numéricas
features = [
    col for col in df.select_dtypes(include=np.number).columns
    if col not in COLUNAS_EXCLUIR
]

X = df[features].copy()
y = df[TARGET].astype(int).copy()
groups = df[GROUP].copy()

print("\nQuantidade de features:", len(features))
print("Features:", features)

print("\nDistribuicao do alvo:")
print(y.value_counts())

if y.nunique() != 2:
    raise ValueError("A variável alvo precisa ter duas classes.")


# ============================================================
# 3. SEPARACAO DOS DADOS
# ============================================================

# StratifiedGroupKFold tenta manter a proporção das classes
# sem permitir que um cliente apareça em mais de um conjunto.

splitter = StratifiedGroupKFold(
    n_splits=5,
    shuffle=True,
    random_state=42
)

# Primeira divisão: treino/validação e teste
trainval_idx, test_idx = next(
    splitter.split(X, y, groups)
)

# Segunda divisão: treino e validação
X_trainval = X.iloc[trainval_idx]
y_trainval = y.iloc[trainval_idx]
groups_trainval = groups.iloc[trainval_idx]

splitter_val = StratifiedGroupKFold(
    n_splits=5,
    shuffle=True,
    random_state=123
)

train_idx, val_idx = next(
    splitter_val.split(
        X_trainval,
        y_trainval,
        groups_trainval
    )
)

# Índices locais convertidos para índices originais
train_idx = trainval_idx[train_idx]
val_idx = trainval_idx[val_idx]

X_train = X.iloc[train_idx]
X_val = X.iloc[val_idx]
X_test = X.iloc[test_idx]

y_train = y.iloc[train_idx]
y_val = y.iloc[val_idx]
y_test = y.iloc[test_idx]

groups_train = groups.iloc[train_idx]
groups_val = groups.iloc[val_idx]
groups_test = groups.iloc[test_idx]

print("\nDivisao dos dados:")
print("Treino:", len(X_train))
print("Validacao:", len(X_val))
print("Teste:", len(X_test))

# Verificar se existem clientes repetidos entre conjuntos
assert set(groups_train).isdisjoint(set(groups_val))
assert set(groups_train).isdisjoint(set(groups_test))
assert set(groups_val).isdisjoint(set(groups_test))


# ============================================================
# 4. PRE-PROCESSAMENTO
# ============================================================

# A imputação e normalização são ajustadas somente no treino.
# Assim, informações do teste não influenciam o treinamento.

imputer = SimpleImputer(strategy="median")

X_train = imputer.fit_transform(X_train)
X_val = imputer.transform(X_val)
X_test = imputer.transform(X_test)

scaler = StandardScaler()

X_train = scaler.fit_transform(X_train)
X_val = scaler.transform(X_val)
X_test = scaler.transform(X_test)

# Converter para tensores PyTorch
X_train = torch.tensor(X_train, dtype=torch.float32)
X_val = torch.tensor(X_val, dtype=torch.float32)
X_test = torch.tensor(X_test, dtype=torch.float32)

y_train = torch.tensor(
    y_train.to_numpy(),
    dtype=torch.float32
)

y_val = torch.tensor(
    y_val.to_numpy(),
    dtype=torch.float32
)

y_test = torch.tensor(
    y_test.to_numpy(),
    dtype=torch.float32
)

print("\nFormato de entrada:", X_train.shape)


# ============================================================
# 5. CRIACAO DO MODELO
# ============================================================

class ChurnModel(nn.Module):

    def __init__(self, input_features):
        super().__init__()

        self.layer1 = nn.Linear(input_features, 32)
        self.layer2 = nn.Linear(32, 16)
        self.layer3 = nn.Linear(16, 1)

        self.relu = nn.ReLU()

        self.dropout = nn.Dropout(p=0.2)

    def forward(self, x):

        x = self.relu(self.layer1(x))
        x = self.dropout(x)

        x = self.relu(self.layer2(x))
        x = self.dropout(x)

        return self.layer3(x)


modelo = ChurnModel(
    input_features=X_train.shape[1]
).to(DEVICE)

print("\nModelo:")
print(modelo)


# ============================================================
# 6. FUNCAO DE PERDA E OTIMIZADOR
# ============================================================

positivos = y_train.sum()
negativos = len(y_train) - positivos

if positivos.item() == 0:
    raise ValueError("Não existem exemplos positivos no treino.")

# Compensar o desbalanceamento das classes
pos_weight = negativos / positivos

pos_weight = pos_weight.to(DEVICE)

loss_fn = nn.BCEWithLogitsLoss(
    pos_weight=pos_weight
)

optimizer = torch.optim.Adam(
    params=modelo.parameters(),
    lr=LEARNING_RATE
)

print("\nPeso da classe positiva:", pos_weight.item())


# ============================================================
# 7. DATALOADER
# ============================================================

train_dataset = TensorDataset(
    X_train,
    y_train
)

train_loader = DataLoader(
    train_dataset,
    batch_size=BATCH_SIZE,
    shuffle=True
)


# ============================================================
# 8. FUNCOES AUXILIARES
# ============================================================

def obter_probabilidades(modelo, X):

    modelo.eval()

    with torch.inference_mode():
        logits = modelo(X.to(DEVICE)).squeeze(-1)
        probabilidades = torch.sigmoid(logits)

    return probabilidades.cpu().numpy()


def encontrar_threshold(y_true, probabilities):

    thresholds = np.arange(0.01, 1.00, 0.01)

    melhor_threshold = 0.5
    melhor_f1 = -1

    for threshold in thresholds:

        pred = (probabilities >= threshold).astype(int)

        score = f1_score(
            y_true,
            pred,
            zero_division=0
        )

        if score > melhor_f1:
            melhor_f1 = score
            melhor_threshold = threshold

    return melhor_threshold


# ============================================================
# 9. TREINAMENTO
# ============================================================

melhor_ap = -1
melhor_estado = None
epocas_sem_melhora = 0

historico = []

for epoch in range(EPOCHS):

    modelo.train()

    perdas = []

    for batch_X, batch_y in train_loader:

        batch_X = batch_X.to(DEVICE)
        batch_y = batch_y.to(DEVICE)

        # Forward pass
        logits = modelo(batch_X).squeeze(-1)

        # Calcular perda
        loss = loss_fn(logits, batch_y)

        # Backpropagation
        optimizer.zero_grad()

        loss.backward()

        # Atualizar pesos
        optimizer.step()

        perdas.append(loss.item())

    # Avaliacao na validacao
    val_probs = obter_probabilidades(
        modelo,
        X_val
    )

    val_ap = average_precision_score(
        y_val.numpy(),
        val_probs
    )

    train_loss = np.mean(perdas)

    historico.append({
        "epoch": epoch + 1,
        "train_loss": train_loss,
        "val_average_precision": val_ap
    })

    # Early stopping baseado em Average Precision
    if val_ap > melhor_ap:

        melhor_ap = val_ap

        melhor_estado = {
            k: v.detach().cpu().clone()
            for k, v in modelo.state_dict().items()
        }

        epocas_sem_melhora = 0

    else:

        epocas_sem_melhora += 1

    if epoch % 50 == 0:

        print(
            f"Epoch: {epoch + 1} | "
            f"Loss: {train_loss:.5f} | "
            f"Val AP: {val_ap:.5f}"
        )

    if epocas_sem_melhora >= PATIENCE:

        print("\nEarly stopping ativado.")
        break


# Restaurar os melhores pesos
modelo.load_state_dict(melhor_estado)

print("\nMelhor Average Precision:", melhor_ap)


# ============================================================
# 10. ESCOLHA DO THRESHOLD NA VALIDACAO
# ============================================================

val_probs = obter_probabilidades(
    modelo,
    X_val
)

threshold = encontrar_threshold(
    y_val.numpy(),
    val_probs
)

print("\nThreshold escolhido:", threshold)


# ============================================================
# 11. AVALIACAO FINAL NO TESTE
# ============================================================

test_probs = obter_probabilidades(
    modelo,
    X_test
)

test_preds = (
    test_probs >= threshold
).astype(int)

y_test_np = y_test.numpy().astype(int)

print("\n========== RESULTADOS NO TESTE ==========")

print(
    "Accuracy:",
    accuracy_score(y_test_np, test_preds)
)

print(
    "Precision:",
    precision_score(
        y_test_np,
        test_preds,
        zero_division=0
    )
)

print(
    "Recall:",
    recall_score(
        y_test_np,
        test_preds,
        zero_division=0
    )
)

print(
    "F1:",
    f1_score(
        y_test_np,
        test_preds,
        zero_division=0
    )
)

print(
    "Average Precision:",
    average_precision_score(
        y_test_np,
        test_probs
    )
)

if len(np.unique(y_test_np)) == 2:

    print(
        "ROC-AUC:",
        roc_auc_score(
            y_test_np,
            test_probs
        )
    )


# ============================================================
# 12. SALVAR RESULTADOS
# ============================================================

previsoes = pd.DataFrame({
    "cliente_id": groups_test.to_numpy(),
    "data_referencia": df.iloc[test_idx][
        "data_referencia"
    ].to_numpy(),
    "real": y_test_np,
    "score": test_probs,
    "previsao": test_preds
})

previsoes.to_csv(
    RAIZ / "dados" / "processados" / "previsoes_pytorch.csv",
    index=False
)

pd.DataFrame(historico).to_csv(
    RAIZ / "dados" / "processados" / "historico_treinamento.csv",
    index=False
)

# Salvar modelo e pré-processamento
torch.save(
    modelo.state_dict(),
    RAIZ / "modelos" / "pytorch" / "modelo_pytorch_churn.pth"
)

joblib.dump(
    {
        "imputer": imputer,
        "scaler": scaler,
        "features": features,
        "threshold": threshold
    },
    RAIZ / "modelos" / "pytorch" / "preprocessamento_pytorch.joblib"
)

print("\nArquivos salvos com sucesso!")
