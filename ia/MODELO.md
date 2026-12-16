# Modelo de risco de cancelamento (v6)

> **Em uma frase:** para cada cliente ativo em 31/08/2026, o modelo estima a chance de ele **pedir cancelamento
> (do contrato ou de pontos) nos próximos 90 dias**, ordena os clientes por esse risco, diz **qual família de
> sinal** puxa o risco (rede, atendimento, financeiro ou contrato) e sugere **a ação e o time responsável**.
>
> **v6 (15/12/2026):** ensemble por média de rankings de **Random Forest + Extra Trees + regressão logística**,
> escolhido numa bancada de mais de 70 configurações. Captura **62% dos pedidos no top 10%** (v5: 49%; v4: 40%).

Versões anteriores: do v5 fica só a lista de variáveis (`saidas/treino_v5/metricas.json`), que o backtest usa para
retreiná-lo; as decisões dele continuam valendo (seção 6). O código do v4 e das tentativas v1–v3 foi removido na
organização final e está no histórico do git; os números de todas as versões seguem em `saidas/treino_v6/backtest_*.csv`.

---

## 1. Resultado em uma tabela

Teste no passado (`scripts/avaliar_backtest.py`): em 10 datas de corte (28/08/2025 a 25/05/2026), cada versão treina
só com o que se sabia na data, pontua os clientes e conferimos quem pediu cancelamento nos 90 dias seguintes.
"Top 10%" = os ~92 clientes de maior risco (alto + crítico), a lista que o time consegue atender.

| Versão | AUC | AP | Acertos no top 10% | Recall top 10% | Acertos no top 50 | Recall top 10% (qualquer motivo) |
|---|---|---|---|---|---|---|
| v4 | 0,68 | 0,076 | 44 de 111 | 40% | 32 | 25% |
| v5 | 0,78 | 0,177 | 54 de 111 | 49% | 48 | 31% |
| **v6** | **0,84** | **0,195** | **69 de 111** | **62%** | **56** | **41%** |

- **v6 contra v5: +15 acertos no top 10%, IC95% de +1 a +27** (bootstrap por cliente, 2000 sorteios; 98% de
  chance de ser melhor). Contando também "Encerramento da unidade": **+19, IC95% de +4 a +32**.
- **v6 contra v4: +25 acertos, IC95% de +9 a +44.**
- **Lift:** no top 10% do v6, 7,5% dos clientes pedem cancelamento, contra 1,2% na carteira (**~6x**).
- **Receita:** da receita mensal efetivamente perdida em pedidos (qualquer motivo, nas 10 datas), **60% estava no
  top 10% do v6**, contra 39% no v5.
- **Validação interna** (3 janelas temporais, `saidas/treino_v6/metricas_por_janela.csv`): AUC 0,84 e recall no top
  10% de 57% (v5: 0,77 e 46%).
- Arquivos: `saidas/treino_v6/backtest_resumo.csv`, `backtest_intervalos.csv`, `backtest_por_data.csv`.

### Exemplo para a apresentação: "se tivéssemos rodado em 25/05/2026"

Clientes que pediram cancelamento entre 25/05 e 23/08/2026 e a posição de cada um em cada versão (de ~930 clientes;
o top 10% vai até a posição 92). Lista completa: `saidas/treino_v6/backtest_2026-05-25_exemplo.csv`.

| Cliente | Motivo do pedido | v4 | v5 | **v6** |
|---|---|---|---|---|
| 4658 | Preço (contrato inteiro, após cancelar pontos em abril) | sem nota | 3º | **2º** |
| 2480 | Instabilidade | 11º | 12º | **4º** |
| 4561 | Instabilidade | 244º | 4º | **18º** |
| 6366 | Preço | 52º | 160º | **28º** |
| 3629 | Preço | 7º | 15º | **61º** |
| 2516 | Comunicação | 361º | 192º | **66º** |

Nessa data, o top 10% do v6 continha 6 dos 16 pedidos; o v5 e o v4 continham 5. Caso a caso, nenhuma versão vence
sempre: o ganho do v6 aparece na soma das 10 datas.

---

## 2. O modelo v6 e por que ele é assim

