# IA: preparação, treino e previsões

Tudo que é ciência de dados fica aqui. **Comece por [`MODELO.md`](MODELO.md)**: lá estão o que o modelo faz, as
decisões e seus motivos, os resultados (v4 × v5) e os próximos passos.

Rode os comandos **a partir da raiz do repositório**:

```bash
pip install -r ia/requirements.txt
python ia/scripts/preparacao/preparar_snapshots.py   # base de treino (snapshots por cliente e data)
python ia/scripts/treinar_e_gerar_previsoes.py       # treina e gera ia/dados/processados/previsoes_atuais.csv
python ia/scripts/avaliar_backtest.py                # opcional: teste no passado, v4 x v5 (~3 min)
```

- **Saída para os outros projetos:** `dados/processados/previsoes_atuais.csv` (colunas em `MODELO.md`, seção 2).
  O backend importa esse arquivo por conta própria (`backend/scripts/importar_dados.py`); a IA não escreve em
  outras pastas.
- `scripts/explicacoes.py`: regras de negócio (famílias de sinal, textos, ações, times). Para mudar só isso:
  `python ia/scripts/treinar_e_gerar_previsoes.py --so-prever`.
- `dados/brutos/`: planilhas originais (Bitrix24, Omie, Zabbix) e dicionário de dados.
- `dados/processados/`: base de treino e previsões geradas.
- `saidas/treino_v5/`: métricas, importâncias, backtest e o modelo atual.
- `_arquivo_v4/`: modelo anterior, arquivado só para comparação (**pode ser apagado**, ver o LEIA-ME de lá).
- `scripts/treinamento/`, `saidas/treino_v2/`, `saidas/risco/`, `modelos/pytorch/`, `scripts/treinar_risco_cancelamento.py`,
  `dados/processados/previsoes_pytorch.csv`: experimentos antigos, fora do pipeline.
- `app_flask_legado/`: primeiro dashboard em Flask (substituído por `backend/` + `frontend/`).
