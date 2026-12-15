# Entregas: o que vamos entregar, até quando e como

Equipe **Canudos** · produto **Canudo** · apresentação presencial em **16/12, às 8h30** · tudo pronto até **5h**.

## 1. Decisão: a apresentação será feita no próprio site

O site tem uma área de apresentação em **`/apresentacao`**: slides 16:9 com a marca, os números da pesquisa e um
slide de demonstração que abre o painel de verdade e volta para os slides. Motivos:

- **Uma peça só:** apresentação e produto no mesmo lugar. A demo acontece sem trocar de janela, e a banca vê que o
  produto é real.
- **Exigência do regulamento coberta:** os slides com processo criativo, benchmarks e referências estão no site e
  saem em **PDF** (um slide por página) para anexar no formulário.
- **Depois da apresentação**, a banca pode reabrir o link e navegar sozinha.

**Riscos e como cobrimos cada um:**

| Risco | Plano |
|---|---|
| Internet do local falhar | Rodar no notebook **sem internet**, com os dados de exemplo (ver "Plano B" abaixo) |
| API na Vercel lenta ou fora do ar | O slide "Hoje" tem números de reserva; a versão mock na Vercel não depende da API |
| Projetor com resolução estranha | Os slides são desenhados em 1600×900 e se ajustam a qualquer tela, sem cortar |
| Banca exigir um arquivo de slides | PDF exportado do próprio site (seção 4) |

**Plano B (notebook de quem apresenta, sem internet):**
```bash
cd frontend
# crie frontend/.env.local com a linha: VITE_USE_MOCK=true
npm run build && npm run preview      # abre em http://localhost:4173/apresentacao/1
```
Os 4 clientes da demo (1282, 4706, 2967, 6489) estão nos dados de exemplo. Teste isso antes de dormir.

---

## 2. Prioridades do intensivão

**Nada está congelado:** modelo, dados, API, telas e slides podem mudar até a apresentação. A ordem abaixo diz
só o que garantir primeiro.

| Garantir primeiro | Pode entrar no intensivão (em qualquer ordem) |
|---|---|
| Apresentação no site, polida (ver `frontend/APRESENTACAO_NO_SITE.md`) | Registro de ações tomadas (precisa de banco ou de memória para a demo) |
| Painel + Cliente 360 funcionando | Fila por time (kanban), alertas de "quem piorou", mapa |
| Deploy na Vercel (front, back e uma versão mock) | Melhorias no modelo (ex.: regressão logística no ensemble, ver `ia/MODELO.md`) |
| PDF da apresentação | Novas rotas no backend e integrações simuladas |
| Textos e anexos do formulário (abaixo) | Slide "a história de um cliente", animações, QR code |
| Ensaio da fala | |

**Regra única:** qualquer mudança vale, desde que depois dela passe o checklist abaixo. Se mudar dados ou modelo,
atualize também os números dos slides e do guia (`frontend/APRESENTACAO_NO_SITE.md`, seção 7).

**Checklist depois de cada mudança:**
- `cd backend && pytest` (se mexeu no back ou nos dados)
- `cd frontend && npm run build`
- abrir `/apresentacao/1` e passar pelos slides; testar a demo (slide 14)
- push → conferir o deploy na Vercel

---

## 3. Formulário de entrega: o que colocar em cada tipo

O formulário tem 8 tipos. **Confirmem com a organização quais são obrigatórios.** Na dúvida, enviem todos: o
material já existe e cada envio leva 2 minutos. Limite de 25 MB por arquivo; formatos aceitos: pdf, imagens, zip,
doc(x), ppt(x), txt, md. Antes de enviar, troque `<FRONT>` e `<REPO>` pelos links reais:
- `<FRONT>` = URL de produção do frontend na Vercel (ex.: `https://interjato-central.vercel.app`)
- `<REPO>` = `https://github.com/brasilicioh/Desafio-conecta-talentos` (público, conferido em 15/12). O repositório mudou de
  `thifre09` para `brasilicioh`; o link antigo redireciona, mas atualize o seu clone:
  `git remote set-url origin https://github.com/brasilicioh/Desafio-conecta-talentos.git`

### Proposta de solução
- **Link:** `<FRONT>/apresentacao/1`
- **Arquivos:** `Canudo_apresentacao.pdf`
- **Descrição:**
  > Canudo (Cruzamento de Atendimento, Notas, Uptime, Débitos e Ocorrências) é uma central que antecipa
  > cancelamentos de clientes do Grupo Interjato. Ela cruza quedas de rede (Zabbix), chamados e contratos (Bitrix24)
  > e pagamentos (Omie) de cada cliente e, com um modelo de IA (ensemble de Random Forest, Extra Trees e regressão logística), aponta quem tem mais
  > risco de pedir cancelamento nos próximos 90 dias, o motivo provável, a ação sugerida e o time responsável.
  > Na base fictícia, 92 clientes concentram R$ 1,02 mi/mês em risco. Num teste no passado, o top 10% da lista
  > reuniu 62% dos pedidos que de fato aconteceram e 60% da receita perdida.

### Plano de execução
- **Link:** `<REPO>`
- **Arquivos:** `ENTREGAS.md` (este arquivo), `backend/PROXIMOS_PASSOS.md`, `frontend/PROXIMOS_PASSOS.md`
- **Descrição:**
  > Equipe de 5 dividida em IA/dados, motivos e ações, backend, frontend e apresentação. Três projetos independentes
  > ligados por contratos (CSV de previsões e API REST). Entregue: modelo v6 validado com teste no passado, API
  > FastAPI e painel React publicados na Vercel. Próximos passos: registrar as ações tomadas e medir a retenção,
  > integração real com Bitrix24, Omie e Zabbix via API, alertas mensais e retreino periódico.