```
 56 variáveis ─┬─ Random Forest  (500 árvores, folha ≥ 10, sqrt)  ─ ranking ─┐
               └─ Extra Trees    (500 árvores, folha ≥ 10, sqrt)  ─ ranking ─┼─ média ─ Platt(logit) ─ probabilidade
 19 variáveis ──── Regressão logística (C = 0,1, log + padronização) ─ ranking ─┘           e score 0–100
 56 variáveis ──── LightGBM "explicador" (SHAP por família) ─────────────────────────────── motivo, frases, ação
```

**1. Seguimos o mapa de estimadores do scikit-learn.** O guia "Choosing the right estimator" (seção 14 da documentação
do scikit-learn 1.10) sugere, para *classificação com dados rotulados e menos de 100 mil amostras* (temos ~17 mil
linhas), começar por modelos lineares (LinearSVC), passar por Naive Bayes (para texto), Kernel Approximation e kNN e,
"se não funcionar", seguir para **SVC e Ensemble Classifiers**. Testamos um candidato de cada etapa no mesmo protocolo
(fase B, seção 3): o linear empata com o v5, kNN e SVC com kernel RBF pioram, e os **Ensemble Classifiers** (Random
Forest e Extra Trees) são os melhores. Ou seja, chegamos ao último degrau do mapa com evidência, não por escolha a priori.

**2. Bagging venceu boosting porque temos poucos positivos.** São só 74 clientes com pedido no treino. O gradient
boosting (v5) ajusta cada árvore aos erros da anterior e tende a "decorar" esses poucos exemplos. A Random Forest faz
a **média de centenas de árvores independentes** treinadas em amostras diferentes, o que reduz a variância, e as
Extra Trees sorteiam também os pontos de corte, reduzindo-a ainda mais (scikit-learn User Guide, *Ensembles: Random
forests and other randomized tree ensembles*; Breiman, 2001; Geurts et al., 2006). O resultado aparece na
confirmação: AUC de 0,85 a 0,88 nas florestas contra 0,78 no v5.

**3. Três modelos que erram diferente.** As florestas capturam interações não lineares (ex.: muitas quedas *e*
chamados fora do SLA); a regressão logística capta tendências lineares simples nas 19 variáveis-chave e é a mais
estável. A combinação tem o melhor AP e o melhor top 50 do desenvolvimento.

**4. Média de rankings, não de probabilidades.** Cada modelo tem uma escala própria (uma floresta com pesos de classe
não produz probabilidades comparáveis às da logística), e o que importa para o time é a **ordem** dos clientes. Cada
modelo ordena os clientes da data, tiramos a média das posições percentuais e só depois calibramos.

**5. Calibração de Platt sobre o logit da nota** (scikit-learn User Guide, *Probability calibration*; Platt, 1999;
Niculescu-Mizil & Caruana, 2005, que mostram que florestas e boostings precisam de calibração). Comparamos três
opções com validação cruzada entre as janelas temporais:

| Calibração | Brier | Log-loss | 1% de maior risco: previsto × observado |
|---|---|---|---|
| Platt sobre a nota (0–1) | 0,01107 | 0,0536 | 10% × 20% (subestima o topo) |
| **Platt sobre o logit da nota (adotada)** | **0,01068** | **0,0512** | **27% × 23%** |
| Isotônica | 0,01088 | 0,0526 | 27% × 20% |

**6. Escolha sem "olhar a prova".** Toda escolha (algoritmo, hiperparâmetros, variáveis, combinação) foi feita nas 6
primeiras datas (desenvolvimento). As 4 últimas (confirmação) só foram usadas para conferir no fim, e confirmaram:
25 acertos contra 18 do v5, AUC 0,87 contra 0,78.

---

## 3. Como chegamos nele: a bancada de experimentos

`scripts/experimentos.py` (motor) + `scripts/modelos_candidatos.py` (algoritmos) + `scripts/rodar_experimentos.py`
(fases). Resultados em `saidas/experimentos/resultados.csv` (uma linha por configuração) e `comparacoes.csv`
(diferença contra o v5 com IC95% por bootstrap de clientes).

**Protocolo:** o mesmo teste no passado do `avaliar_backtest.py`, dividido em **desenvolvimento** (6 datas, 71 casos)
e **confirmação** (4 datas, 40 casos). A bancada reproduz o v5 exatamente (54 acertos, AUC 0,7825) antes de qualquer
comparação. Métrica principal: acertos no top 10%; desempate por AP, AUC e top 50.

### Fase A: próximos passos do v5

