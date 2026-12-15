# Backend (FastAPI)

API que entrega, para cada cliente ativo, o **risco de cancelamento**, o **motivo**, a **ação sugerida** e os
**dados operacionais** (chamados, quedas, títulos) que sustentam essa nota.

É um projeto independente: não importa código de `ia/` nem de `frontend/`. A ligação com os outros projetos é
feita só por arquivos e por HTTP:

```
ia/ ──(previsoes_atuais.csv)──┐
                              ├─► scripts/importar_dados.py ─► app/data/*.json ─► API (/api/...) ─► frontend/
planilhas Bitrix/Omie/Zabbix ─┘         (hoje)                                         ▲
APIs Bitrix24/Omie/Zabbix ─────────► app/fontes/integracoes.py (futuro) ───────────────┘
```

Próximas tarefas: **[PROXIMOS_PASSOS.md](PROXIMOS_PASSOS.md)**.

## Rodar local

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate                 # Windows  (Linux/Mac: source .venv/bin/activate)
pip install -r requirements-dev.txt
uvicorn app.main:app --reload          # http://localhost:8000/api/docs
pytest
```

## Atualizar os dados

Rode quando o modelo (projeto `ia/`) gerar previsões novas ou as planilhas mudarem:

```bash
python scripts/importar_dados.py       # ~1 min
# caminhos padrão: ../ia/dados/processados/previsoes_atuais.csv e ../ia/dados/brutos/.../dados
python scripts/importar_dados.py --previsoes OUTRO.csv --planilhas OUTRA_PASTA
```

Depois, faça commit de `app/data/`. A Vercel publica sozinha.

## Rotas

| Método | Rota | O que devolve |
|---|---|---|
| GET | `/api/health` | `{"status": "ok"}` |
| GET | `/api/meta` | data de referência, horizonte do modelo, quando os dados foram importados, fonte, versão |
| GET | `/api/resumo` | totais por nível, receita em risco, perda esperada, pedidos abertos, distribuição por motivo/time/segmento |
| GET | `/api/clientes` | lista paginada. Filtros: `nivel` (repetível), `segmento`, `motivo`, `time`, `busca`; `ordenar=score\|receita\|perda_esperada`; `limite`, `offset` |
| GET | `/api/clientes/{id}` | cadastro + risco + fatores + ação |
| GET | `/api/clientes/{id}/historico` | 24 meses: quedas, quedas graves, horas indisponível, chamados, fora do SLA, repetidos, faturado, títulos vencidos/atrasados |
| GET | `/api/clientes/{id}/eventos` | últimos 15 chamados, 20 quedas, 12 títulos e todos os pedidos de cancelamento |

Os formatos completos estão em `app/schemas.py` e na documentação interativa (`/api/docs`), que é o contrato
com o frontend.

**Campos calculados:**
- `perda_esperada_anual` = probabilidade × receita mensal × 12. Serve para priorizar por dinheiro, não só por risco.
- `receita_em_risco` = receita mensal somada dos clientes alto + crítico.

## Estrutura

```
pyproject.toml          dependências de produção + entrypoint da Vercel (app.main:app)
app/main.py             app FastAPI, CORS, registro das rotas (GET / redireciona para /api/docs)
app/config.py           variáveis de ambiente
app/schemas.py          formato das respostas (contrato com o front)
app/servico.py          regras: junta risco + cadastro, filtros, agregados
app/routers/            rotas HTTP (painel.py: resumo/meta; clientes.py)
app/fontes/             DE ONDE vêm os dados (as rotas não sabem):
    base.py               interface FonteDados
    local.py              lê app/data/*.json (padrão)
    integracoes.py        Bitrix24 + Omie + Zabbix (a implementar; o arquivo documenta os endpoints)
app/data/               dados gerados pelo importador (vão para a Vercel)
scripts/importar_dados.py   gera app/data/ (não vai para a Vercel; ver .vercelignore)
tests/                  pytest
```

## Dados (`app/data/`)

| Arquivo | Origem | Conteúdo |
|---|---|---|
| `risco.json` | ia/ (`previsoes_atuais.csv`) | `meta` + uma entrada por cliente ativo: score, nível, probabilidade, motivo, fatores, ação, time, pedido em andamento |
| `clientes.json` | Bitrix24 (empresas, pontos, faturamento) | cadastro dos 1.000 clientes |
| `historico.json` | Zabbix, Bitrix24, Omie | séries mensais por cliente, em formato colunar |
| `eventos.json` | Zabbix, Bitrix24, Omie | eventos recentes por cliente (~8 MB) |

**LGPD:** o importador não exporta CNPJ, contatos dos solicitantes, nomes de atendentes nem endereços. Mesmo
com dados fictícios, a API já nasce com minimização de dados.

## Variáveis de ambiente

| Variável | Padrão | Uso |
|---|---|---|
| `ALLOWED_ORIGINS` | `http://localhost:5173` | origens exatas liberadas no CORS (separadas por vírgula) |
| `ALLOWED_ORIGIN_REGEX` | — | padrão de origens liberadas; na Vercel use `https://.*\.vercel\.app` |
| `FONTE_DADOS` | `local` | `local` ou `integracoes` (futuro) |
| `DATA_DIR` | `app/data` | pasta dos JSON |
| `BITRIX_WEBHOOK_URL`, `OMIE_APP_KEY`, `OMIE_APP_SECRET`, `ZABBIX_URL`, `ZABBIX_TOKEN` | — | integrações futuras. Nunca faça commit dos valores |

## Deploy na Vercel

Passo a passo completo em [`../DEPLOY.md`](../DEPLOY.md). Resumo:

1. New Project → importar o repositório → **Root Directory: `backend`**. A Vercel detecta FastAPI pelo
   `pyproject.toml` (`[tool.vercel] entrypoint = "app.main:app"`). Não precisa de `vercel.json`.
2. Variável: `ALLOWED_ORIGIN_REGEX=https://.*\.vercel\.app`.
3. Deploy. Teste em `https://<url-do-back>.vercel.app/api/health` e `/api/docs`.

Leitura dos dados no cold start: ~0,4 s. Dependências de produção: só `fastapi` e `pydantic` (em
`pyproject.toml`; `requirements.txt` repete as mesmas para o desenvolvimento local, mantenha os dois iguais).
