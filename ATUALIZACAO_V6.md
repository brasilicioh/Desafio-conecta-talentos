# Atualização do modelo para o v6: o que fazer para chegar ao site

O modelo de IA mudou de **v5 para v6** (detalhes em [`ia/MODELO.md`](ia/MODELO.md)). Resumo:

| Teste no passado (10 datas) | v5 | **v6** |
|---|---|---|
| Pedidos capturados no top 10% | 49% (54 de 111) | **62% (69 de 111)** |
| AUC | 0,78 | **0,84** |
| Pedidos no top 50 | 48 | **56** |
| Receita perdida que estava no top 10% | 39% | **60%** |

**v6 contra v5: +15 acertos, IC95% de +1 a +27.** O v6 é um ensemble por média de rankings de Random Forest + Extra
Trees + regressão logística, escolhido seguindo o mapa de estimadores do scikit-learn.

**Já está pronto em `ia/`:** código, modelo treinado (`ia/saidas/treino_v6/`), previsões novas
(`ia/dados/processados/previsoes_atuais.csv`), backtest e documentação. Falta levar ao backend e ao front.

---

## Passo 1: (opcional) rodar o modelo você mesmo

```bash
pip install -r ia/requirements.txt
python ia/scripts/preparacao/preparar_snapshots.py      # ~40 s
python ia/scripts/treinar_e_gerar_previsoes.py          # ~1–2 min; gera ia/dados/processados/previsoes_atuais.csv
python ia/scripts/avaliar_backtest.py                   # opcional, ~10 min; confere os números da tabela acima
```

O resultado é reprodutível: com Python 3.13, scikit-learn 1.9.1 e pandas 3.0, o CSV gerado sai idêntico ao commitado.
Com versões mais antigas (testado: Python 3.10, scikit-learn 1.7.2), as florestas saem um pouco diferentes: os mesmos 92
clientes em alto/crítico, os mesmos motivos e a mesma demonstração, e só 22 trocas entre baixo e médio. Qualquer um dos
dois serve para o backend. **Não precisa rodar nada:** o CSV commitado já é o do v6.

## Passo 2: levar as previsões para o backend

```bash
cd backend
pip install -r requirements-dev.txt
python scripts/importar_dados.py      # lê ../ia/dados/processados/previsoes_atuais.csv
pytest                                # 7 testes devem passar
```

Faça commit de `backend/app/data/` e push. A Vercel republica a API. O contrato do CSV não mudou, então nenhum código
do backend precisa mudar.

**Números esperados em `/api/resumo` depois da importação:** 920 clientes; níveis crítico 28 · alto 64 · médio 185 ·
baixo 643; receita em risco R$ 1.016.844/mês; perda esperada R$ 1.531.470/ano; 4 pedidos em andamento.

## Passo 3: atualizar os mocks e os slides do front

```bash
# com a API do passo 2 rodando (uvicorn app.main:app --port 8000)
cd frontend && npm run mocks
```

Depois, atualize `frontend/src/apresentacao/dados.js` (regras na seção 7 de `frontend/APRESENTACAO_NO_SITE.md`):