| Configuração | Dev: acertos | Dev: AUC | Conf: acertos | Conclusão |
|---|---|---|---|---|
| v5 (referência) | 36 | 0,784 | 18 | — |
| + 19 variáveis novas (tendência 30×90 dias, concentração num ponto, horas de indisponibilidade, tempo de fechamento, visitas de campo, dias desde o último pedido...) | 40 | 0,785 | 16 | empate (77% de chance de ser melhor); piora na confirmação → **não adotadas** |
| − 4 variáveis de cadastro | 38 | 0,788 | 20 | empate → **adotado com as florestas** (fase C2) |
| tolerância de atraso de 0 ou 15 dias (em vez de 5) | 38–39 | 0,78 | 19 | insensível → **mantidos 5 dias** |
| regressão logística, 19 variáveis-chave | 39 | 0,776 | 21 | empate; com as 60 variáveis piora (−6) |
| v5 + logística (média de rankings) | 42 | 0,794 | 23 | primeiro ganho consistente → motivou a fase D |

### Fase B: algoritmos do mapa do scikit-learn

| Algoritmo | Dev: acertos | Dev: AUC | Conf: acertos | Conf: AUC |
|---|---|---|---|---|
| v5 (HistGB + LightGBM + XGBoost) | 36 | 0,784 | 18 | 0,780 |
| HistGradientBoosting / LightGBM / XGBoost isolados | 32 / 38 / 36 | 0,76–0,78 | 17–18 | 0,76–0,79 |
| CatBoost | 33 | 0,754 | 18 | 0,740 |
| **Random Forest** | **42** | **0,815** | **24** | **0,849** |
| **Extra Trees** | 39 | 0,800 | **24** | **0,864** |
| Linear SVC (19 chave) | 37 | 0,778 | 21 | 0,816 |
| Naive Bayes (19 chave) | 39 | 0,799 | 20 | 0,816 (AP baixo: 0,08) |
| kNN, k = 50 / 200 | 28 / 29 | 0,65 / 0,73 | 11 / 12 | 0,58 / 0,67 |
| SVC com kernel RBF | 28 | 0,697 | 13 | 0,702 |
| MLP (rede neural, 32 neurônios) | 27 | 0,699 | 17 | 0,711 |

### Fase C: hiperparâmetros e variações (só no desenvolvimento)

- **Random Forest:** grade de folha mínima (5, 10, 20, 40, 80) × `max_features` (sqrt, 0,3, 0,5). Há um **platô** com
  folha 5–20 e sqrt (42–45 acertos); folhas grandes perdem sinal. Escolhemos o centro: **folha 10, sqrt** (43
  acertos, AUC 0,814, AP 0,194).
- **Extra Trees:** o mesmo padrão; **folha 10, sqrt**.
- **Regressão logística:** C de 0,01 a 1 e penalidade L1 dão o mesmo resultado (38–39). Mantido **C = 0,1**.
- **Com a Random Forest:** sem cadastro, 43 acertos e AUC de 0,822 (contra 0,814) → **adotado**; variáveis novas,
  40 → não adotadas; peso maior para fotografias recentes (meia-vida de 180 ou 365 dias), sem efeito; treinar com
  "Encerramento" no alvo, 38 → confirma a decisão 2 do v5.

### Fase D: combinações (média de rankings)

| Combinação | Dev: acertos | Dev: AP | Dev: top 50 | Conf: acertos | Conf: AUC | Total |
|---|---|---|---|---|---|---|
| RF | 43 | 0,192 | 34 | 24 | 0,849 | 67 |
| RF + ET | 44 | 0,199 | 35 | 25 | 0,873 | 69 |
| RF + logística | 44 | 0,198 | 35 | 24 | 0,852 | 68 |
| **RF + ET + logística (v6)** | **44** | **0,212** | **38** | **25** | 0,870 | **69** |
| RF + ET + v5 + logística | 43 | 0,207 | 37 | 25 | 0,862 | 68 |
| v5 + logística | 42 | 0,197 | 33 | 23 | 0,823 | 65 |

**Estabilidade:** trocando a semente aleatória das florestas (7, 99, 2026), o v6 fica entre 68 e 70 acertos no
total (v5: 54). O ganho não depende de sorte na inicialização.

---

## 4. Como rodar

Pela raiz do repositório:

