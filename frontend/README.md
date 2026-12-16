# Frontend (React + Vite + Tailwind v4): Canudo

**Canudo** (Cruzamento de Atendimento, Notas, Uptime, Débitos e Ocorrências) é o nome do produto da equipe
**Canudos**. Identidade em `src/lib/marca.js` e `src/components/Logo.jsx`.

Rotas: `/` visão geral · `/clientes` lista com filtros · `/clientes/:id` cliente 360 (com tratativas) · `/times`
fila de ação por time · `/como-funciona` · **`/apresentacao/1`** apresentação (setas, **F** tela cheia, **G** visão
geral, **N** notas) · `/apresentacao?imprimir=1` versão para PDF (Ctrl+P, sem margens, com gráficos de fundo).

Os números dos slides ficam todos em `src/apresentacao/dados.js` (cada um diz de qual arquivo de `ia/` veio); o
slide "Hoje" busca os seus ao vivo em `/api/resumo`. Fonte de verdade dos textos: `APRESENTACAO.md`, na raiz.

Painel da Central de Experiência do Cliente. É um projeto independente: só conversa com o backend por HTTP e tem
um **modo mock** para funcionar sem ele.

## Rodar

```bash
cd frontend
npm install
npm run dev          # http://localhost:5173 (chama /api do backend em localhost:8000 pelo proxy do Vite)
npm run build
```

### Sem backend (modo mock)

Crie `frontend/.env.local` com:

```
VITE_USE_MOCK=true
```

O app passa a usar `src/mocks/dados.json`, uma amostra real da API: o resumo completo, todos os clientes alto e
crítico, 40 dos demais e o detalhe de 25 clientes. Um selo "dados de exemplo (mock)" aparece no topo.

Para atualizar os mocks com a API rodando: `npm run mocks` (ou `API_URL=https://<back>.vercel.app npm run mocks`).

Os mocks só são carregados no modo mock e não pesam no build normal.

## Estrutura

```
src/
  main.jsx, App.jsx      rotas (React Router): / e /clientes/:id
  pages/                 telas: Painel.jsx, Cliente.jsx
  components/            Layout, Badges (nível, motivo, pedido aberto), Kpi, BarrasMensais, Estado
  lib/api.js             TODAS as chamadas à API (e a troca para o mock)
  lib/useApi.js          hook de carregamento simples
  lib/formato.js         moeda, datas, % e as CORES do tema (nível e motivo)
  mocks/                 dados de exemplo + implementação mock da API
scripts/gerar-mocks.mjs  gera src/mocks/dados.json a partir de uma API rodando
```

## Tema

**Só escuro.** Não há modo claro nem alternador (decisão de produto: o protótipo é usado numa apresentação).
Base em `src/index.css` (`color-scheme: dark`, fundo `slate-950`, utilitário `cartao`). As cores por nível e
por motivo ficam em `src/lib/formato.js`: use sempre essas constantes.

## Contrato com o backend

Formato das respostas: `/api/docs` do backend (ou `backend/app/schemas.py`). As rotas usadas estão em
`src/lib/api.js`: `meta`, `resumo`, `clientes(filtros)`, `cliente(id)`, `historico(id)`, `eventos(id)`, `times`,
`tratativas`, `tratativasCliente(id)` e `criarTratativa(id, dados)` (POST com `X-API-Key`, ver `../DEPLOY.md`).
As tratativas salvas também ficam no `localStorage` do navegador (chave `canudo:tratativas`) e são somadas às da API
sem repetir; assim não somem ao recarregar, mesmo com o back sem banco. Os filtros da lista ficam no endereço
(`?motivo=...&pagina=2`) e o "Voltar" da página do cliente os recupera (`sessionStorage`).

## Deploy na Vercel

Passo a passo completo em [`../DEPLOY.md`](../DEPLOY.md). Resumo:

1. New Project → mesmo repositório → **Root Directory: `frontend`** (Framework: Vite).
2. Variáveis: `VITE_API_URL=https://<url-do-back>.vercel.app` e, para registrar tratativas,
   `VITE_WRITE_API_KEY` (igual à `WRITE_API_KEY` do back). Para publicar uma versão só com mocks: `VITE_USE_MOCK=true`.
3. Deploy. O `vercel.json` faz as rotas do React Router funcionarem ao recarregar a página.
