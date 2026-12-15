# Modelo de risco de cancelamento (v5)

> **Em uma frase:** para cada cliente ativo em 31/08/2026, o modelo estima a chance de ele **pedir cancelamento
> (do contrato ou de pontos) nos próximos 90 dias**, ordena os clientes por esse risco, diz **qual família de
> sinal** puxa o risco (rede, atendimento, financeiro ou contrato) e sugere **a ação e o time responsável**.

Este documento explica o que mudou do v4 para o v5, **por que** cada decisão foi tomada, os resultados medidos
e o que ainda dá para melhorar. A versão anterior está congelada em `ia/_arquivo_v4/` para comparação.

---

## 1. Resultado em uma tabela

Teste no passado (`ia/scripts/avaliar_backtest.py`): em 10 datas de corte (28/08/2025 a 25/05/2026), cada
versão treina só com o que se sabia na data, pontua os clientes e conferimos quem pediu cancelamento nos 90 dias
seguintes. "Top 10%" = os ~92 clientes de maior risco, que é a lista que o time conseguiria atender.

| Versão | AUC | AP | Acertos no top 10% | Recall top 10% | Acertos no top 50 |
|---|---|---|---|---|---|
| **v4** (original) | 0,68 | 0,08 | 44 de 111 | 40% | 32 |
| **v5** (atual) | **0,78** | **0,18** | **54 de 111** | **49%** | **48** |

*Verdade = pedidos de cancelamento por motivos que deixam sinal (ver decisão 2). Considerando também
"Encerramento da unidade": v4 acerta 48 de 195 (25%), v5 acerta 60 de 195 (31%).*

- A diferença v4 → v5 é de **+10 acertos (intervalo de 95%: +4 a +18)**, por bootstrap sobre as datas de corte.
  Ou seja, a melhora é real, não sorte.
- AP de um sorteio aleatório ≈ 0,012 (a taxa de cancelamento). O v5 tem AP ~15x maior que o acaso.
- Os 111 "positivos" são pares (cliente, data). Como as janelas de 90 dias se sobrepõem, o mesmo pedido aparece em
  até 3 datas. São ~40 pedidos distintos no período testado. **Diferenças de 3 a 5 acertos são ruído.**

### Exemplo para a apresentação: "se tivéssemos rodado em 25/05/2026"

Dos 16 clientes que pediram cancelamento entre 25/05 e 23/08/2026:

| Cliente | Motivo do pedido | Posição no v4 | Posição no v5 |
|---|---|---|---|
| 4658 | Preço (contrato inteiro, após cancelar pontos em abril) | **não pontuado** | **3º** |
| 4561 | Instabilidade | 244º | **4º** |
| 2480 | Instabilidade | 11º | 12º |
| 3629 | Preço | 7º | 15º |
| 2076 | Comunicação | 227º | 70º |

(Lista completa do top 30 em `saidas/treino_v5/backtest_2026-05-25_top30.csv`.)

---

## 2. Como rodar

Pela raiz do repositório:

```bash
pip install -r ia/requirements.txt
python ia/scripts/preparacao/preparar_snapshots.py   # ~35 s  -> ia/dados/processados/snapshots_clientes.csv
python ia/scripts/treinar_e_gerar_previsoes.py       # ~40 s  -> previsoes_atuais.csv + ia/saidas/treino_v5/
python ia/scripts/avaliar_backtest.py                # ~3 min -> ia/saidas/treino_v5/backtest_*.csv (opcional)
```

Só mudou um texto ou uma ação em `explicacoes.py`? Rode `treinar_e_gerar_previsoes.py --so-prever`.

Se `--so-prever` der erro ao carregar `modelos.joblib`, é diferença de versão de biblioteca. Basta treinar de novo
(sem a flag). Versões usadas: Python 3.13, pandas 3.0, scikit-learn 1.9, LightGBM 4.7, XGBoost 3.4.

### Arquivos

| Arquivo | O que faz |
|---|---|
| `scripts/preparacao/preparar_snapshots.py` | Monta a base: 1 linha por (cliente, data), com variáveis dos 90 dias anteriores e o rótulo dos 90 dias seguintes |
| `scripts/treinar_e_gerar_previsoes.py` | Valida, calibra, treina e gera a previsão de 31/08/2026 |
| `scripts/explicacoes.py` | **Regras de negócio**: famílias de sinal, textos, ações e times. Editável sem saber ML |
| `scripts/avaliar_backtest.py` | Teste no passado v4 × v5 (e variações) |
| `saidas/treino_v5/` | Métricas, importância das variáveis, backtest e o modelo salvo |

### Colunas de `previsoes_atuais.csv` (contrato com o backend)