| Export | Valor novo (v6) |
|---|---|
| `MODELO.algoritmos` | `['Random Forest', 'Extra Trees', 'Regressão logística']` |
| `MODELO.variaveis` | `56` (+ 19 na regressão logística) |
| `MODELO.linhasTreino`, `positivos`, `clientesComPedido`, `datas` | sem mudança: `'17.114'`, `235`, `74`, `19` |
| `MODELO.familias` | Qualidade da rede 26 · Atendimento 23 · Contrato 22 · Financeiro 17 · Perfil (cadastro) 13 |
| `RESULTADOS.v4` | sem mudança: `{ auc: '0,68', recall: 40, top50: 32, acertos: 44 }` |
| `RESULTADOS.v5` | sem mudança: `{ auc: '0,78', recall: 49, top50: 48, acertos: 54 }` |
| `RESULTADOS.v6` (novo) | `{ auc: '0,84', recall: 62, top50: 56, acertos: 69 }` |
| `RESULTADOS.ganho` / `ic` | `'+15'` / `'+1 a +27'` (v6 contra v5). Contra o v4: `'+25'` / `'+9 a +44'` |
| `RESULTADOS.lift` | `'~6x'` |
| `RESULTADOS.logistica` | remover (a logística agora faz parte do v6) |
| `RESULTADOS.mudancas` | acrescentar `{ mudanca: 'Florestas + logística, sem cadastro (v6)', efeito: 'recall 49% → 62% · AUC 0,78 → 0,84' }` |
| `RESULTADOS.exemplo` | incluir a coluna v6: 4658 → 2º · 2480 → 4º · 4561 → 18º · 6366 → 28º · 3629 → 61º (arquivo `ia/saidas/treino_v6/backtest_2026-05-25_exemplo.csv`) |
| `RESULTADOS.receitaTop10` (novo) | `{ v5: '39%', v6: '60%' }` |
| `HOJE` (reserva) | `receita_em_risco: 1016844`, `receita_mensal_total: 10678883`, `perda_esperada_anual: 1531470`, `por_nivel: { 'crítico': 28, alto: 64, 'médio': 185, baixo: 643 }`, `pedidos_em_andamento: 4`, `por_motivo`: Atendimento 35 / 429177 · Qualidade da rede 22 / 252045 · Financeiro 21 / 196128 · Contrato 13 / 129127 · Sem sinal operacional forte 1 / 10366 |
| `VALIDACAO`, `DEMO`, `EXEMPLO_FRASE`, `ACHADOS` | sem mudança (conferido: os 4 pedidos abertos seguem em alto/crítico; 1282, 4706, 2967 e 6489 seguem críticos) |
| `PROCESSO` | acrescentar `{ etapa: 'v6', texto: 'Mapa do scikit-learn etapa por etapa; florestas venceram o boosting; 49% → 62%' }` |
| `REFERENCIAS` | acrescentar: scikit-learn, *Choosing the right estimator* (mapa); Breiman, *Random Forests* (2001); Geurts et al., *Extremely randomized trees* (2006) |

**Ajustes sugeridos nos slides** (`slides.jsx`):
- **"Funciona?" (resultados):** comparar v5 → v6 (ou v4 → v5 → v6) com os novos números; o cartão "Não é sorte" passa
  a dizer +15 (IC95% +1 a +27); incluir "60% da receita perdida estava no top 10%".
- **"Como a IA funciona":** etapa "Modelo" → "Ensemble Random Forest + Extra Trees + logística (média de rankings),
  calibrado". O cartão "Por que não deep learning?" pode virar "Por que florestas?" (bagging × boosting com poucos casos).
- **Slide novo (recomendado, logo depois de "Como a IA funciona"): "Como escolhemos o algoritmo"**, com o caminho do
  mapa do scikit-learn e o resultado de cada etapa (tabela em `APRESENTACAO.md`, seção 8). É o "ponto de skill":
  mostra método, não moda.
- **"Exemplo 25/05":** acrescentar a coluna v6.

### Prompt pronto para uma IA fazer o passo 3

> O modelo de IA do projeto foi atualizado para o v6. Leia `ATUALIZACAO_V6.md` (raiz), `frontend/APRESENTACAO_NO_SITE.md`
> (seções 1 e 7) e `frontend/src/apresentacao/dados.js` e `slides.jsx`. Atualize `dados.js` com a tabela "Valor
> novo (v6)" do `ATUALIZACAO_V6.md`. Depois, aplique os "Ajustes sugeridos nos slides", incluindo o slide novo "Como
> escolhemos o algoritmo" (conteúdo em `APRESENTACAO.md`, seção 8, tabela do mapa do scikit-learn). Mantenha a regra:
> nenhum número escrito direto em `slides.jsx`, todos em `dados.js`. Respeite a identidade visual (seção 2 do
> `APRESENTACAO_NO_SITE.md`) e o modo `?imprimir=1`. Rode `npm run build` e liste o que mudou.

## Passo 4: conferir

- `/apresentacao/13` ("Hoje") mostra R$ 1,0 mi e 92 clientes (dados ao vivo da API).
- O painel mostra os 4 clientes da demo como críticos.
- Gere o PDF de novo (`/apresentacao?imprimir=1`).
