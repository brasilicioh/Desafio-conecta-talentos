# IA: preparação, treino e previsões

Tudo que é ciência de dados fica aqui. **Comece por [`MODELO.md`](MODELO.md)**: lá estão o que o modelo faz, as
decisões e seus motivos, os resultados (v4 × v5 × v6), a bancada de experimentos e os próximos passos.

**Modelo atual: v6**, um ensemble por média de rankings de Random Forest + Extra Trees + regressão logística.
No teste no passado, ele captura 62% dos pedidos de cancelamento no top 10% da lista (v5: 49%).

Rode os comandos **a partir da raiz do repositório**:

```bash
pip install -r ia/requirements.txt
python ia/scripts/preparacao/preparar_snapshots.py   # base de treino (snapshots por cliente e data), ~40 s
python ia/scripts/treinar_e_gerar_previsoes.py       # treina e gera ia/dados/processados/previsoes_atuais.csv, ~1–2 min
python ia/scripts/avaliar_backtest.py                # opcional: teste no passado v4 × v5 × v6, ~10 min
python ia/scripts/rodar_experimentos.py A B C C2 D   # opcional: refaz a bancada de experimentos, ~1 h
```

- **Versões:** os números documentados (e o `modelos.joblib` commitado) foram gerados com Python 3.13,
  scikit-learn 1.9.1, pandas 3.0 e LightGBM 4.7. Com versões mais antigas o treino funciona, mas as árvores saem
  um pouco diferentes (testado com Python 3.10, scikit-learn 1.7.2 e pandas 2.3: mesmos 92 clientes em alto/crítico,
  mesmos motivos e clientes da demonstração, AUC interna igual; só 22 clientes trocam entre baixo e médio).
  O `--so-prever` precisa das **mesmas versões do treino**: se der erro ao abrir o `modelos.joblib`, rode o
  treino completo, que o regrava.
- **Saída para os outros projetos:** `dados/processados/previsoes_atuais.csv` (colunas em `MODELO.md`, seção 4).
  O backend importa esse arquivo por conta própria (`backend/scripts/importar_dados.py`); a IA não escreve em
  outras pastas. Para levar previsões novas ao site, ver "Atualizar os dados" em `../DEPLOY.md`.
- `scripts/modelo_v6.py`: o modelo (membros, variáveis, hiperparâmetros). Usado pelo treino e pelo backtest.
- `scripts/explicacoes.py`: regras de negócio (famílias de sinal, textos, ações, times). Para mudar só isso:
  `python ia/scripts/treinar_e_gerar_previsoes.py --so-prever`.
- `scripts/experimentos.py`, `modelos_candidatos.py`, `rodar_experimentos.py`: bancada de experimentos.
- `dados/brutos/`: planilhas originais (Bitrix24, Omie, Zabbix) e dicionário de dados.
- `dados/processados/`: base de treino e previsões geradas.
- `saidas/treino_v6/`: métricas, importâncias, backtest e o modelo atual. `saidas/treino_v5/metricas.json`: só a
  lista de variáveis do v5, que o backtest e a bancada usam para comparar.
- `saidas/experimentos/`: resultados da bancada (`resultados.csv`, `comparacoes.csv`).
- Versões e tentativas antigas (v1–v4, PyTorch, primeiro painel em Flask) foram removidas na organização final;
  estão no histórico do git (commit `2436ea0` e anteriores). Os números delas seguem em `saidas/treino_v6/backtest_*.csv`.