```bash
pip install -r ia/requirements.txt
python ia/scripts/preparacao/preparar_snapshots.py   # ~40 s  -> ia/dados/processados/snapshots_clientes.csv
python ia/scripts/treinar_e_gerar_previsoes.py       # ~1–2 min -> previsoes_atuais.csv + ia/saidas/treino_v6/
python ia/scripts/avaliar_backtest.py                # ~10 min -> backtest v4 × v5 × v6 em ia/saidas/treino_v6/ (opcional)
python ia/scripts/rodar_experimentos.py A B C C2 D   # ~1 h    -> bancada completa (opcional; usa cache)
```

Depois, para levar ao site: `cd backend && python scripts/importar_dados.py`, e, no front, `npm run mocks` e os
números de `frontend/src/apresentacao/dados.js` (ver "Atualizar os dados" em `DEPLOY.md`, na raiz).

Só mudou um texto ou uma ação em `explicacoes.py`? Rode `treinar_e_gerar_previsoes.py --so-prever`. Se o
`--so-prever` der erro ao carregar `modelos.joblib`, é diferença de versão das bibliotecas: treine de novo.

### Arquivos

| Arquivo | O que faz |
|---|---|
| `scripts/preparacao/preparar_snapshots.py` | Monta a base: 1 linha por (cliente, data), com variáveis dos 90 dias anteriores e o rótulo dos 90 dias seguintes |
| `scripts/modelo_v6.py` | **O modelo v6** (membros, variáveis, hiperparâmetros, média de rankings). Usado pelo treino e pelo backtest |
| `scripts/treinar_e_gerar_previsoes.py` | Valida, calibra, treina e gera a previsão de 31/08/2026 |
| `scripts/explicacoes.py` | **Regras de negócio**: famílias de sinal, textos, ações e times. Editável sem saber ML |
| `scripts/avaliar_backtest.py` | Teste no passado v4 × v5 × v6, com intervalos de confiança |
| `scripts/experimentos.py`, `modelos_candidatos.py`, `rodar_experimentos.py` | Bancada de experimentos (seção 3) |
| `saidas/treino_v6/` | Métricas, importâncias, backtest e o modelo salvo |
| `saidas/experimentos/` | Resultados da bancada (o `cache/` é regenerável e fica fora do git) |

### Colunas de `previsoes_atuais.csv` (contrato com o backend, igual ao v5)

Este CSV é a única saída da IA que outro projeto consome: o backend o importa com
`backend/scripts/importar_dados.py`. Ao mudar colunas, avise o dev do back.

`cliente_id`, `score` (0–100, posição no ranking), `probabilidade_90d` (calibrada), `nivel`
(baixo 70% · médio 20% · alto 7% · crítico 3%), `previsao` (1 = alto ou crítico), `motivo_principal`, `fatores`
(até 3 frases), `acao_sugerida`, `time_responsavel`, `pedido_em_andamento` (1 = o cliente já tem pedido aberto),
`data_referencia`.

---

## 5. Decisões do v6

### v6-1: ensemble Random Forest + Extra Trees + regressão logística, por média de rankings
Seções 2 e 3. Ganho de +15 acertos no top 10% sobre o v5 (IC95% de +1 a +27), confirmado no período reservado.

### v6-2: saem 4 variáveis de cadastro
`dias_desde_cadastro`, `uf`, `faixa_colaboradores` e `porte_empresa` não têm relação causal com cancelar (a primeira
tinha AUC univariada de 0,48). Sem elas, a floresta empata em acertos e melhora a AUC (0,822 contra 0,814). Menos
variáveis espúrias também significam menos risco de viés regional ou por porte.

### v6-3: as 14 variáveis novas são calculadas, mas não entram no modelo
Tendência de 30 contra 90 dias, concentração de quedas e chamados num único ponto, horas de indisponibilidade,
problemas longos, tempo médio de fechamento, visitas de campo, atraso máximo, faturamento dos últimos 30 dias, dias
desde o último pedido e a tolerância de atraso com 0 e 15 dias. **Nenhuma melhorou o ranking** (fases A e C2): o
sinal delas já está nas variáveis de 90 dias. Continuam nos snapshots para análises e para futuras explicações.

### v6-4: calibração de Platt sobre o logit da nota
Seção 2, item 5. Efeito prático: a média das probabilidades (1,24%) bate com a taxa real (1,37%), o top 10% tem
média de 7,3% (observado no backtest: 7,5%) e o cliente mais arriscado chega a ~59%. A **perda esperada** da carteira
(probabilidade × receita × 12) caiu de R$ 2,9 mi para R$ 1,5 mi: não porque o risco caiu, mas porque o v5
superestimava as probabilidades do meio da lista.

