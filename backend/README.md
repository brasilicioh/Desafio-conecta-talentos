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

Para publicar na Vercel e configurar as variáveis: [`../DEPLOY.md`](../DEPLOY.md).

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
# para habilitar /api/alertas, também forneça uma previsão anterior:
python scripts/importar_dados.py --previsoes-anteriores ../ia/dados/processados/previsoes_2026-08-01.csv
```

Depois, faça commit de `app/data/`. A Vercel publica sozinha.

## Verificar um deploy

Depois de publicar, rode uma verificação das rotas de leitura:

```bash
python scripts/checar_deploy.py https://<url-do-back>.vercel.app
```

O script testa os endpoints do painel, documentação e um cliente real da lista. A rota `/api/alertas` pode
responder `503` quando a previsão anterior ainda não foi importada; nesse caso, o script avisa sem tratar essa
ausência opcional como falha. As rotas `POST` não são chamadas para evitar depender de chave ou criar dados.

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
| GET | `/api/modelo` | horizonte, comparação v4 × v5, importância por família e exemplo de backtest |
| GET | `/api/times` | fila de clientes alto/crítico por time, ordenada por perda esperada; `limite_por_time` (padrão 5) |
| GET | `/api/alertas` | clientes que entraram em risco, subiram de nível, tornaram-se críticos ou trocaram de motivo |
| GET | `/api/clientes.csv` | exportação CSV com os mesmos filtros e ordenação de `/api/clientes` |
| GET | `/api/mapa` | clientes alto/crítico agrupados por município e código IBGE |
| GET | `/api/tratativas?status=...` | tratativas registradas (Redis, se configurado; senão memória) |
| GET | `/api/clientes/{id}/tratativas` | tratativas do cliente |
| POST | `/api/clientes/{id}/tratativas` | registra ação; exige `X-API-Key` |
| PUT | `/api/tratativas/{tratativa_id}` | edita ação, responsável, status e observação; exige `X-API-Key` |
| DELETE | `/api/tratativas/{tratativa_id}` | apaga a tratativa (204; 404 se não existir); exige `X-API-Key` |
| POST | `/api/clientes/{id}/tarefa-bitrix` | simula payload `tasks.task.add`; não envia; exige `X-API-Key` |

Sem Redis, as tratativas ficam só na memória do processo (`persistente: false`) e podem sumir em cold start ou em
outra instância da Vercel; com Redis (`KV_REST_API_*`), ficam guardadas (`persistente: true`). Configure uma chave
secreta `WRITE_API_KEY` para habilitar as rotas de escrita. O campo
`RESPONSIBLE_ID` da tarefa simulada contém o time e precisa ser mapeado para um ID de usuário Bitrix antes de
qualquer envio real. `/api/alertas` responde `503` até `risco_anterior.json` existir; essa previsão é fornecida pelo
dev da IA via `--previsoes-anteriores`.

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
    integracoes.py        fonte de dados integrada a ser conectada quando houver credenciais
app/integracoes/        clientes HTTP paginados e conversores puros (não chamados pelas rotas de produção;
                        selecione campos UF_CRM no cliente Bitrix e mapeie o campo IBGE no conversor)
app/data/               dados gerados pelo importador (vão para a Vercel)
scripts/importar_dados.py   gera app/data/ (não vai para a Vercel; ver .vercelignore)
tests/                  pytest
```

## Dados (`app/data/`)

| Arquivo | Origem | Conteúdo |
|---|---|---|
| `risco.json` | ia/ (`previsoes_atuais.csv`) | `meta` + uma entrada por cliente ativo: score, nível, probabilidade, motivo, fatores, ação, time, pedido em andamento |
| `risco_anterior.json` | ia/ (opcional, `--previsoes-anteriores`) | previsão anterior que habilita `/api/alertas` |
| `modelo.json` | ia/ (`saidas/treino_v6/`) | comparação v4/v5/v6, importância por família e exemplo do backtest |
| `clientes.json` | Bitrix24 (empresas, pontos, faturamento) | cadastro dos 1.000 clientes |
| `historico.json` | Zabbix, Bitrix24, Omie | séries mensais por cliente, em formato colunar |
| `eventos.json` | Zabbix, Bitrix24, Omie | eventos recentes por cliente (~8 MB) |

**LGPD:** o importador não exporta CNPJ, contatos dos solicitantes, nomes de atendentes nem endereços. Mesmo
com dados fictícios, a API já nasce com minimização de dados.

## Variáveis de ambiente

| Variável | Padrão | Uso |
|---|---|---|
| `ALLOWED_ORIGINS` | `http://localhost:5173` | origens exatas liberadas no CORS (separadas por vírgula) |
| `ALLOWED_ORIGIN_REGEX` | — | regex opcional de origens; restrinja-a ao domínio exato do frontend |
| `FONTE_DADOS` | `local` | `local` ou `integracoes` (a fonte integrada ainda não está conectada aos clientes HTTP) |
| `DATA_DIR` | `app/data` | pasta dos JSON |
| `WRITE_API_KEY` | — | necessária para as rotas de escrita (POST, PUT, DELETE); nunca faça commit do valor |
| `KV_REST_API_URL` e `KV_REST_API_TOKEN` (ou `UPSTASH_REDIS_REST_URL` e `UPSTASH_REDIS_REST_TOKEN`) | — | Redis (Upstash) para guardar as tratativas de verdade. Sem elas, ficam só na memória da função e somem. Criadas sozinhas ao ligar um banco *Upstash for Redis* ao projeto na Vercel (ver `../DEPLOY.md`) |
| `BITRIX_WEBHOOK_URL`, `OMIE_APP_KEY`, `OMIE_APP_SECRET`, `ZABBIX_URL`, `ZABBIX_TOKEN` | — | credenciais opcionais dos clientes HTTP de integração. Nunca faça commit dos valores |

## Deploy na Vercel

Passo a passo completo em [`../DEPLOY.md`](../DEPLOY.md). Resumo:

1. New Project → importar o repositório → **Root Directory: `backend`**. A Vercel detecta FastAPI pelo
   `pyproject.toml` (`[tool.vercel] entrypoint = "app.main:app"`). Não precisa de `vercel.json`.
2. Deploy inicial. Depois de publicar o frontend, configure `ALLOWED_ORIGINS` com a URL exata de produção dele
   (por exemplo `https://canudo.vercel.app`) no projeto do backend. Evite liberar todos os domínios
   `*.vercel.app`; configure `ALLOWED_ORIGIN_REGEX` apenas se precisar liberar previews e restrinja-o ao projeto.
3. Configure `WRITE_API_KEY` no projeto do backend antes de usar rotas POST. No protótipo, o front envia a mesma
   chave por `VITE_WRITE_API_KEY` (visível no navegador; aceitável só porque as tratativas são efêmeras e os dados
   fictícios). Em produção, a escrita deve passar por login e por um backend intermediário.
4. Faça Redeploy e teste em `https://<url-do-back>.vercel.app/api/health` e `/api/docs`.

Leitura dos dados no cold start: ~0,4 s. Dependências de produção: `fastapi`, `pydantic` e `httpx` (em
`pyproject.toml`; `requirements.txt` repete as mesmas para o desenvolvimento local, mantenha os dois iguais).
