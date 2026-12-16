# Deploy na Vercel

O repositório vira **dois projetos na Vercel**, cada um apontando para uma pasta: `backend/` (API FastAPI) e
`frontend/` (site React). A Vercel publica direto do GitHub: cada `git push` na branch principal republica os dois.

## Variáveis de ambiente (resumo)

| Projeto | Variável | Valor | Obrigatória? |
|---|---|---|---|
| backend | `ALLOWED_ORIGINS` | URL exata do front, sem barra no final (ex.: `https://canudo.vercel.app`). Várias: separe por vírgula | **Sim**: sem ela o navegador bloqueia o front (CORS) |
| backend | `WRITE_API_KEY` | um texto aleatório (ex.: gerado com `python -c "import secrets;print(secrets.token_urlsafe(24))"`) | Só para registrar tratativas ("Registrar ação") |
| frontend | `VITE_API_URL` | URL de produção do back, sem barra no final (ex.: `https://canudo-api.vercel.app`) | **Sim** |
| frontend | `VITE_WRITE_API_KEY` | o mesmo valor de `WRITE_API_KEY` | Só para registrar tratativas |
| frontend (projeto de reserva) | `VITE_USE_MOCK` | `true` (no lugar de `VITE_API_URL`) | Só no projeto de reserva |

> **Sobre a chave de escrita.** Variáveis `VITE_*` vão para o código que o navegador baixa, então quem abrir o site
> consegue ler a chave. No protótipo isso é aceitável: ela só permite criar tratativas em memória, sobre dados
> fictícios, e o back não guarda nada em disco. Em produção, a escrita passaria por login e por um backend
> intermediário (ver `backend/README.md`).

Variáveis só valem no **próximo deploy**: depois de mudar, vá em *Deployments* → ⋯ → **Redeploy**. Para o front
isso é obrigatório, porque `VITE_*` é embutida no build.

---

## 1. Backend (FastAPI)

Se o projeto do back já existe na Vercel, pule para o passo 5.

1. Em <https://vercel.com/new>, clique em **Import** no repositório `Desafio-conecta-talentos`.
2. **Project Name:** por exemplo `canudo-api` (vira `https://canudo-api.vercel.app`).
3. **Root Directory:** **Edit** → `backend`.
4. **Framework Preset:** **FastAPI** (detectado pelo `pyproject.toml`). Não preencha Build nem Output Command.
5. **Environment Variables** (*Settings → Environment Variables*): `ALLOWED_ORIGINS` e, se quiserem a
   tratativa funcionando, `WRITE_API_KEY` (tabela acima). Se o front ainda não existe, crie-o primeiro (seção 2)
   e volte aqui com a URL dele.
6. **Deploy** (ou **Redeploy**, se só mudou variável).
7. **Teste:**
   - `https://<back>/api/health` → `{"status":"ok"}`;
   - `https://<back>/` abre a documentação interativa (`/api/docs`);
   - `https://<back>/api/resumo` → `total_clientes: 920`, `receita_em_risco` ≈ 1.016.844;
   - `https://<back>/api/modelo` → comparação com `v4`, `v5` e `v6`.

Use sempre a URL de **produção** (em *Domains*), não a URL longa de um deploy específico: essa pode estar
protegida por login da Vercel (*Deployment Protection*) e responder 401.

## 2. Frontend (React + Vite)

1. Em <https://vercel.com/new>, importe **o mesmo repositório**.
2. **Project Name:** o nome define o domínio: `canudo` vira `https://canudo.vercel.app`. Se estiver ocupado, a
   Vercel avisa; dá para trocar depois em *Settings → Domains*.