### v6-5: o motivo continua vindo de um LightGBM "explicador"
Florestas não têm contribuições SHAP exatas no scikit-learn, e a explicação por família já foi validada no v5. Um
LightGBM treinado nas mesmas 56 variáveis gera as contribuições; o **ranking** vem do ensemble v6. Nos 4 clientes com
pedido aberto, o motivo apontado continua batendo com o declarado (4706: rede × instabilidade; 6366: financeiro × preço).

---

## 6. Decisões herdadas do v5 (continuam valendo)

Cada decisão foi uma mudança pequena sobre o v4, testada isoladamente no backtest (linhas A a F em
`backtest_resumo.csv`).

### Decisão 1: horizonte de 90 dias (era 30)
- **Por quê:** o desafio pergunta *"quais têm mais risco de pedir cancelamento nos próximos três meses"*. Com 30 dias,
  o modelo resolvia outra pergunta, mais difícil e menos útil: o time precisa de tempo para agir.
- **Evidência:** foi a mudança que mais rendeu. No backtest, AUC de 0,68 para 0,79 e recall no top 10% de 40% para 51% (A → B).
- **Cuidado:** com snapshots a cada 30 dias e janela de 90, o mesmo pedido aparece em até 3 snapshots, que veem o
  cliente 1, 2 e 3 meses antes do pedido. Por isso as linhas positivas sobem de 99 para 235, mas os pedidos
  distintos são 74. Por isso também o embargo da validação subiu para 3 snapshots (decisão 6).

### Decisão 2: pedidos por "Encerramento da unidade" saem do treino
- **Por quê:** comparando os 90 dias antes de cada pedido com clientes ativos aleatórios, cada motivo deixa um
  rastro diferente, e "Encerramento da unidade" não deixa nenhum (o próprio LEIA-ME avisa que alguns cancelamentos
  não dão sinal):

  | Motivo (nº de pedidos) | Quedas Zabbix/ponto | Chamados fora do SLA | Chamados repetidos | % faturas atrasadas |
  |---|---|---|---|---|
  | Instabilidade (32) | **8,4** | **4,8** | **1,3** | 24% |
  | Atendimento (12) | 3,4 | **2,3** | **0,9** | 31% |
  | Comunicação (16) | **4,5** | **2,1** | 0,2 | 38% |
  | Preço (24) | 2,8 | 0,9 | 0,0 | **76%** |
  | Encerramento da unidade (49) | 2,9 | 0,8 | 0,1 | 44% |
  | *Clientes ativos (referência)* | *2,7* | *0,8* | *0,15* | *43%* |

  Esses 49 pedidos (35% do total) ensinavam ao modelo que "cliente com perfil normal também cancela", o que é ruído.
- **Como:** as linhas cujo único pedido futuro é por esse motivo são **descartadas** do treino (nem positivo, nem
  negativo). A coluna `cancelou_90d_qualquer_motivo` continua na base e é usada na avaliação.
- **Evidência:** AP de 0,14 para 0,18 e acertos no top 50 de 39 para 47 (B → C).
- **Limitação:** o campo de motivo é `[Sugerido]`, ou seja, ainda não existe no Bitrix24 real. Em produção, ou o
  campo é criado (recomendação para o grupo), ou o filtro precisa ler o texto livre do motivo.

### Decisão 3: o cliente que cancelou só alguns pontos continua na base
- **Por quê:** no v4 o cliente saía da base no primeiro pedido de qualquer tipo. Assim **39 clientes ativos
  ficavam sem nota** (882 previstos × 920 ativos). Além disso, **15 dos 58 clientes que cancelaram pontos depois
  pediram o cancelamento do contrato inteiro**: era o sinal mais forte da base, e o v4 o jogava fora.
- **Como:** o cliente só sai depois de pedir o cancelamento do *contrato completo*. Os pedidos parciais anteriores
  viram a variável `pedidos_parciais_anteriores`. Taxa de novo pedido em 90 dias: 10,1% para quem já tem pedido
  parcial, contra 1,2% para os demais.

### Decisão 4: pedidos contam em qualquer etapa (no v4, só "Finalizado")
- **Por quê:** um pedido aberto já é um pedido. O cliente 4658 pediu o cancelamento do contrato em 29/07/2026, e
  como o pedido ainda estava na etapa "Financeiro", o v4 o tratava como "não cancelou". Afeta 6 pedidos, todos recentes.

