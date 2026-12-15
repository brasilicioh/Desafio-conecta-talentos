# Deploy na Vercel

O repositório vira **dois projetos na Vercel**, um para o backend e um para o frontend, cada um apontando para
uma pasta. Faça o **backend primeiro**, porque o front precisa da URL dele.

Tempo estimado: 15 minutos.

## 0. Antes de tudo: commit e push

```bash
git add -A            # -A registra também as pastas movidas e os arquivos apagados
git commit -m "Estrutura ia/ backend/ frontend/ + modelo v5 + deploy Vercel"
git push
```

A Vercel publica direto do GitHub. Precisa de uma conta Vercel ligada ao GitHub de quem tem acesso ao
repositório (Hobby, gratuito, serve).

---

## 1. Backend (FastAPI)

1. Em <https://vercel.com/new>, clique em **Import** no repositório `Desafio-conecta-talentos`.
2. **Project Name:** por exemplo `interjato-api`. Esse nome vira a URL: `https://interjato-api.vercel.app`.
3. **Root Directory:** clique em **Edit** e escolha `backend`.
4. **Framework Preset:** deve aparecer **FastAPI** sozinho, porque a Vercel detecta pelo `pyproject.toml`. Se
   aparecer "Other", tudo bem: o `pyproject.toml` já diz onde está o app (`app.main:app`). Não preencha Build nem
   Output Command.
5. **Environment Variables:** não é necessária nenhuma variável para publicar inicialmente as rotas de leitura.
   Não configure um regex CORS abrangente antes de publicar o frontend. Depois, configure `ALLOWED_ORIGINS` com a
   URL de produção exata dele e faça Redeploy do backend.
6. Clique em **Deploy** e espere ~1 minuto.
7. **Teste:**
   - `https://<seu-back>.vercel.app/api/health` deve responder `{"status":"ok"}`;
   - `https://<seu-back>.vercel.app/` abre a documentação interativa (`/api/docs`);
   - `https://<seu-back>.vercel.app/api/resumo` deve trazer `total_clientes: 920`.
8. **Copie a URL de produção** do back (em *Domains*, algo como `https://interjato-api.vercel.app`). Use a de
   produção, não a URL longa de um deploy específico.
9. Em *Settings → Environment Variables*, configure `WRITE_API_KEY` com um segredo forte para habilitar as rotas
   POST. O segredo não deve ser enviado no bundle do frontend.

## 2. Frontend (React + Vite)

1. Em <https://vercel.com/new>, importe **o mesmo repositório** de novo.
2. **Project Name:** por exemplo `interjato-central`.
3. **Root Directory:** **Edit** → `frontend`.
4. **Framework Preset:** **Vite** (detectado). Build `npm run build` e Output `dist` já vêm certos.
5. **Environment Variables:**

   | Nome | Valor |
   |---|---|
   | `VITE_API_URL` | a URL do back do passo 1.8, ex.: `https://interjato-api.vercel.app` |

6. **Deploy.**
7. Configure `ALLOWED_ORIGINS` no backend com a URL exata do frontend (por exemplo,
   `https://interjato-central.vercel.app`) e faça Redeploy do backend.
8. **Teste:** abra a URL do front. O painel deve mostrar "R$ 1,0 mi" de receita em risco e 92 clientes em risco
   (modelo v6, depois de rodar o importador do backend; ver `ATUALIZACAO_V6.md`).
   Clique num cliente, recarregue a página (F5) e confira que ela continua abrindo.

### Plano B para o dia da apresentação (recomendado)

Crie um **terceiro projeto** igual ao do front (ex.: `interjato-central-demo`) com a variável
`VITE_USE_MOCK=true` em vez de `VITE_API_URL`. Ele usa os dados de exemplo embutidos e funciona mesmo se a API
cair. Deixe aberto numa aba.

---

## 3. Depois do primeiro deploy

- **Cada `git push` na branch principal republica os dois projetos.** Previews de outras branches também são
  gerados.
- **Mudou uma variável de ambiente?** Ela só vale no próximo deploy: aba *Deployments* → ⋯ → **Redeploy**.
  Isso vale sobretudo para `VITE_API_URL`, que é embutida no build.
- **CORS do backend:** defina `ALLOWED_ORIGINS` como a URL exata do frontend publicado. Se for necessário atender
  previews, configure um `ALLOWED_ORIGIN_REGEX` específico ao nome do projeto, nunca `https://.*\\.vercel\\.app`.
- **Rotas POST:** as tratativas e a tarefa simulada exigem `X-API-Key`; configure `WRITE_API_KEY` no backend. Como
  o frontend é público, não embuta essa chave em `VITE_*`; chamadas autenticadas devem passar por um backend/BFF.
- **Atualizar os dados da API:** `cd backend && python scripts/importar_dados.py`, depois commit e push.

## Problemas comuns

| Sintoma | Causa provável | Solução |
|---|---|---|
| Front mostra "VITE_API_URL não configurada" | variável ausente no projeto do front | Adicionar a variável e fazer **Redeploy** |
| Front mostra "Não foi possível falar com a API" e o console tem erro de **CORS** | `ALLOWED_ORIGINS` não contém a URL do front | Configurar a URL de produção exata e fazer Redeploy do back |
| POST responde **503** | `WRITE_API_KEY` ausente no backend | Definir o segredo como variável de ambiente e fazer Redeploy |
| API responde **401** ou abre uma tela de login da Vercel | *Deployment Protection* ativa na URL usada | Usar a URL de **produção** do back, ou desligar em *Settings → Deployment Protection* |
| Build do back falha procurando o app | Root Directory errado | Conferir que é `backend` (onde está o `pyproject.toml`) |
| Build do front falha por versão do Node | Node antigo no projeto | *Settings → General → Node.js Version*: 22.x ou mais nova (o `package.json` pede ≥ 22.12) |
| Página do cliente dá 404 ao recarregar | `frontend/vercel.json` não foi para o repositório | Confirmar que o arquivo está commitado |

## O que foi preparado no código para o deploy

- `backend/pyproject.toml`: dependências de produção (`fastapi`, `pydantic` e `httpx`) e o entrypoint `app.main:app`,
  que é a forma atual recomendada pela Vercel para FastAPI. O antigo `api/index.py` com rewrite foi removido para
  não conflitar com a detecção automática.
- `backend/.vercelignore`: tira `scripts/` e `tests/` do pacote publicado.
- CORS com lista exata de origens; para produção configure `ALLOWED_ORIGINS` com o domínio do frontend.
- A URL raiz do back redireciona para `/api/docs`.
- Front: tolera barra no final da `VITE_API_URL`; mostra erro claro se ela faltar; `vercel.json` faz o React
  Router funcionar ao recarregar a página; `engines` fixa Node ≥ 22.12 (o Vite 8 aceita 20.19+ ou 22.12+; ficamos com a linha mais nova).
- O middleware CORS aceita origens exatas configuradas e preflight para os métodos `GET` e `POST`.