Este CSV é a única saída da IA que outro projeto consome: o backend o importa com
`backend/scripts/importar_dados.py`. Ao mudar colunas, avise o dev do back.


`cliente_id`, `score` (0–100, posição no ranking), `probabilidade_90d` (calibrada), `nivel`
(baixo 70% · médio 20% · alto 7% · crítico 3%), `previsao` (1 = alto ou crítico), `motivo_principal`, `fatores`
(até 3 frases), `acao_sugerida`, `time_responsavel`, `pedido_em_andamento` (1 = o cliente já tem pedido aberto),
`data_referencia`.

---

## 3. Decisões e motivos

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
- HistGradientBoosting + LightGBM + XGBoost, com os mesmos hiperparâmetros, o mesmo peso de classe (raiz da
  razão), a mesma calibração de Platt e a mesma regra de ensemble (modelos com AP ≥ 80% do melhor). O score
  continua sendo a posição no ranking, com as mesmas faixas.
- **Embargo de 1 para 3 snapshots** na validação temporal: o rótulo de um snapshot de treino olha 90 dias à
  frente; sem 90 dias de folga, ele "veria" o período de validação.

### Decisão 7: explicação por família de sinal, com ação e time
- **Como funciona** (`explicacoes.py`):
  1. O LightGBM calcula, para cada cliente, quanto cada variável empurrou o risco (contribuição SHAP).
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

## 4. Limitações (para dizer na apresentação)

- **Poucos eventos:** 74 clientes distintos com pedido no treino. Qualquer métrica tem margem larga. Por isso os
  intervalos de confiança.
- **A probabilidade é baixa mesmo para os críticos** (máximo ~0,4, mediana ~0,01). É esperado com ~1,4% de taxa
  base. O número que importa para o time é o **ranking** (score/nível), não a probabilidade isolada.
- **Cerca de metade dos pedidos não é antecipada** no top 10%. Parte não deixa sinal (encerramento, licitação perdida);
  parte talvez deixe sinais que a base não tem (contato comercial, reclamações fora do suporte).
- **O motivo é uma hipótese para o time investigar**, não um diagnóstico. Ele diz o que nos dados mais pesou para
  o risco, não por que o cliente vai sair.

---

## 5. Próximos passos (em ordem de impacto estimado)

1. **Testar a regressão logística no ensemble.** No backtest, uma regressão logística simples com as 19
   variáveis-chave acertou **+11 no top 10% em relação ao v5** (intervalo de 95%: +3 a +19; linha F). Não foi adotada
   agora para não mudar o algoritmo de forma brusca. Caminho sugerido: adicioná-la como 4º membro do ensemble em
   `fabricar()` (pipeline imputer → StandardScaler → `LogisticRegression(C=0.1, class_weight="balanced")`, com
   `ColumnTransformer` selecionando `ex.variaveis_chave()`) e medir com `avaliar_backtest.py`. Se ganhar, o motivo
   continua vindo do LightGBM, que é treinado à parte como "explicador".
2. **Tirar variáveis de cadastro sem relação causal** (`dias_desde_cadastro`, `uf`, `faixa_colaboradores`,
   `porte_empresa`) e medir. Um teste preliminar deu AUC um pouco maior com recall igual: vale confirmar.
3. **Ordenar por receita em risco.** Hoje a lista é ordenada por probabilidade. Multiplicar pela receita mensal
   (ou usar `[Sugerido] Valor mensal impactado` como alvo de regressão) prioriza quem mais pesa no caixa.
4. **Variáveis de tendência por ponto:** um ponto específico com quedas crescentes pode ser mais informativo que a
   média por ponto. Exemplo: o maior número de problemas num único ponto em 90 dias.
5. **Modelos por motivo** (rede/atendimento × preço/financeiro): os sinais são muito diferentes entre motivos (tabela
   da decisão 2). Com tão poucos casos, só vale tentar se sobrar tempo.
6. **Análise de sensibilidade da tolerância de atraso** (`TOLERANCIA_ATRASO_DIAS = 5`) e da janela da vigência
   (`JANELA_VIGENCIA`). São escolhas razoáveis, não otimizadas.
7. **Experimentos antigos** (`scripts/treinamento/`, `saidas/treino_v2/`, `saidas/risco/`, `modelos/pytorch/`):
   não fazem parte do pipeline. Podem ser apagados ou arquivados depois de conferir que nada é aproveitável.

---

## 6. O que pode ser apagado depois

- **`ia/_arquivo_v4/`**: código, base e saídas do v4, guardados só para comparação. Pode ser apagada quando o time
  não precisar mais comparar. Depois disso, rode o backtest com `--sem-v4`.
- **`ia/saidas/treino_v5/backtest_*.csv`**: são regerados pelo `avaliar_backtest.py`.