### Decisão 5: mesmas variáveis do v4 + 5 novas (a lista enxuta foi testada e NÃO adotada)
> **No v6:** as 5 variáveis novas continuam; as 4 de cadastro saíram (decisão v6-2); a lista enxuta de 19 virou a entrada da regressão logística.
- **Novas variáveis**, todas citadas no enunciado ou vistas na análise acima:
  `chamados_repetidos_90d` (título "(Negócio repetido)"), `pct_titulos_atrasados_90d` (pagos com mais de 5 dias de
  atraso ou não pagos), `dias_ate_fim_vigencia` ("contrato perto do fim também é um sinal"),
  `pedidos_parciais_anteriores` e `graves_por_ponto`.
- **Hipótese testada e rejeitada:** reduzir as ~55 variáveis do v4 a ~19 variáveis-chave por família (achávamos
  que eram variáveis demais para tão poucos positivos). Resultado: **piorou ou empatou** (linha E: 51 acertos
  contra 54 a 59). Os GBMs regularizados lidam bem com variáveis extras. Mantivemos a regra do v4 ("todas as
  colunas do snapshot entram"), o que também é a mudança menos brusca.
- **Custo honesto das variáveis novas:** C → D = −5 acertos (intervalo de 95%: −11 a 0), um empate técnico. Elas
  ficaram porque dão as **explicações** mais úteis ("já cancelou pontos", "vigência termina em 131 dias").
- **Observação:** `dias_desde_cadastro`, que era a variável nº 1 do v4, quase não separa sozinha quem cancela
  (AUC univariada 0,48). Continua no modelo (é família "perfil" e nunca vira motivo), mas é candidata a sair
  (próximos passos).

### Decisão 6: mesmo algoritmo do v4, com embargo maior
> **No v6:** os algoritmos mudaram (decisão v6-1); o embargo de 90 dias continua.
- HistGradientBoosting + LightGBM + XGBoost, com os mesmos hiperparâmetros, o mesmo peso de classe (raiz da
  razão), a mesma calibração de Platt e a mesma regra de ensemble (modelos com AP ≥ 80% do melhor). O score
  continua sendo a posição no ranking, com as mesmas faixas.
- **Embargo de 1 para 3 snapshots** na validação temporal: o rótulo de um snapshot de treino olha 90 dias à
  frente; sem 90 dias de folga, ele "veria" o período de validação.

### Decisão 7: explicação por família de sinal, com ação e time
- **Como funciona** (`explicacoes.py`):
  1. Um LightGBM "explicador" (no v6, treinado à parte nas mesmas 56 variáveis das florestas) calcula, para cada cliente, quanto cada variável empurrou o risco (contribuição SHAP).
  2. As contribuições são somadas por família: **Qualidade da rede** (Zabbix), **Atendimento** (chamados Bitrix24),
     **Financeiro** (Omie), **Contrato** (pontos, pedidos, vigência) e **Perfil** (cadastro).
  3. A família acionável com maior soma vira o **motivo principal**. "Perfil" nunca vira motivo, porque não existe
     ação para "ser B2B".
  4. O texto cita a variável da família que mais pesou **e que está ao menos 50% pior que a mediana** dos clientes
     ativos. Isso evita frases contraditórias, como "1,5 problemas por ponto (mediana 2,9)", que apareciam no
     primeiro rascunho.
  5. Cada motivo tem uma ação e um time (Suporte/NOC, Suporte, Financeiro + Comercial, Comercial).
- **Antes (v4):** `atraso sobre aberto: 0.6667 (mediana 0)`.
  **Agora:** `Financeiro: 75% do valor em aberto já vencido (mediana dos clientes: 0%)`.
- **Vigência:** só é citada se vence nos próximos 180 dias ou venceu há até 90. 56% dos clientes continuam faturando
  depois da "Vigência Fim", o que sugere um campo desatualizado, não risco.

### Decisão 8: a previsão usa o status atual
- Na data da previsão, o status do contrato é conhecido, então só os contratos "Ativa" recebem nota (920, como no
  cadastro). Isso remove 2 clientes que já pediram o cancelamento do contrato inteiro.
- `pedido_em_andamento = 1` marca os 4 ativos com pedido de pontos ainda aberto: para eles a ação já não é prevenir,
  é tentar reverter. Os 4 aparecem como alto/crítico. Parte disso vem do próprio pedido, que entra em
  `pedidos_parciais_anteriores`.

---

## 7. Limitações (para dizer na apresentação)

- **Poucos eventos:** 74 clientes distintos com pedido no treino. Qualquer métrica tem margem larga, por isso os
  intervalos de confiança e o período de confirmação.
- **A probabilidade é baixa para a maioria** (mediana ~0,5%; média do top 10%: ~7%), porque a taxa base é ~1,4%.
  O número que importa para o time é o **ranking** (score/nível).
- **Cerca de 4 em cada 10 pedidos ainda escapam** do top 10%. Parte não deixa sinal (encerramento de unidade,
  licitação perdida); parte deixa sinais que a base não tem (contato comercial, troca de gestor).
- **Caso a caso, nenhuma versão vence sempre** (exemplo de 25/05): o ganho é estatístico, na soma das datas.
- **O motivo é uma hipótese para o time investigar**, não um diagnóstico.

---

## 8. Próximos passos

Feitos no v6 (eram os itens 1, 2, 4, 6 e 7 da lista do v5): logística no ensemble ✓, sem cadastro ✓, variáveis por
ponto e de tendência ✓ (testadas, sem ganho), sensibilidade da tolerância ✓ (insensível), experimentos antigos
removidos na organização final ✓ (estão no histórico do git). O item 3 (priorizar por receita) já existe no backend
(`ordenar=perda_esperada`), e agora a probabilidade calibrada torna essa ordenação confiável.

1. **Retreinar todo mês** com os pedidos novos; acompanhar o backtest. Com mais eventos, vale repetir a fase C.
2. **Modelos por motivo** (rede e atendimento × preço e financeiro): os sinais são muito diferentes entre motivos
   (seção 6, decisão 2). Hoje são poucos casos por motivo; com mais histórico, vale tentar.
3. **Ler o texto livre** dos motivos de cancelamento e dos chamados (ex.: TF-IDF com Naive Bayes, ou um modelo de
   linguagem) para separar automaticamente "encerramento" de "insatisfação", sem depender do campo `[Sugerido]`.
4. **Medir o efeito das ações:** registrar quem foi contatado e comparar a taxa de cancelamento (teste A/B).
5. **SHAP das próprias florestas** (pacote `shap`, TreeExplainer) para que o motivo venha do mesmo modelo que ordena.

---

## 9. Referências

- scikit-learn. *Choosing the right estimator* (mapa de estimadores), seção 14 da documentação 1.10.
  https://scikit-learn.org/stable/machine_learning_map.html
- scikit-learn User Guide: *Ensembles: Gradient boosting, random forests, bagging, voting, stacking* (Random Forests e
  Extremely Randomized Trees); *Probability calibration*; *Model evaluation* (ROC AUC e average precision);
  *Cross-validation* (validação em séries temporais).
- Pedregosa, F. et al. *Scikit-learn: Machine Learning in Python*. JMLR 12, 2011.
- Breiman, L. *Random Forests*. Machine Learning 45, 2001.
- Geurts, P.; Ernst, D.; Wehenkel, L. *Extremely randomized trees*. Machine Learning 63, 2006.
- Platt, J. *Probabilistic Outputs for Support Vector Machines and Comparisons to Regularized Likelihood Methods*, 1999.
- Niculescu-Mizil, A.; Caruana, R. *Predicting Good Probabilities with Supervised Learning*. ICML, 2005.
- Lundberg, S.; Lee, S.-I. *A Unified Approach to Interpreting Model Predictions* (SHAP). NeurIPS, 2017.
- Ke, G. et al. *LightGBM*. NeurIPS, 2017. Chen, T.; Guestrin, C. *XGBoost*. KDD, 2016.
- López de Prado, M. *Advances in Financial Machine Learning* (purga e embargo na validação temporal). Wiley, 2018.

---

## 10. O que foi e o que pode ser apagado

- Já apagados na organização final: o código do v4, os experimentos v1–v3 (incluindo PyTorch), o painel Flask e o
  modelo treinado do v5. Sem o código do v4, o backtest pula as configurações A e B sozinho (os números delas
  seguem em `saidas/treino_v6/backtest_resumo.csv`).
- **`saidas/treino_v5/metricas.json`**: precisa ficar enquanto o backtest e a bancada compararem com o v5.
- **`saidas/experimentos/cache/`**: regenerável (já está no `.gitignore`).
