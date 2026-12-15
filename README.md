# Canudo: Central Inteligente de Experiência do Cliente

**Equipe Canudos** · Desafio Grupo Interjato · Conecta Talentos. **Canudo** = **C**ruzamento de **A**tendimento,
**N**otas, **U**ptime, **D**ébitos e **O**corrências.

> Entregas, escopo e cronograma até a apresentação: **[ENTREGAS.md](ENTREGAS.md)**. A apresentação é feita no
> próprio site, em `/apresentacao/1`.

Antecipar cancelamentos de clientes do Grupo Interjato cruzando quedas (Zabbix), chamados (Bitrix24),
pagamentos (Omie) e cancelamentos. Dados 100% fictícios.

## Três projetos independentes

Cada pasta tem seu próprio README, dependências e deploy. Nenhuma importa código da outra; elas se ligam por
**contratos** (um arquivo ou uma API):

```
ia/  ──previsoes_atuais.csv──►  backend/  ──API /api/...──►  frontend/
     (contrato: ia/MODELO.md,   (importa o CSV e as          (só HTTP; tem modo mock
      seção 2)                   planilhas; serve JSON)        para rodar sozinho)
```

| Pasta | O que é | Comece por |
|---|---|---|
| `ia/` | Ciência de dados: snapshots, treino, backtest, previsões | [`ia/MODELO.md`](ia/MODELO.md) |
| `backend/` | API FastAPI (Vercel) | [`backend/README.md`](backend/README.md) · [próximos passos](backend/PROXIMOS_PASSOS.md) |
| `frontend/` | Painel React + Vite + Tailwind, tema escuro (Vercel) | [`frontend/README.md`](frontend/README.md) · [próximos passos](frontend/PROXIMOS_PASSOS.md) |

## Fluxo completo (local)

```bash
# 1. IA: gera as previsões (opcional; as atuais já estão commitadas)
python ia/scripts/treinar_e_gerar_previsoes.py

# 2. Backend: importa previsões + planilhas e sobe a API
cd backend && pip install -r requirements-dev.txt
python scripts/importar_dados.py
uvicorn app.main:app --reload                  # http://localhost:8000/api/docs

# 3. Front (outro terminal)
cd frontend && npm install && npm run dev      # http://localhost:5173
#    sem backend: crie frontend/.env.local com VITE_USE_MOCK=true
```

## Deploy (Vercel): dois projetos no mesmo repositório

Passo a passo: **[DEPLOY.md](DEPLOY.md)**.

| Projeto | Root Directory | Variável de ambiente |
|---|---|---|
| back | `backend` | `ALLOWED_ORIGIN_REGEX=https://.*\.vercel\.app` |
| front | `frontend` | `VITE_API_URL=https://<back>.vercel.app` |

## Apresentação

Tudo o que o grupo precisa saber para apresentar: **[APRESENTACAO.md](APRESENTACAO.md)**. Os slides ficam no site
(`frontend/src/apresentacao/`), com a especificação em [`frontend/APRESENTACAO_NO_SITE.md`](frontend/APRESENTACAO_NO_SITE.md).
