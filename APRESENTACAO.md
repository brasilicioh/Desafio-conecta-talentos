# Guia da apresentação: Central Inteligente de Experiência do Cliente

> Para quem vai apresentar e para quem vai montar os slides. Tudo o que está aqui foi calculado a partir da base
> fictícia do desafio e dos resultados do nosso modelo (data de corte: **31/08/2026**). Se o modelo for
> retreinado, confira os números marcados com ⟳ antes de apresentar.
> Os slides do site leem os números de `frontend/src/apresentacao/dados.js`: se algum número mudar aqui, mude lá
> também. Números do modelo **v6** (Random Forest + Extra Trees + regressão logística).

**Sumário**
1. [O sistema em 30 segundos](#1-o-sistema-em-30-segundos)
2. [O problema e o contexto](#2-o-problema-e-o-contexto)
3. [Nossa ideia](#3-nossa-ideia)
4. [Os dados](#4-os-dados)
5. [Retrato da base em números](#5-retrato-da-base-em-números)
6. [O que descobrimos nos dados](#6-o-que-descobrimos-nos-dados)
7. [Estratégia de análise de dados](#7-estratégia-de-análise-de-dados)
8. [O modelo de IA](#8-o-modelo-de-ia)
9. [Resultados: o modelo funciona?](#9-resultados-o-modelo-funciona)
10. [O que o sistema diz hoje (31/08/2026)](#10-o-que-o-sistema-diz-hoje-31082026)
11. [Clientes para a demonstração](#11-clientes-para-a-demonstração)
12. [Ações sugeridas por motivo](#12-ações-sugeridas-por-motivo)
13. [O produto e o roteiro da demo](#13-o-produto-e-o-roteiro-da-demo)
14. [Arquitetura e stack](#14-arquitetura-e-stack)
15. [Integração com Bitrix24, Omie e Zabbix](#15-integração-com-bitrix24-omie-e-zabbix)
16. [LGPD, ética e limitações](#16-lgpd-ética-e-limitações)
17. [Processo criativo](#17-processo-criativo)
18. [Benchmarks e referências](#18-benchmarks-e-referências)
19. [Impacto e próximos passos](#19-impacto-e-próximos-passos)
20. [Perguntas prováveis da banca](#20-perguntas-prováveis-da-banca)
21. [Sugestão de roteiro de slides](#21-sugestão-de-roteiro-de-slides)
22. [Glossário](#22-glossário)

---

## 1. O sistema em 30 segundos

**Nome do produto: Canudo**, da equipe **Canudos**. É uma sigla: **C**ruzamento de **A**tendimento, **N**otas,
**U**ptime, **D**ébitos e **O**corrências. Cada letra é uma fonte de sinal que o sistema cruza: chamados (Bitrix24),
faturamento (Bitrix24), quedas de rede (Zabbix), títulos em atraso (Omie) e pedidos de cancelamento (Bitrix24). A
metáfora: um canudo puxa para um só ponto o que está espalhado. Slogan: *"Os sinais de cancelamento, puxados para
um só lugar."* Ícone: `</>`, com a barra em ciano dobrada como um canudo.

**A apresentação é feita no próprio site** (`/apresentacao/1`); os slides usam os números deste guia.

> **Hoje o Grupo Interjato só descobre que um cliente quer sair quando o pedido de cancelamento chega. Nossa
> Central cruza quedas de rede (Zabbix), chamados (Bitrix24) e pagamentos (Omie) de cada cliente e, com um modelo
> de IA, aponta quem tem mais risco de pedir cancelamento nos próximos 90 dias, por que, o que fazer e qual time
> deve agir.**

Três números para memorizar ⟳:
- **R$ 1,02 mi por mês** de receita em clientes de risco alto ou crítico (92 clientes, 9,5% da carteira ativa).
- Num teste no passado, a nossa lista de 10% mais arriscados reuniu **62%** dos pedidos de cancelamento dos 90
  dias seguintes (primeira versão: 40%) e **60% da receita** que de fato foi perdida.
- Quem está no topo da lista tem **cerca de 6 vezes** mais chance de pedir cancelamento que a média.

---

## 2. O problema e o contexto

**O desafio, nas palavras do enunciado (resumido):** o pedido de cancelamento chega quando a decisão já foi
tomada. Os sinais aparecem antes (quedas, instabilidade, chamados repetidos, atrasos de pagamento), mas estão
espalhados em sistemas diferentes e ninguém os cruza a tempo.

**O Grupo Interjato** é uma holding de Natal/RN com empresas de tecnologia:

| Empresa | Segmento |
|---|---|
| EVOS | conectividade, segurança no transporte de dados, SD-WAN, atendimento 24 h |
| Mesotech | videomonitoramento com IA e controle de acesso (cidades inteligentes, segurança pública, escolas, varejo, indústria) |
| Zaori Data | plataformas de dados, monitoramento e gestão (educação, agro, indústria, logística, energia) |
| Gotiva | IA para o setor público (tribunais, MPs, procuradorias, defensorias) |
| Instituto Affare | pesquisas de opinião, eleitorais, de mercado e de gestão |

Na base do desafio aparecem clientes trazidos pela **EVOS (809)** e pela **Mesotech (191)**.

**Quem sofre o problema:** clientes públicos e privados e os times de **Suporte, Comercial e Financeiro**.

**Sistemas reais envolvidos:** **Bitrix24** (CRM: clientes, pontos, chamados, cancelamentos, faturamento),
**Omie** (ERP financeiro: contas a receber) e **Zabbix** (monitoramento de rede de cada ponto).

**Pergunta oficial do desafio (LEIA-ME da base):** entre os clientes ativos em 31/08/2026, quais têm mais risco de
pedir cancelamento **nos próximos três meses**, por quê, e o que Suporte e Comercial devem fazer?

**Critérios de sucesso:** (1) identificar corretamente os clientes em risco, (2) explicar o motivo, (3) sugerir
ações práticas, (4) ser viável integrar com Bitrix24, Omie e Zabbix. Cada um tem resposta neste guia.

---

## 3. Nossa ideia

**De reativo para preventivo.** Em vez de esperar o pedido, uma "central" que olha todo mês para cada cliente e
responde quatro perguntas:

| Pergunta | Como respondemos |
|---|---|
| **Quem** está em risco? | Nota de risco 0–100 por cliente e nível (crítico, alto, médio, baixo) |
| **Por quê?** | Motivo principal (rede, atendimento, financeiro ou contrato) e até 3 frases com números do próprio cliente comparados com a mediana da carteira |
| **O que fazer?** | Ação sugerida, específica para cada motivo |
| **Quem faz?** | Time responsável: Suporte/NOC, Suporte, Financeiro + Comercial ou Comercial |

**Diferenciais para destacar:**
- **Explica, não só pontua.** A banca pediu "mostrar o motivo". Cada nota vem com o porquê em linguagem de
  negócio ("8,2 problemas de rede por ponto em 90 dias; mediana dos clientes: 2,9").
- **Prioriza por dinheiro.** Além do risco, mostramos a receita em jogo e a **perda esperada** (probabilidade ×
  receita anual).
- **Honestidade estatística.** Testamos o modelo "no passado", com intervalo de confiança, e mostramos inclusive
  hipóteses que testamos e **rejeitamos** (seção 9).
- **Pronto para integrar.** A API foi desenhada para trocar as planilhas pelas APIs reais sem mudar as telas
  (seção 15).

---

## 4. Os dados

Base fictícia no formato real dos sistemas: **dois anos, de 01/09/2024 a 31/08/2026**.

| Arquivo | Sistema | Linhas | O que tem |
|---|---|---|---|
| `bitrix_empresas` | Bitrix24 CRM | 1.000 | cadastro dos clientes |
| `bitrix_pontos` | Bitrix24 (SPA Pontos) | 4.579 | cada instalação do cliente (escola, loja, subestação...) |
| `bitrix_chamados_suporte` | Bitrix24 (pipeline Suporte) | 15.831 | chamados |
| `bitrix_faturamento` | Bitrix24 (SPA Faturamento) | 21.484 | faturamento mensal |
| `bitrix_cancelamentos` | Bitrix24 (SPA Cancelamento) | 138 | pedidos de cancelamento |
| `omie_clientes` | Omie | 1.045 | cadastro financeiro (45 a mais que o CRM: fornecedores e antigos) |
| `omie_contas_receber` | Omie | 21.484 | títulos e pagamentos |
| `zabbix_eventos` | Zabbix | 192.701 | início e fim de cada problema de rede |

**Como as tabelas se ligam:** Zabbix → ponto pela **etiqueta**; ponto, chamado, cancelamento e faturamento →
cliente pelo **ID do Bitrix**; Omie → Bitrix pelo **CNPJ** (o Omie não tem o ID do Bitrix, como na vida real).

**Armadilhas que tratamos (vale um slide de "engenharia de dados"):**
- **Três formatos de data:** ISO com fuso (Bitrix), `dd/mm/aaaa` (Omie) e Unix timestamp em UTC (Zabbix).
- **Zabbix em pares:** cada problema tem uma linha de início (`value=1`) e outra de recuperação (`value=0`); a
  duração sai da ligação pelo `r_eventid`.
- **Ligação por CNPJ** entre CRM e financeiro, com cadastros extras no Omie.
- **Status atual "contamina" o passado:** campos como "Status do Contrato" e "Ponto Ativo" mostram a situação de
  hoje. Para treinar, **reconstruímos a situação em cada data** (pontos ativos pelo início e fim do contrato,
  títulos em aberto pela data de pagamento), sem usar esses campos.
- **Campos `[Sugerido]`** (categoria do motivo, valor impactado) ainda não existem no Bitrix real; usamos e
  recomendamos que sejam criados.

---

## 5. Retrato da base em números

### Clientes
- **1.000 clientes:** **920 ativos** e **80 cancelados** na data de corte.
- **Segmento:** 698 **B2G** (governo, 70%) e 302 **B2B** (privado, 30%).
- **Área:** Governo 344 · Segurança Pública 144 · Educação 110 · Saúde 109 · Energia 94 · Justiça 73 · Indústria
  49 · Varejo 42 · Logística 35.
- **Estado:** RN 698 · PB 117 · CE 108 · PE 77. Cidades com mais clientes: Natal (295), Parnamirim (99), Recife
  (77), Fortaleza (76), João Pessoa (69), João Câmara (58).
- **SLA contratado:** 4 h (320), 8 h (342), 24 h (338).
- **Pontos:** 4.579 instalações (4.245 ativas); mediana de **3 pontos por cliente**, média de 4,6.

### Dinheiro
- **Faturamento mensal cresceu de R$ 7,8 mi (set/2024) para R$ 10,7 mi (ago/2026)**; R$ 233,5 mi em 24 meses.
- **Carteira ativa:** R$ 10,68 mi por mês ⟳. Ticket médio de R$ 11,6 mil/mês por cliente (mediana R$ 7,3 mil).

### Suporte (Bitrix24)
- **15.831 chamados**; **31,6% fecharam fora do SLA**; **6,8% são "repetidos"** (o cliente já tinha um chamado
  parecido aberto).
- Problemas: Indisponibilidade 8.338 (53%) · Oscilação 2.682 · Lentidão 1.843 · Dúvida 1.311 · Configuração 848 ·
  Perda de pacotes 809.
- Escalonamento: NOC 6.208 · Suporte 5.159 · NOI (campo) 4.065 · Projetos 399.
- Tempo mediano até o fechamento: **3,8 horas**.

### Rede (Zabbix)
- **96.353 problemas de rede** em 2 anos (cada um com início e recuperação). Só 5 sem recuperação até o corte.
- Tipos: Indisponibilidade do ponto 32.009 (severidade 5, "desastre") · Latência > 100 ms 25.928 · Perda de pacotes
  > 5% 23.999 · Oscilação de link 14.417.
- Duração mediana de **22 minutos**; 10% duram mais de 95 minutos. 60% foram reconhecidos pelo NOC.

### Financeiro (Omie)
- **21.484 títulos.** Na data de corte: 20.347 recebidos, 926 a vencer, **211 atrasados (R$ 2,87 mi)**.
- **42% dos títulos foram pagos com mais de 5 dias de atraso** (atraso mediano de 13 dias entre eles). Atraso é
  comum na carteira, principalmente no setor público, por isso **atraso sozinho não é sinal forte**. Ele pesa
  quando é longo ou quando vem junto com outros sinais (ver seção 6).

### Cancelamentos
- **138 pedidos de 123 clientes:** 80 de **contrato completo** e 58 de **pontos específicos**.
- Por período: 15 (set–dez/2024) · 74 (2025) · 49 (jan–ago/2026).
- **Receita mensal perdida somada: R$ 926,6 mil**, o equivalente a **R$ 11,1 mi por ano**.

| Motivo declarado | Pedidos | Receita mensal perdida |
|---|---|---|
| Encerramento da unidade | 49 | R$ 185 mil |
| **Instabilidade / qualidade do serviço** | **32** | **R$ 257 mil** |
| Preço | 24 | R$ 249 mil |
| Comunicação | 16 | R$ 140 mil |
| Atendimento | 12 | R$ 67 mil |
| Fim de contrato / licitação | 5 | R$ 28 mil |

- **Quem cancela mais:** B2B perdeu **14,9%** dos contratos, contra **5,0%** no B2G. Considerando qualquer pedido,
  as taxas são 17,9% (B2B) e 9,9% (B2G). Por área, Logística (22,9%) e Indústria (22,4%) lideram; Governo (8,4%) e
  Segurança Pública (9,0%) são as menores.
- **Instabilidade é o motivo nº 1 que dá para prevenir** e o que mais custa em receita. No B2B, ela é o motivo de
  21 dos 62 pedidos.

---

## 6. O que descobrimos nos dados

Estes são os achados que sustentam o modelo e dão bons slides.

**1. Cada motivo deixa um rastro diferente nos 90 dias antes do pedido.**

| Motivo | Quedas Zabbix por ponto | Chamados fora do SLA | Chamados repetidos | % faturas com atraso |
|---|---|---|---|---|
| Instabilidade | **8,4** (3x a média) | **4,8** (6x) | **1,3** (8x) | 24% |
| Atendimento | 3,4 | **2,3** (3x) | **0,9** (6x) | 31% |
| Comunicação | **4,5** | **2,1** | 0,2 | 38% |
| Preço | 2,8 | 0,9 | 0,0 | **76%** |
| Encerramento da unidade | 2,9 | 0,8 | 0,1 | 44% |
| *Clientes ativos (comparação)* | *2,7* | *0,8* | *0,15* | *43%* |

Leitura: **quem sai por instabilidade avisa pela rede e pelo suporte; quem sai por preço avisa pelo financeiro.**
Por isso o sistema não dá só uma nota: ele aponta **qual família de sinal** está acesa.

**2. Um terço dos cancelamentos é imprevisível, e tudo bem.** "Encerramento da unidade" (35% dos pedidos) tem
perfil idêntico ao de um cliente normal: a escola fechou, a filial mudou. O próprio enunciado avisa que isso
acontece. Tiramos esses casos do treino para não ensinar ruído ao modelo. **64,5% dos pedidos têm motivo que deixa
sinal.**

**3. Quem cancela um ponto costuma voltar para cancelar tudo.** Dos 58 clientes que pediram cancelamento de
pontos, **15 (26%) depois pediram o cancelamento do contrato inteiro**. Ter um pedido parcial anterior eleva a
chance de novo pedido em 90 dias de **1,2% para 10,1%** (8x). O primeiro pedido parcial é um alarme, não um caso
encerrado.

**4. B2B cancela 3 vezes mais que B2G**, e por motivos mais "evitáveis" (instabilidade). O governo cancela mais
por encerramento de unidade e licitação.

**5. Contrato perto do fim pesa para quem reclama de preço.** Clientes que saíram por preço fizeram o pedido, em
mediana, **16 dias antes do fim da vigência**. É a janela da renegociação.

**6. Tempo de casa não prevê cancelamento.** "Dias desde o cadastro" era a variável nº 1 do nosso primeiro modelo,
mas sozinha quase não separa quem sai de quem fica. Isso foi um alerta de que aquele modelo estava decorando
ruído (seção 17).

---

## 7. Estratégia de análise de dados

**1. "Fotografias" mensais de cada cliente (snapshots).** A cada 30 dias, de dez/2024 a mai/2026 (19 datas),
montamos uma linha por cliente com:
- **o que se sabia naquele dia**, olhando 90 dias para trás: quedas, chamados, atrasos, pontos, faturamento,
  vigência, pedidos anteriores;
- **o que aconteceu depois**: ele pediu cancelamento nos 90 dias seguintes? (é o rótulo).

São **17.114 linhas** para treino, com **235 positivas (1,4%)**, vindas de **74 clientes** distintos.

**2. Nada do futuro entra (anti-vazamento).** Os campos de status atual não são usados no treino; a situação de
cada data é reconstruída. As variações ("piorou em relação ao mês anterior?") só olham para trás.

**3. Validação no tempo, não aleatória.** O modelo treina no passado e é testado em datas posteriores, com uma
folga ("embargo") de 90 dias entre treino e teste, porque o rótulo de cada linha olha 90 dias à frente.

**4. Teste no passado (backtest).** Simulamos o uso real em 10 datas: "se tivéssemos rodado o sistema em 25/05/2026,
quem estaria no topo, e quem de fato pediu cancelamento até agosto?". É a prova mais próxima do mundo real.

**5. Classes desbalanceadas.** Só 1,4% das linhas são positivas. Usamos **pesos maiores para os casos positivos**
(sem gerar dados sintéticos) e avaliamos com métricas próprias para isso: AP e recall no topo da lista, não
acurácia (um modelo que diz "ninguém cancela" acertaria 98,6% e seria inútil).

**6. Uma mudança por vez.** Cada decisão foi testada isoladamente contra a anterior, com intervalo de confiança
por bootstrap, para saber exatamente o que ajudou (seção 9).

**7. Uma bancada de experimentos sem "olhar a prova".** Para escolher o modelo, comparamos mais de 70 configurações
(algoritmos, hiperparâmetros, conjuntos de variáveis, combinações). Toda escolha foi feita nas 6 primeiras datas do
teste no passado (**desenvolvimento**). As 4 últimas (**confirmação**) ficaram reservadas e só foram abertas no
fim, para conferir se a escolha se sustentava. E se sustentou. É o equivalente, em séries no tempo, a separar
treino, validação e teste.

---

## 8. O modelo de IA

**Tipo:** classificação supervisionada em dados tabulares. Para cada cliente e data: "vai pedir cancelamento nos
próximos 90 dias?".

**Algoritmo (v6):** um **ensemble de três modelos que erram diferente**, combinados pela **média dos rankings**:
- **Random Forest** (scikit-learn): 500 árvores independentes, cada uma treinada numa amostra diferente;
- **Extra Trees** (scikit-learn): 500 árvores ainda mais aleatórias (sorteiam também os pontos de corte);
- **Regressão logística** (scikit-learn): modelo linear simples nas 19 variáveis-chave.

Cada modelo ordena os clientes; tiramos a média das posições e **calibramos** o resultado (Platt scaling) para virar
probabilidade.

**Como chegamos nele: o mapa do scikit-learn.** A documentação do scikit-learn tem um mapa, "Choosing the right
estimator", que sugere por onde começar e o que tentar se não der certo. Para o nosso caso (classificação, dados
rotulados, menos de 100 mil amostras), o caminho passa por modelos lineares (Linear SVC), Naive Bayes, kNN, SVC e,
por fim, **Ensemble Classifiers**. Testamos um representante de cada etapa no mesmo teste no passado:

| Etapa do mapa | Resultado (acertos no top 10%, período de desenvolvimento; v5 = 36) |
|---|---|
| Linear SVC / regressão logística | 37–39: empate |
| Naive Bayes | 39: empate, mas com lista de baixa precisão (AP 0,08) |
| kNN | 28–29: pior |
| SVC (kernel RBF) | 28: pior |
| **Ensemble Classifiers: Random Forest / Extra Trees** | **42 / 39: melhores, e melhores também na confirmação** |
| (fora do mapa) gradient boosting do v5, CatBoost, rede neural MLP | 36 / 33 / 27 |

Vale como "ponto de skill" na fala: *não escolhemos o algoritmo por moda; seguimos o mapa oficial do scikit-learn e
medimos cada etapa.*

**Por que as florestas venceram o boosting?** Com só 74 clientes que cancelaram, o gradient boosting (que corrige
exemplo a exemplo) tende a decorar esses poucos casos. A floresta tira a **média de centenas de árvores
independentes**, o que reduz a variância. É o princípio do *bagging*, descrito no guia de Ensembles do scikit-learn.

**Por que não rede neural?** Testamos (MLP do scikit-learn e PyTorch numa versão anterior): com tão poucos casos,
ela decora os dados. Ficou entre os piores.

**Entradas: 56 variáveis em 5 famílias de sinal** (+ 19 variáveis-chave na regressão logística). Saíram as 4 de
cadastro sem relação causal: dias desde o cadastro, UF, faixa de colaboradores e porte.

| Família | Exemplos | Peso no modelo ⟳ |
|---|---|---|
| **Qualidade da rede** (Zabbix) | problemas por ponto, problemas graves, tempo de resolução, variação mês a mês | 26% |
| **Atendimento** (Bitrix24) | chamados por ponto, fora do SLA, repetidos, escalados | 23% |
| **Contrato** | pedidos parciais anteriores, pontos encerrados, dias até o fim da vigência, faturamento por ponto | 22% |
| **Financeiro** (Omie) | dias médios de atraso, % do valor em aberto vencido, % de títulos pagos com atraso | 17% |
| Perfil (cadastro) | segmento, área, tipo de contrato, SLA | 13% |

Variáveis individuais que mais pesam ⟳: problemas de rede por ponto, chamados fora do SLA, % de chamados fora do SLA,
dias até o fim da vigência.

**Saídas por cliente**
- **Probabilidade** calibrada de pedir cancelamento em 90 dias.
- **Score 0–100** = posição no ranking: baixo < 30 (70% dos clientes) · médio 30–60 (20%) · alto 60–80 (7%) ·
  **crítico ≥ 80 (3%)**. Alto e crítico, juntos (top 10%), formam a lista de ação.
- **Motivo principal** e **fatores** explicados.
- **Ação sugerida** e **time responsável**.

**Como a explicação é gerada (explicabilidade com SHAP)**
1. Para cada cliente, um modelo "explicador" (LightGBM, nas mesmas variáveis) calcula quanto **cada variável empurrou
   o risco** dele para cima ou para baixo (valores SHAP).
2. Somamos essas contribuições por **família de sinal**.
3. A família com maior soma vira o **motivo**. "Perfil" nunca vira motivo, porque não há ação para "ser B2B".
4. O texto cita a variável que mais pesou, **só se ela estiver pelo menos 50% pior que a mediana** da carteira
   (assim nunca aparece uma frase contraditória).
5. O motivo leva a uma ação e a um time (seção 12).

---

## 9. Resultados: o modelo funciona?

**Teste no passado em 10 datas (ago/2025 a mai/2026), 111 casos de pedido (cerca de 40 pedidos distintos):**

| Versão | AUC | Pedidos capturados no top 10% | Pedidos no top 50 |
|---|---|---|---|
| v4 (primeira versão) | 0,68 | 44 de 111 (**40%**) | 32 |
| v5 (formulação corrigida) | 0,78 | 54 de 111 (**49%**) | 48 |
| **v6 (final: florestas + logística)** | **0,84** | **69 de 111 (62%)** | **56** |

- **v6 contra v5: +15 pedidos capturados**, com intervalo de confiança de 95% entre **+1 e +27** (bootstrap por
  cliente). Contra a primeira versão: **+25** (IC95% de +9 a +44). A melhora é real, não sorte.
- **Lift de ~6x:** no top 10% do v6, a taxa de pedido é 7,5%, contra 1,2% na carteira.
- **Em dinheiro:** da receita mensal efetivamente perdida em pedidos de cancelamento, **60% estava no top 10% do v6**
  (v5: 39%).
- **Validação interna (treino × teste no tempo):** AUC 0,84; recall de 57% no top 10% (v5: 0,77 e 46%).
- Considerando também os imprevisíveis (encerramento de unidade), o v6 captura **41%** (v5: 31%; v4: 25%).
- **Na confirmação** (as 4 datas reservadas, nunca usadas para escolher): 25 acertos contra 18 do v5.

**O que gerou a melhora (cada mudança testada sozinha):**

| Mudança | Efeito |
|---|---|
| Prever **90 dias** em vez de 30 (é o que o desafio pergunta) | AUC 0,68 → 0,79; recall 40% → 51% |
| Tirar **"Encerramento da unidade"** do treino | mais precisão: AP 0,14 → 0,18; top 50 de 39 para 47 |
| Manter quem **cancelou só pontos** na base | 39 clientes ativos que ficavam sem nota passaram a ter |
| Contar pedidos **em andamento** (não só finalizados) | corrige o rótulo, ex.: cliente 4658 |
| **v6:** trocar boosting por **florestas + logística** e tirar o cadastro | recall 49% → 62%; AUC 0,78 → 0,84 |

**Hipóteses rejeitadas (mostram rigor):**
- **"Menos variáveis é melhor"** (só 19): não melhorou nos boostings.
- **14 variáveis novas** (tendência dos últimos 30 dias, concentração de quedas num único ponto, horas de
  indisponibilidade...): calculadas e testadas, **nenhuma melhorou** o ranking. O sinal já estava nas de 90 dias.
- **Dar mais peso a fotografias recentes** e **mudar a tolerância de atraso** (0, 5 ou 15 dias): sem efeito.
- **kNN, SVC, rede neural e CatBoost**: piores que o v5.

**Exemplo concreto: "se tivéssemos rodado em 25/05/2026"** (posição entre ~930 clientes; o top 10% vai até a 92ª)

| Cliente | O que aconteceu depois | v4 | v5 | **v6** |
|---|---|---|---|---|
| 4658 | cancelou pontos em abril; em 29/07 pediu o contrato inteiro (preço) | não tinha nota | 3º | **2º** |
| 2480 | pediu por instabilidade | 11º | 12º | **4º** |
| 4561 | pediu cancelamento por instabilidade | 244º | 4º | **18º** |
| 6366 | pediu por preço | 52º | 160º | **28º** |
| 3629 | pediu por preço | 7º | 15º | 61º |

Nessa data, o top 10% do v6 continha 6 dos 16 pedidos; o v5 e o v4, 5. Caso a caso, nenhuma versão vence sempre: o
ganho aparece na soma das 10 datas.

**Validação "ao vivo" na data de corte:** 4 clientes ativos já tinham pedido aberto em 31/08/2026. Os **4 estão em
alto ou crítico** (parte disso vem do próprio pedido, que o modelo vê como sinal). Nos dois casos mais claros, o
**motivo apontado bate com o declarado**: 4706 (modelo: rede; cliente: instabilidade) e 6366 (modelo: financeiro;
cliente: preço).

**Seja honesto sobre os limites:**
- Cerca de **4 em cada 10 pedidos ainda escapam** do top 10%: parte não deixa sinal, parte talvez deixe sinais
  fora da base (reunião comercial, troca de gestor).
- **A probabilidade é baixa para a maioria** (média do top 10%: ~7%; o cliente mais arriscado chega a ~59%), porque
  a taxa base é ~1,4%. O que importa é a **ordem da lista**: ela diz onde o time deve gastar o tempo.

---

## 10. O que o sistema diz hoje (31/08/2026)

⟳ Valores do painel com o modelo v6 (depois de importar as previsões no backend); confira antes de apresentar.

- **920 clientes ativos** pontuados.
- **92 em risco** (top 10%): **28 críticos** e **64 altos**.
- **Receita mensal em risco: R$ 1,02 mi** (9,5% da carteira de R$ 10,68 mi/mês).
- **Perda esperada em 12 meses: R$ 1,5 mi** (soma de probabilidade × receita anual de todos os clientes). No v5 era
  R$ 2,9 mi: não porque o risco caiu, mas porque a calibração do v6 é mais realista (seção 9).
- **4 clientes** já com pedido aberto, todos em alto ou crítico.
- B2B: 58 clientes em risco (R$ 554 mil/mês); B2G: 34 (R$ 463 mil/mês).

**Por que estão em risco (alto + crítico):**

| Motivo | Clientes | Receita mensal | Time |
|---|---|---|---|
| Atendimento | 35 | R$ 429 mil | Suporte |
| Qualidade da rede | 22 | R$ 252 mil | Suporte / NOC |
| Financeiro | 21 | R$ 196 mil | Financeiro + Comercial |
| Contrato | 13 | R$ 129 mil | Comercial |
| Sem sinal operacional forte | 1 | R$ 10 mil | Comercial |

Mensagem: **Suporte e NOC têm nas mãos dois terços da receita em risco** (Atendimento + Rede: R$ 681 mil de
R$ 1,02 mi por mês).

---

## 11. Clientes para a demonstração

| Cliente | História |
|---|---|
| **1282, Parque Eólico Ventos Azul** (B2B, Energia, João Câmara/RN): crítico, score 100 | 8,2 problemas de rede por ponto em 90 dias (mediana 2,9) e 3 chamados fora do SLA. **Já cancelou um ponto em maio por instabilidade**, e o faturamento caiu de R$ 20,6 mil para R$ 16,1 mil por mês. As quedas continuaram. Ação: Suporte/NOC faz diagnóstico proativo e liga com plano de correção. **Melhor história da demo.** |
| **4706, Secretaria de Educação Lagoa Firme** (B2G, Natal/RN): crítico, R$ 28,4 mil/mês | 14,4 problemas por ponto e 9 chamados fora do SLA. **Abriu pedido de cancelamento em 26/08 por instabilidade**, exatamente o motivo que o sistema aponta. É o cliente de maior perda esperada. Mostra a virada de "prevenir" para "reverter". |
| **2967, Logística Aurora Mansa** (B2B, Parnamirim/RN): crítico | 15,7 problemas por ponto (5x a mediana) e 6 chamados fora do SLA. Caso "óbvio" que ninguém estava cruzando. |
| **6489, Subestação Ventos Clara** (B2B, Energia, João Pessoa/PB): crítico | 99 dias médios de atraso. A ação vai para **Financeiro + Comercial**, mostrando que o sistema não manda tudo para o Suporte. |

---

## 12. Ações sugeridas por motivo

| Motivo | Time | Ação sugerida |
|---|---|---|
| Qualidade da rede | Suporte / NOC | Diagnóstico proativo nos pontos com mais quedas, abrir chamado preventivo e ligar para o cliente com plano de correção e prazo |
| Atendimento | Suporte | Revisar chamados fora do SLA e repetidos, nomear um responsável único pela conta, retorno ao cliente em até 48 h |
| Financeiro | Financeiro + Comercial | Cobrança amigável com proposta de renegociação; verificar se o atraso esconde insatisfação com preço |
| Contrato | Comercial | Reunião de relacionamento: entender a redução de pontos ou antecipar a renovação com proposta de ajuste |
| Sem sinal forte | Comercial | Ligação de relacionamento para ouvir o cliente |

As regras ficam num arquivo de configuração (`ia/scripts/explicacoes.py`): o time de negócio pode mudar textos e
ações sem retreinar o modelo.

A ação é um **ponto de partida**, não uma ordem: o formulário de tratativa já vem com ela preenchida e a pessoa do
time ajusta antes de salvar. Ela é a mesma para todos os clientes do mesmo motivo; o que muda por cliente são as
frases com os números dele. Evolução natural: ações por sinal específico (ex.: muitas horas fora do ar → visita
técnica; muitas quedas curtas → troca de equipamento) e medir qual ação retém mais.

---

## 13. O produto e o roteiro da demo

**Apresentação:** `https://canudo-rho.vercel.app/apresentacao/1`, com 19 slides (~10 minutos) e a demo integrada (botão "Voltar à apresentação").
Teclas: setas, F (tela cheia), N (notas), G (visão geral). PDF: `/apresentacao?imprimir=1` → Ctrl+P.

**Telas atuais (tema escuro), em `https://canudo-rho.vercel.app`:**
- **Visão geral** (página inicial): receita em risco, clientes em risco, perda esperada, pedidos já abertos, motivos,
  times e os 5 clientes com maior perda esperada.
- **Clientes:** os mesmos números, gráficos por motivo e por time (clicáveis, viram filtro), filtros por nível, busca
  por **nome, município ou ID**, ordenação (risco, perda esperada ou receita) e **paginação de 50 em 50**. Os filtros
  ficam no endereço: abrir um cliente e clicar em "← Voltar aos clientes" traz a lista exatamente como estava.
- **Cliente 360:** nota e probabilidade, motivo e frases com os números do cliente, ação + time, **tratativas**
  (registrar o que foi feito), gráficos de 24 meses (quedas, chamados fora do SLA, títulos atrasados) com uma linha
  tracejada no mês de cada **pedido de cancelamento**, linha do tempo unificada (Bitrix24, Zabbix, Omie, pedidos) e
  dados do contrato.
- **Times:** uma coluna por time (Suporte / NOC, Suporte, Financeiro + Comercial, Comercial) com os clientes em alto
  ou crítico e o botão **"Registrar ação"**. Por padrão, **pendentes primeiro** (sem tratativa) e, dentro de cada
  grupo, do maior para o menor em receita mensal: ao registrar a ação do cartão do topo, ele desce para o fim. Cada
  coluna tem um seletor ("Pendentes primeiro" ou "Com tratativa primeiro") e mostra quantos ainda estão pendentes.
  Depois de registrar, o cartão mostra "Tratativa: Aberta / Em andamento / Concluída".
- **Tratativas na página do cliente:** registrar, **editar** (mudar status, responsável, ação, observação) e
  **apagar** (com confirmação).
- **Como funciona:** o caminho do sinal à ação, a validação v4 → v5 → v6 (com o que é "top 10%" e AUC em palavras
  simples), os limites e a LGPD.

**Tratativas, onde ficam guardadas:** cada tratativa vai para a API e também fica salva no navegador de quem
registrou, então não some ao recarregar. Para ficarem guardadas para todo mundo (qualquer navegador), basta ligar um
banco Redis gratuito ao back na Vercel (passo a passo em `DEPLOY.md`); sem ele, a API guarda só na memória, que a
Vercel descarta de tempos em tempos. Em produção, a tratativa viraria uma tarefa no Bitrix24 (`tasks.task.add`).

**Roteiro sugerido (2–3 minutos de demo):**
1. **Clientes:** "R$ 1 milhão por mês está em risco. São 92 clientes, e já sabemos por quê e quem deve agir."
2. Clicar em **"Qualidade da rede"** → a lista filtra.
3. Abrir o **cliente 1282**: as quedas no gráfico, a linha de "pedido de cancelamento" em maio (ele já cancelou um
   ponto), o faturamento caindo, a ação para o NOC. Clicar em **"Registrar tratativa"** e salvar.
4. **"← Voltar aos clientes"**: o filtro continua lá. Abrir o **4706**: "ele já pediu cancelamento, pelo motivo que
   o sistema apontou".
5. **Times:** "cada time abre o dia com a sua fila: primeiro quem ainda não foi atendido, do que mais fatura para o
   que menos fatura". Registrar a ação do cartão do topo e mostrar que ele desce para o fim.
6. Voltar à apresentação pelo botão.

**Plano B:** versão com dados de exemplo (`VITE_USE_MOCK=true`) aberta numa aba, caso a internet ou a API falhem.

---

## 14. Arquitetura e stack

```
  Bitrix24 · Omie · Zabbix                 (hoje: planilhas exportadas, mesmo formato)
            │
            ▼
  ia/  Python ─ snapshots → treino → backtest → previsoes_atuais.csv
            │                                        │
            ▼                                        ▼
  backend/  importar_dados.py  ──►  app/data/*.json  ──►  FastAPI  /api/...
                                                            │  (Vercel, Python 3.12)
                                                            ▼
  frontend/  React + Vite + Tailwind  ──►  Painel e Cliente 360   (Vercel)
```

**Três projetos independentes**, ligados por contratos (um CSV e uma API REST documentada):

| Camada | Tecnologias |
|---|---|
| Ciência de dados (`ia/`) | Python, pandas, NumPy, **scikit-learn 1.9 (Random Forest, Extra Trees, regressão logística, calibração, métricas)**, LightGBM 4.7 (explicador SHAP), XGBoost 3.4 e CatBoost (comparação), joblib |
| API (`backend/`) | FastAPI, Pydantic 2, documentação OpenAPI automática em `/api/docs`, pytest (7 testes) |
| Interface (`frontend/`) | React 19, Vite 8, Tailwind CSS 4, React Router 7; modo mock para funcionar sem a API |
| Hospedagem | Vercel (função Python para a API, site estático para o front), deploy a cada `git push` |
| Versionamento | Git + GitHub |

**Rotas da API:** `/api/resumo`, `/api/clientes` (filtros por nível, motivo, time, segmento, busca; ordenação),
`/api/clientes/{id}`, `/api/clientes/{id}/historico` (24 meses), `/api/clientes/{id}/eventos`, `/api/meta`,
`/api/health`.

---

## 15. Integração com Bitrix24, Omie e Zabbix

Critério de sucesso do desafio: viabilidade de integração. Argumentos:

1. **Os dados já estão no formato real dos três sistemas.** O que fizemos com as planilhas é o mesmo que faremos
   com as APIs.
2. **A API foi desenhada para isso:** as rotas não sabem de onde vêm os dados (camada `app/fontes/`). Trocar
   "planilhas" por "APIs reais" é implementar um módulo, sem mudar telas nem rotas.
3. **Endpoints que serão usados** (APIs públicas dos sistemas):

   | Sistema | Endpoint | Para quê |
   |---|---|---|
   | Bitrix24 (REST, webhook) | `crm.company.list` | cadastro de clientes |
   | | `crm.item.list` | SPAs: pontos, faturamento, cancelamentos |
   | | `crm.deal.list` | pipeline de chamados de suporte |
   | | `tasks.task.add` (futuro) | **criar a tarefa da ação sugerida para o time** |
   | Omie (API JSON) | `ListarClientes`, `ListarContasReceber` | cadastro financeiro e títulos (ligação por CNPJ) |
   | Zabbix (JSON-RPC) | `event.get` | problemas e recuperações por ponto (tag = etiqueta do ponto) |

4. **Arquitetura de produção proposta:** um job agendado sincroniza os três sistemas num banco (ex.: Postgres) a
   cada hora; o modelo roda semanalmente e grava as previsões; a API lê do banco. Webhooks do Bitrix (novo chamado,
   novo pedido) podem disparar alertas imediatos.
5. **Fechar o ciclo:** registrar a ação tomada e medir quem não cancelou depois. Assim se mede o impacto real e o
   modelo melhora com o tempo.

---

## 16. LGPD, ética e limitações

- **Só dados fictícios**, como exige o regulamento.
- **Minimização de dados:** a API não expõe CNPJ, nome, e-mail ou telefone de solicitantes, nomes de atendentes nem
  endereços. O sistema já nasce no padrão que o uso real exigiria.
- **Uso responsável:** o motivo é uma **hipótese para o time investigar**, não um diagnóstico; a decisão é sempre
  humana. O objetivo é **atender melhor** quem está insatisfeito, não pressionar o cliente.
- **Cuidado com vieses:** B2B tem taxa maior, então o perfil pesa. Por isso o motivo nunca é "perfil", e sim um
  sinal operacional acionável.
- **Limitações:** poucos eventos (74 clientes com pedido no treino); cancelamentos sem sinal (encerramento de
  unidade); probabilidades baixas por natureza. Ver seção 9.

---

## 17. Processo criativo

1. **Entender o problema:** leitura do desafio, do dicionário de dados e das armadilhas da base (datas, pares do
   Zabbix, CNPJ).
2. **Exploração:** cruzamento das 8 tabelas por cliente; comparação dos sinais de quem cancelou com os dos clientes
   ativos.
3. **Primeiros modelos (v1–v4):** regressão logística, random forest, uma rede em PyTorch e uma bateria de
   gradient boostings (CatBoost, LightGBM, XGBoost, ExtraTrees, Balanced RF...). Aprendizado: os modelos variavam
   pouco entre si; o problema estava **na formulação** (prever 30 dias, rótulo com ruído), não no algoritmo.
4. **Análise por motivo:** a tabela da seção 6 mostrou que um terço dos cancelamentos não tem sinal e que cada
   motivo tem uma assinatura própria. Daí vieram o modelo por famílias de sinal e as ações por motivo.
5. **v5:** horizonte de 90 dias, limpeza do rótulo, clientes com cancelamento parcial mantidos, variáveis novas
   (chamados repetidos, vigência, pedidos anteriores), explicação por família. Cada mudança medida isoladamente.
6. **v6, a bancada:** com a formulação certa, voltamos a testar algoritmos, desta vez com método. Seguimos o mapa
   "Choosing the right estimator" do scikit-learn etapa por etapa (linear → Naive Bayes → kNN → SVC → ensembles),
   ajustamos hiperparâmetros e combinações, num protocolo que separa um período de desenvolvimento de um período de
   confirmação. As florestas (bagging) venceram o boosting: com poucos casos, a média de muitas árvores independentes
   erra menos. Resultado: 49% → 62% dos pedidos no top 10%.
7. **Produto:** API e painel pensados para três perguntas (quem, por quê, o que fazer) e para quem age (os times).
8. **O que deixamos de fora conscientemente:** variáveis que não melhoraram o modelo (14 testadas), algoritmos piores
   que o v5 e qualquer escolha feita olhando o período de confirmação (risco de decorar ~40 pedidos).

---

## 18. Benchmarks e referências

**Mercado (o que já existe):**
- **Customer health score** é a prática consagrada de Customer Success: um número (geralmente 0–100, ou
  verde/amarelo/vermelho) que combina uso, suporte, relacionamento e cobrança para antecipar renovação ou churn.
  Plataformas como **Gainsight**, ChurnZero e Totango vendem isso. Nosso diferencial: o score é **aprendido dos
  dados** (não com pesos definidos à mão) e já vem **com motivo e ação**.
  Referência: Gainsight, *Customer Health Score Explained* (gainsight.com/guides/customer-health-scores).
- **Por que reter vale a pena:** os estudos de Frederick Reichheld (Bain & Company) são a referência clássica.
  **Aumentar a retenção em 5% eleva o lucro de 25% a 95%, conforme o setor.** No artigo original, reduzir em 5% a
  perda de clientes aumentou o lucro em 85% numa rede bancária, 50% numa corretora de seguros e 30% numa rede de
  serviços automotivos. Referências: Reichheld, F.; Sasser, W. E. *Zero Defections: Quality Comes to Services*.
  Harvard Business Review, 1990; Reichheld, F. *The Loyalty Effect*. Harvard Business School Press, 1996.

**Técnicas usadas:**
- Ke, G. et al. *LightGBM: A Highly Efficient Gradient Boosting Decision Tree*. NeurIPS, 2017.
- Chen, T.; Guestrin, C. *XGBoost: A Scalable Tree Boosting System*. KDD, 2016.
- Pedregosa, F. et al. *Scikit-learn: Machine Learning in Python*. JMLR, 2011.
- scikit-learn. *Choosing the right estimator* (mapa de estimadores), documentação 1.10:
  https://scikit-learn.org/stable/machine_learning_map.html. Guias: *Ensembles* (Random Forests e Extremely
  Randomized Trees) e *Probability calibration*.
- Breiman, L. *Random Forests*. Machine Learning, 2001.
- Geurts, P.; Ernst, D.; Wehenkel, L. *Extremely randomized trees*. Machine Learning, 2006.
- Niculescu-Mizil, A.; Caruana, R. *Predicting Good Probabilities with Supervised Learning*. ICML, 2005.
- Lundberg, S.; Lee, S.-I. *A Unified Approach to Interpreting Model Predictions* (SHAP). NeurIPS, 2017.
- Platt, J. *Probabilistic Outputs for Support Vector Machines* (calibração de Platt), 1999.
- López de Prado, M. *Advances in Financial Machine Learning*. Wiley, 2018 (validação temporal com purga e
  embargo).

**Ferramentas:** FastAPI, React, Vite, Tailwind CSS, Vercel. Documentação pública de Bitrix24 REST API, Omie API
e Zabbix API (para o plano de integração).

**Fontes externas de dados:** nenhuma no modelo. Uma ideia futura: coordenadas do IBGE para um mapa por município.

---

## 19. Impacto e próximos passos

**Ordem de grandeza do impacto (fale como estimativa, não como promessa):**
- O histórico mostra **R$ 11,1 mi por ano** de receita perdida em cancelamentos (R$ 926,6 mil/mês somados). Cerca
  de **dois terços** têm motivo que deixa sinal.
- Hoje, **R$ 1,02 mi/mês** estão em clientes de risco alto ou crítico ⟳. A perda esperada calibrada (probabilidade ×
  receita) é de **R$ 1,5 mi em 12 meses**.
- No teste no passado, o top 10% do v6 concentrava **60% da receita** que de fato foi perdida em pedidos.
- Se a ação preventiva reverter **1 em cada 5** dos casos que o sistema antecipa (premissa a validar com o grupo),
  a economia chega a centenas de milhares de reais por ano. Mostre a conta com a premissa explícita.
- Também há ganho operacional: o Suporte passa a atender **antes** da reclamação virar pedido.

**Próximos passos (roadmap):**
1. Registrar a ação tomada por cliente e medir a retenção (fechar o ciclo).
2. Integração real: sincronização com Bitrix24, Omie e Zabbix; criar tarefas no Bitrix24 automaticamente.
3. Alertas de "quem piorou este mês".
4. Modelo: retreinar todo mês; com mais histórico, testar modelos por motivo e ler o texto livre dos pedidos e
   chamados (ver `ia/MODELO.md`, seção 8).
5. Pedir ao grupo para criar os campos `[Sugerido]` no Bitrix24 (categoria do motivo, valor impactado).

---

## 20. Perguntas prováveis da banca

**"Qual a acurácia do modelo?"**
Acurácia não é a métrica certa: 98,6% dos clientes não cancelam, então "ninguém cancela" teria 98,6% de acurácia e
não serviria para nada. Medimos o que importa para o time: **dos pedidos que aconteceram, quantos estavam no topo
da nossa lista**. No top 10%, foram 62%, com ~6x mais concentração que o acaso. AUC de 0,84.

**"Por que 62% e não 100%? E os outros?"**
Um terço dos cancelamentos é por encerramento de unidade, que não deixa sinal nos dados. O restante inclui fatores
que a base não registra (relação comercial, decisões políticas no setor público). O sistema não substitui o
Comercial; ele diz onde olhar primeiro.

**"Como sabem que não é sorte?"**
Teste no passado em 10 datas, treinando só com dados anteriores a cada data, mais intervalo de confiança por
bootstrap por cliente: +15 pedidos capturados em relação à versão anterior (IC95% de +1 a +27) e +25 em relação à
primeira (IC95% de +9 a +44). E as escolhas foram feitas num período e confirmadas em outro, que ficou guardado.

**"O modelo é uma caixa-preta?"**
Não. Cada nota vem com motivo e números do próprio cliente comparados com a mediana, calculados com SHAP. E as
regras de ação são editáveis pelo negócio.

**"Por que não usaram deep learning / LLM?"**
Dados tabulares com poucos eventos. Seguimos o mapa de estimadores do scikit-learn e testamos de modelos lineares
a ensembles, incluindo uma rede neural (MLP) e, numa versão anterior, PyTorch: a rede ficou entre os piores, porque
decora os 74 casos. Venceram as florestas (Random Forest e Extra Trees). LLMs poderiam ajudar no futuro a ler o
**texto livre** do motivo de cancelamento e dos chamados.

**"Por que florestas e não o XGBoost / boosting, que costuma ganhar competições?"**
Com poucos casos positivos, o boosting corrige exemplo a exemplo e decora; a floresta tira a média de centenas de
árvores independentes (bagging) e reduz a variância. Medimos os dois no mesmo protocolo: florestas com AUC de 0,85 a
0,88 no período de confirmação, contra 0,78 do boosting.

**"Como integrar com os sistemas reais?"**
Seção 15: os dados já estão no formato deles, a API tem uma camada de fontes plugável e listamos os endpoints
(`crm.company.list`, `ListarContasReceber`, `event.get`...).

**"E a LGPD?"**
Dados fictícios; a API não expõe dados pessoais de contato nem CNPJ; a decisão é humana; o uso é para melhorar o
atendimento.

**"Quanto custa rodar?"**
Hoje roda no plano gratuito da Vercel. O modelo treina e gera as previsões em cerca de 1–2 minutos num notebook comum.

**"O que acontece com o cliente que já pediu cancelamento?"**
Ele aparece com o selo "pedido aberto": a ação muda de prevenir para reverter. Os 4 casos atuais estão em alto ou
crítico.

**"Por que 90 dias?"**
É o horizonte pedido no desafio e dá tempo de agir. Prever 30 dias capturava menos pedidos (40% contra 51% no
teste isolado).

**"O que é o 'top 10%' e o AUC 0,84?"**
Top 10%: ordenamos os clientes pela nota e pegamos os 10% de cima (a lista de ação, ~92 clientes). Num teste no
passado, 62 de cada 100 pedidos de cancelamento que aconteceram estavam nessa lista. AUC: sorteando um cliente que
pediu cancelamento e um que ficou, é a chance de o modelo dar nota maior para o que pediu. 0,5 é chute; 1,0 seria
perfeito; 0,84 é bom para um problema em que um terço dos casos não deixa sinal.

**"As ações sugeridas são fixas?"**
Há uma ação padrão por motivo (rede, atendimento, financeiro, contrato), escrita como regra de negócio em
`ia/scripts/explicacoes.py`: o time muda o texto sem retreinar o modelo. O que muda por cliente são o motivo e as
frases com os números dele. Não é uma ordem: é um ponto de partida. A pessoa do time ajusta a ação ao registrar a
tratativa (o formulário já vem preenchido e é editável). Próximo passo natural: ações mais específicas por sinal
(ex.: rede com muitas horas fora do ar → visita técnica; rede com muitas quedas curtas → troca de equipamento) e
medir qual ação retém mais.

**"Quem valida o motivo e a ação?"**
O time do Grupo Interjato que atende o cliente: Suporte, NOC, Financeiro ou Comercial. O sistema sugere; a decisão é
humana.

**"O que é SHAP?"**
Um método que, para cada cliente, mede quanto cada sinal empurrou a nota dele para cima ou para baixo (Lundberg e
Lee, 2017). Somamos esses pesos por grupo de sinais (rede, atendimento, financeiro, contrato, perfil); o grupo que
mais pesou vira o motivo.

**"A tratativa registrada fica guardada?"**
Sim: vai para a API e fica salva no navegador. Com o banco Redis ligado no back (gratuito na Vercel), fica guardada
para todos. Em produção, viraria uma tarefa no Bitrix24.

**"O score é a probabilidade?"**
Não. O score é a **posição no ranking** (0–100), e a probabilidade é mostrada à parte. Como a taxa base é ~1,4%,
quase todos os críticos têm probabilidade abaixo de 50% (o top 10% tem média de ~7%, e o nº 1 chega a ~59%); o que
importa é que eles concentram o risco. A probabilidade é calibrada: a média prevista (1,24%) bate com a real (1,37%).

---

## 21. Sugestão de roteiro de slides

A apresentação é do **protótipo** (não é um pitch de investimento): mostrar o problema, como o Canudo resolve, a
prova de que funciona e o produto rodando. **19 slides, ~10 minutos.** Tempos e falas estão nas notas de cada slide
(tecla **N**); tecla **G** mostra todos.

| # | Slide | Tempo | Ideia central |
|---|---|---|---|
| 1 | Capa | 20 s | Canudo: cada letra é uma fonte de sinal (Cruzamento de Atendimento, Notas, Uptime, Débitos e Ocorrências) |
| 2 | O problema | 40 s | O pedido chega quando a decisão já foi tomada; os sinais estão espalhados |
| 3 | O custo | 30 s | R$ 11,1 mi/ano perdidos; instabilidade é o motivo evitável que mais custa |
| 4 | Nossa solução | 30 s | Quem, por quê, o que fazer, quem faz; 90 dias à frente |
| 5 | Os dados | 30 s | Bitrix24, Omie e Zabbix; 8 tabelas; armadilhas tratadas |
| 6 | Sinais por motivo | 30 s | Cada motivo deixa um rastro diferente antes do pedido |
| 7 | Três achados | 30 s | 1/3 imprevisível; pedido parcial vira total (8x); B2B cancela 3x mais |
| 8 | Como a IA funciona | 45 s | Fotografias mensais, 3 modelos votando, motivo por grupo de sinais |
| 9 | Como escolhemos o algoritmo | 30 s | Mapa do scikit-learn (imagem e link), cada etapa testada; florestas venceram |
| 10 | Resultados | 45 s | 40% → 49% → 62% dos pedidos no top 10%; +15 com IC; 60% da receita perdida |
| 11 | Hoje | 30 s | R$ 1 mi/mês, 92 clientes; os 4 pedidos abertos estão em alto/crítico |
| 12 | Do risco à ação | 20 s | Cada motivo vira ação e time; o time ajusta e registra |
| 13 | Demonstração | 2–3 min | Ver o roteiro da seção 13 |
| 14 | Arquitetura e integração | 30 s | Três projetos; pronto para trocar planilhas por APIs reais |
| 15 | LGPD, ética e limites | 20 s | Dados fictícios, decisão humana |
| 16 | Processo criativo | 30 s | Primeiro a pergunta certa, depois o algoritmo certo (exigido) |
| 17 | Impacto e próximos passos | 20 s | Estimativa com premissa explícita; medir retenção |
| 18 | Benchmarks e referências | 15 s | Health score tradicional × o nosso (exigido) |
| 19 | Obrigado | — | Site e repositório na tela; abrir para perguntas |

**Se o tempo apertar (~6 min):** pule 3, 7, 14, 15 e 16 (o processo criativo continua no PDF entregue). Saíram da
versão anterior: "Por que Canudo?" (a sigla foi para a capa), "Exemplo 25/05" (a prova dos pedidos abertos foi para
o slide "Hoje"; o exemplo completo segue na seção 9) e o apêndice "o que mudou no modelo" (seção 9).

Pelo regulamento, os slides precisam mostrar **processo criativo, benchmarks e referências**: seções 17 e 18.

---

## 22. Glossário

| Termo | Significado simples |
|---|---|
| **Churn** | cancelamento / perda de clientes |
| **Snapshot** | "fotografia" de um cliente numa data: o que se sabia até ali |
| **Rótulo** | a resposta que o modelo aprende ("pediu cancelamento nos 90 dias seguintes?") |
| **Vazamento (leakage)** | usar, sem querer, informação do futuro no treino. Deixa o modelo bom no teste e ruim na vida real |
| **Embargo** | folga entre o período de treino e o de teste, para evitar vazamento |
| **Backtest** | simular o uso do modelo em datas passadas e conferir o que aconteceu depois |
| **Gradient boosting** | técnica que soma muitas árvores de decisão pequenas, cada uma corrigindo a anterior |
| **Ensemble** | combinação de vários modelos (aqui, média dos rankings de três) |
| **Random Forest** | centenas de árvores de decisão, cada uma treinada numa amostra diferente dos dados; a resposta é a média delas (bagging) |
| **Extra Trees** | como a Random Forest, mas sorteando também os pontos de corte das árvores: ainda menos variância |
| **Bagging × boosting** | bagging: muitos modelos independentes em média (reduz variância); boosting: modelos em sequência, cada um corrigindo o anterior (reduz viés, mas pode decorar) |
| **Calibração (Platt)** | ajuste para que "20% de chance" signifique de fato ~20% |
| **SHAP** | método que diz quanto cada variável contribuiu para a nota de um cliente específico |
| **AUC** | chance de o modelo dar nota maior a um cliente que cancela do que a um que não cancela (0,5 = acaso; 1 = perfeito) |
| **AP (average precision)** | qualidade da lista ordenada para casos raros; o acaso vale a taxa base (~0,012) |
| **Recall no top 10%** | dos pedidos que aconteceram, quantos estavam entre os 10% de maior nota |
| **Lift** | quantas vezes o topo da lista concentra mais casos que a média |
| **Perda esperada** | probabilidade × receita anual do cliente |
| **SLA** | prazo contratado de atendimento |
| **NOC / NOI** | centro de operações de rede / equipe de campo |
| **B2B / B2G** | clientes empresas privadas / governo |
| **Ponto** | uma instalação do cliente (escola, loja, subestação...) |