### Protótipo
- **Link:** `<FRONT>`
- **Arquivos:** 2–3 capturas de tela (painel, cliente 1282, um slide)
- **Descrição:**
  > Protótipo navegável: painel com receita em risco, distribuição por motivo e por time, lista de clientes com nota
  > de risco, motivo, ação sugerida e time; página de cada cliente com histórico de 24 meses, chamados, quedas,
  > títulos e pedidos. Sugestão de caminho: clique em "Qualidade da rede" e abra o cliente 1282. A apresentação
  > fica em `<FRONT>/apresentacao/1` (setas do teclado para navegar).

### Validação
- **Link:** `<REPO>/blob/main/ia/MODELO.md`
- **Arquivos:** `ia/MODELO.md`
- **Descrição:**
  > Validação temporal: o modelo treina só com dados anteriores a cada data e é testado nos 90 dias seguintes, com
  > embargo para evitar vazamento. Algoritmo escolhido seguindo o mapa de estimadores do scikit-learn, com mais de 70
  > configurações comparadas num período de desenvolvimento e confirmadas num período reservado. Teste no passado em
  > 10 datas (ago/2025 a mai/2026): o top 10% capturou 62% dos pedidos (primeira versão: 40%), AUC 0,84; ganho de +15
  > pedidos sobre a versão anterior (IC95% de +1 a +27); lift de ~6x. Na data de
  > corte, os 4 clientes ativos que já tinham pedido aberto estavam em risco alto ou crítico. Limitações documentadas.

### Documentação
- **Link:** `<REPO>`
- **Arquivos:** `README.md`, `APRESENTACAO.md`, `ia/MODELO.md`, `DEPLOY.md` (ou um .zip com eles)
- **Descrição:**
  > README geral e um por projeto (ia/, backend/, frontend/); MODELO.md com as decisões do modelo e seus motivos;
  > APRESENTACAO.md com a pesquisa completa (dados, estatísticas, metodologia, resultados, referências); DEPLOY.md com
  > o passo a passo de publicação; documentação da API em `<BACK>/api/docs`.

### Repositório
- **Link:** `<REPO>`
- **Descrição:**
  > Monorepo com três projetos independentes: ia/ (Python, pandas, scikit-learn, LightGBM, XGBoost), backend/
  > (FastAPI, Vercel) e frontend/ (React, Vite, Tailwind, Vercel). Dados 100% fictícios fornecidos pelo desafio.

### Pitch
- **Link:** `<FRONT>/apresentacao/1`
- **Arquivos:** `Canudo_apresentacao.pdf`
- **Descrição:**
  > Apresentação feita no próprio produto: slides em `/apresentacao` (setas para navegar, G para ver todos), com
  > demonstração ao vivo. Inclui processo criativo, benchmarks e referências. PDF anexo com todos os slides.

### Entrega final
- **Link:** `<FRONT>`
- **Arquivos:** `Canudo_apresentacao.pdf` e `Canudo_documentacao.zip` (README, APRESENTACAO, MODELO, DEPLOY)
- **Descrição:** a da "Proposta de solução" + uma linha com os três links (site, apresentação, repositório).

---

## 4. Como gerar os arquivos

- **PDF da apresentação:** abra `<FRONT>/apresentacao?imprimir=1` no Chrome → Ctrl+P → Destino "Salvar como PDF" →
  em "Mais configurações", marque **Gráficos de plano de fundo** e margens **Nenhuma** → salvar como
  `Canudo_apresentacao.pdf`. Confira se saiu um slide por página.
- **Zip da documentação:** na raiz do repositório,
  `zip Canudo_documentacao.zip README.md APRESENTACAO.md DEPLOY.md ENTREGAS.md ia/MODELO.md`
- **Capturas:** tecla PrintScreen ou a ferramenta de recorte, com o navegador em tela cheia (F11).

---

## 5. Cronograma até as 5h

| Horário | O quê | Quem |
|---|---|---|
| até 15h | Commit + push desta versão e redeploy na Vercel; criar o projeto mock | quem cuida do deploy |
| 15h–21h | Polir a apresentação (`frontend/APRESENTACAO_NO_SITE.md`) e o que mais o time quiser incluir (seção 2) | todos |
| 15h–19h | Revisar números e textos de todos os slides contra o `APRESENTACAO.md`; escrever a fala | apresentador + IA/dados |
| 19h–21h | Testar Plano B no notebook; tirar capturas | backend |
| 21h–23h | **Ensaio 1** cronometrado; lista de ajustes | todos |
| 23h–2h | Ajustes do ensaio; gerar PDF; montar zip; preencher os 8 rascunhos no formulário | todos |
| 2h | **Ponto de checagem:** deploy, conferir links numa aba anônima, gerar o PDF e enviar os rascunhos. Mudanças depois disso continuam valendo: basta repetir o checklist e reenviar o PDF | todos |
| 2h–4h30 | **Ensaio 2 e 3**; perguntas da banca (`APRESENTACAO.md`, seção 20) | apresentador + 1 |
| 5h | Fim. Descansar | |

## 6. Checklist da manhã (8h30)

- [ ] Notebook carregado, carregador na mochila, adaptador HDMI/USB-C
- [ ] Aba 1: `<FRONT>/apresentacao/1` (online) · Aba 2: versão mock · Plano B local testado
- [ ] Tela cheia (tecla **F**), zoom do navegador em 100%
- [ ] Conferir o slide "Hoje" carregando números (se aparecerem os de reserva, está tudo bem: são os mesmos)
- [ ] Demo: slide 14 → cliente 1282 → "Voltar à apresentação" → cliente 4706
- [ ] Notas (tecla **N**) só no ensaio; na apresentação, deixe fechadas
