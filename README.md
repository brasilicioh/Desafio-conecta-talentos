# Desafio Conecta Talentos

## Estrutura

- `app/`: dashboard web e servidor Flask.
- `dados/brutos/`: planilhas Excel originais e metadados do pacote.
- `dados/processados/`: bases, snapshots e previsões CSV geradas.
- `scripts/preparacao/`: montagem da base e dos snapshots.
- `scripts/treinamento/`: experimentos e modelos adicionais.
- `scripts/treinar_e_gerar_previsoes.py`: treino principal atual e geração de previsões.
- `scripts/treinar_risco_cancelamento.py`: modelo alternativo de risco.
- `modelos/pytorch/`: artefatos do modelo PyTorch.
- `saidas/`: métricas, validações, relatórios e modelos treinados.

## Executar

Dashboard:

```powershell
python app/servidor.py
```

Gerar as bases processadas:

```powershell
python scripts/preparacao/preparar_dados.py
python scripts/preparacao/preparar_snapshots.py
```

Treinar o modelo principal e gerar previsões:

```powershell
python scripts/treinar_e_gerar_previsoes.py
python scripts/treinar_e_gerar_previsoes.py --so-prever
```