3. **Root Directory:** **Edit** → `frontend`.
4. **Framework Preset:** **Vite** (detectado). Build `npm run build` e Output `dist` já vêm certos.
5. **Environment Variables:** `VITE_API_URL` e, opcionalmente, `VITE_WRITE_API_KEY` (tabela acima).
6. **Deploy.**
7. Volte ao back e coloque a URL do front em `ALLOWED_ORIGINS`; **Redeploy do back**.
8. **Teste numa aba anônima:**
   - a Visão geral mostra **R$ 1 mi** de receita em risco e **92** clientes em risco;
   - abra o cliente 1282, recarregue com F5 e confira que a página continua abrindo;
   - em *Times*, "Registrar ação" salva (só com a chave configurada);
   - `/apresentacao/1` abre os slides (setas para navegar, **F** para tela cheia).

## 3. Tratativas guardadas de verdade (opcional, ~3 minutos)

Sem banco, o back guarda as tratativas na memória da função, e a Vercel descarta essa memória de tempos em tempos
(o site ainda guarda uma cópia no navegador de quem registrou). Para guardar para todo mundo:

1. No projeto do **back** na Vercel: aba **Storage** → **Create Database** (ou *Browse Marketplace*) →
   **Upstash for Redis** → plano gratuito → crie e **conecte ao projeto do back**.
2. A Vercel cria sozinha as variáveis `KV_REST_API_URL` e `KV_REST_API_TOKEN` (o back também aceita
   `UPSTASH_REDIS_REST_URL` e `UPSTASH_REDIS_REST_TOKEN`). Não precisa copiar nada.
3. **Redeploy do back.**
4. **Teste:** `https://<back>/api/tratativas` deve responder com `"persistente": true`.

Para limpar as tratativas de teste antes da apresentação: no painel do Upstash (Data Browser), apague a chave
`canudo:tratativas`. Sem Redis, basta um Redeploy do back (e, no navegador, limpar os dados do site).

## 4. Reserva para o dia da apresentação (recomendado)

Um **terceiro projeto**, igual ao do front (ex.: `canudo-demo`), com `VITE_USE_MOCK=true` no lugar de
`VITE_API_URL`. Ele usa os dados de exemplo embutidos e funciona mesmo se a API cair. Deixe aberto numa aba.

Sem internet, no notebook:
```bash
cd frontend
# crie frontend/.env.local com a linha: VITE_USE_MOCK=true
npm install && npm run build && npm run preview      # http://localhost:4173/apresentacao/1
```

---

## Problemas comuns

| Sintoma | Causa provável | Solução |
|---|---|---|
| Front mostra "VITE_API_URL não configurada" | variável ausente no projeto do front | Adicionar e fazer **Redeploy** do front |
| Front mostra "Não foi possível falar com a API" e o console (F12) fala em **CORS** | `ALLOWED_ORIGINS` sem a URL exata do front (atenção a `https://` e à barra no final) | Corrigir e fazer **Redeploy** do back |
| "Registrar ação" responde **503** | `WRITE_API_KEY` ausente no back | Configurar e fazer Redeploy do back |
| "Registrar ação" responde **401** | chave do front diferente da do back, ou ausente | Igualar `VITE_WRITE_API_KEY` e `WRITE_API_KEY`; Redeploy dos dois |
| Tratativa registrada some em outro navegador | back sem banco: guarda só na memória da função | Ligar o Redis (seção 3) |
| API responde **401** ou abre login da Vercel | *Deployment Protection* na URL usada | Usar a URL de produção, ou desligar em *Settings → Deployment Protection* |
| Build do back falha procurando o app | Root Directory errado | Conferir que é `backend` |
| Build do front falha por versão do Node | Node antigo | *Settings → General → Node.js Version*: 22.x |
| Página do cliente dá 404 ao recarregar | `frontend/vercel.json` fora do repositório | Confirmar que o arquivo está commitado |

## Atualizar os dados

```bash
python ia/scripts/treinar_e_gerar_previsoes.py   # opcional: as previsões atuais já estão commitadas
cd backend && python scripts/importar_dados.py && pytest
cd ../frontend && npm run mocks                  # com a API local rodando: atualiza os dados de exemplo
```
Depois, commit e push: a Vercel republica sozinha.
