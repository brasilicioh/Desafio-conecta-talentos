# Backend: próximos passos

Lista para o dev do backend. As tarefas estão em ordem de prioridade.

- **P0:** sem isso, a demo não fica de pé.
- **P1:** deixa a demo convincente e cobre os critérios do desafio.
- **P2:** só se sobrar tempo.

As estimativas são para uma pessoa. Cada tarefa tem um critério de "pronto".

Critérios de sucesso do desafio que o backend sustenta: **explicar o motivo** (já entregue), **sugerir ações
práticas** (já entregue; P1 transforma em fluxo) e **viabilidade de integração com Bitrix24, Omie e Zabbix**
(P1/P2 abaixo).

## O que já está pronto

- Rotas: `/api/health`, `/api/meta`, `/api/resumo`, `/api/clientes` (filtros e ordenação), `/api/clientes/{id}`,
  `/historico` e `/eventos`.
- Importador `scripts/importar_dados.py`: previsões da IA + planilhas → `app/data/*.json`.
- Camada `app/fontes/`: as rotas não sabem de onde vêm os dados (local hoje, integrações amanhã).
- Testes automatizados (`pytest`), CORS por lista ou padrão, deploy preparado (`pyproject.toml` com entrypoint, `.vercelignore`).

---

## Próximas 24 horas

### P0: colocar no ar e manter os dados em dia (~2 h)

1. **Deploy na Vercel** (30 min). Siga o `DEPLOY.md` da raiz. Passe a URL do back para o dev do front
   (`VITE_API_URL`).
   *Pronto quando:* `/api/docs` abre na URL pública e o front publicado carrega o painel.
2. **Combinar o fluxo de atualização com a IA** (15 min). Sempre que `ia/` regerar `previsoes_atuais.csv`, rodar
   `python scripts/importar_dados.py` e fazer commit de `app/data/`. Definam um horário limite para a última
   atualização antes da apresentação.
3. **Teste de fumaça pós-deploy** (implementado). Rode `python scripts/checar_deploy.py URL` antes de subir no
   palco. Verifica as rotas de leitura, documentação e um cliente real; `/api/alertas` pode retornar `503` se
   ainda não houver previsão anterior.
4. **CI simples** (implementado). GitHub Actions roda `pytest` em mudanças de `backend/**` e no workflow.

### P1: rotas que a apresentação vai usar (~8 h)

5. **`GET /api/modelo`: números do modelo para a tela "Como funciona"** (implementado).
   - O importador passa a ler também `ia/saidas/treino_v5/backtest_resumo.csv`, `importancia_por_familia.csv` e
     `metricas.json`, e gera `app/data/modelo.json`.
   - Resposta sugerida: `{ horizonte_dias, comparacao: [{versao, auc, recall_top10, acertos_top50}],
     importancia_por_familia: [{familia, peso}], exemplo_backtest: [...] }`.
   - Os números de referência e o exemplo "se tivéssemos rodado em 25/05/2026" estão em `ia/MODELO.md`, seção 1.
   *Pronto quando:* o front consegue montar a comparação v4 × v5 sem números fixos no código.

6. **`GET /api/times`: fila de trabalho por time** (implementado). Para cada `time_responsavel`: quantidade, receita e os N
   clientes mais urgentes (ordenados por `perda_esperada_anual`). Alimenta a tela "fila por time" (kanban) do front.
   Hoje dá para obter o mesmo com `/api/clientes?time=...`, mas uma chamada só simplifica o front.

7. **Registro de tratativas** (implementado). É o que transforma a "ação sugerida" em processo.
   - `POST /api/clientes/{id}/tratativas` `{acao, responsavel, status: "aberta"|"em andamento"|"concluída", observacao}`
   - `GET /api/clientes/{id}/tratativas` e `GET /api/tratativas?status=...`
   - **Persistência:** na Vercel o disco é somente leitura, então gravar em arquivo não funciona. Opções:
     a. **Para a demo:** memória do processo, que some a cada cold start. Deixe isso visível na resposta (`"persistente": false`).
     b. **Melhor:** Upstash Redis ou Neon Postgres, ambos pelo Marketplace da Vercel e com plano gratuito.
        Credenciais por variável de ambiente.
   - Crie uma nova interface (`RepositorioTratativas`) separada de `FonteDados`, porque os dados de leitura e os de
     escrita têm origens diferentes.
   - Libere `POST` no CORS (`allow_methods` em `main.py`) e restrinja `ALLOWED_ORIGIN_REGEX` ao domínio do front
     (hoje aceita qualquer `*.vercel.app`, o que é aceitável só enquanto a API for apenas leitura).
   *Pronto quando:* a API registra uma ação e ela aparece na consulta do cliente. Para uma interface pública, as
   chamadas autenticadas precisam passar por um BFF; não exponha `WRITE_API_KEY` no bundle do frontend.

