# Experimentos antigos (arquivados)

Primeiras tentativas do time, anteriores ao pipeline atual (v5/v6). **Nada do pipeline depende desta pasta.**
Foram guardadas para consulta e para a narrativa do processo criativo (`APRESENTACAO.md`, seção 17).

| Conteúdo | O que era |
|---|---|
| `scripts/treinamento/treinamento_ia/` | bateria v2/v3: CatBoost, LightGBM, XGBoost, ExtraTrees, Balanced RF, EasyEnsemble, logística, ensembles |
| `scripts/treinar_risco_cancelamento.py`, `saidas/risco/` | modelo alternativo de risco |
| `modelos/pytorch/`, `dados/processados/previsoes_pytorch.csv` | rede neural em PyTorch |
| `scripts/preparacao/preparar_dados.py`, `dados/processados/base_clientes.csv`, `historico_treinamento.csv` | primeira base consolidada por cliente (sem fotografias mensais) |
| `saidas/treino_v2/` | relatório e modelos da bateria v2 |

Os scripts calculam caminhos a partir da própria pasta, então **não rodam daqui sem ajustes**. Pode ser apagada
quando o time não precisar mais consultá-la.