8. **`GET /api/alertas`: quem piorou** (implementado; depende de entrada do projeto `ia`). É o coração do "antecipar". Peça ao dev da IA uma segunda previsão
   com data de referência anterior (ex.: 2026-08-01; basta mudar `DATA_REFERENCIA_ATUAL` e salvar com outro nome).
   O importador gera `risco_anterior.json`, e a rota devolve quem **subiu de nível**, quem é **novo crítico** e quem
   **trocou de motivo**.
   Sem `risco_anterior.json`, a API responde `503` explicitamente. *Pronto quando:* a tela inicial mostra algo como
   "12 clientes entraram em risco este mês".

9. **Exportar CSV** (implementado). `GET /api/clientes.csv` com os mesmos filtros da lista. Times de Suporte e Comercial
   vivem em planilhas, e isso facilita a adoção.

### P2: viabilidade de integração (~6 h, se sobrar tempo)

10. **Clientes HTTP de verdade, testados com respostas simuladas** (implementado). É o que convence a banca de que a
    integração é viável.
    - Pasta `app/integracoes/` com `bitrix24.py`, `omie.py` e `zabbix.py`, usando `httpx`. Cada um com:
      - uma função que chama a API real (endpoints listados em `app/fontes/integracoes.py`), com paginação e
        tratamento de erro;
      - uma função **pura** que converte a resposta da API para o formato interno (o mesmo de `app/data/*.json`).
    - Testes com **fixtures** que imitam as respostas reais: um JSON de `crm.company.list`, um de
      `ListarContasReceber`, um de `event.get`. Monte-as a partir de linhas das planilhas, que já seguem os campos
      reais.
    - Nada disso precisa estar ligado em produção. Basta existir, estar testado e aparecer no slide de arquitetura.
11. **Botão "criar tarefa no Bitrix24"** (implementado, simulado). `POST /api/clientes/{id}/tarefa-bitrix` monta o payload de
    `tasks.task.add` (título = ação sugerida, responsável = time, prazo = 48 h) e **devolve o payload sem enviar**,
    porque não há portal real. Mostra que a ação sugerida vira trabalho dentro da ferramenta que o time já usa.
12. **Proteção simples** (implementado). Cabeçalho `X-API-Key` obrigatório nas rotas de escrita (chave em variável de
    ambiente). Leitura continua aberta, pois os dados são fictícios.
13. **`GET /api/mapa`** (implementado). Clientes em risco agregados por município. A coluna `Código IBGE Município` está
    em `bitrix_empresas`; as coordenadas podem vir de uma base pública do IBGE. Cite a fonte nos slides, como pede o
    regulamento.

---

## Depois do hackathon (arquitetura de produção)

- **Sincronização agendada em vez de chamada ao vivo:** um job (Vercel Cron, GitHub Actions ou worker) puxa
  Bitrix24, Omie e Zabbix a cada hora e grava num **Postgres**. A API lê do banco. Os três sistemas têm limites de
  requisição, e o Zabbix tem volume alto (190 mil eventos em 2 anos só na base fictícia).
- **Modelo como job separado:** o projeto `ia/` roda semanalmente, lê do mesmo banco e grava as previsões numa
  tabela `previsoes(cliente_id, data_referencia, score, motivo, ...)`. Guarde o histórico de previsões: é ele que
  alimenta os alertas e mede se as ações funcionaram.
- **Webhooks:** o Bitrix24 avisa quando um chamado é aberto ou um pedido de cancelamento é criado. Esse evento pode
  disparar um alerta imediato para o Comercial.
- **Fechar o ciclo:** quando um cliente com tratativa concluída não cancela, isso é sinal de sucesso. Medir a taxa
  de retenção por tipo de ação é a métrica de impacto que o grupo vai querer.
- **Campos `[Sugerido]` do Bitrix24:** recomendar ao grupo criá-los de verdade (categoria do motivo, data efetiva,
  valor impactado). O modelo depende da categoria do motivo para separar cancelamentos previsíveis dos
  imprevisíveis (ver `ia/MODELO.md`, decisão 2).
- **Segurança e LGPD:** autenticação (SSO do Bitrix24 ou similar), perfis por time, log de acesso, dados pessoais
  fora das respostas (já começado no importador).
