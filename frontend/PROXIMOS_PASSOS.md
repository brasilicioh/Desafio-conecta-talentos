# Frontend: próximos passos

> **Atualização de 15/12, 14h — prazo final às 5h.** A prioridade agora é a **apresentação no site**:
> siga [`APRESENTACAO_NO_SITE.md`](APRESENTACAO_NO_SITE.md) e as prioridades em [`../ENTREGAS.md`](../ENTREGAS.md).
> Nada está congelado: qualquer tarefa abaixo pode entrar no intensivão depois que a apresentação estiver de pé.
> Já feito desde a versão anterior deste arquivo: identidade **Canudo** (nome, ícone `</>`, favicon), área
> `/apresentacao` com 21 slides, demo integrada com botão de volta e exportação para PDF.

Lista para o dev do frontend. As tarefas estão em ordem de prioridade.

- **P0:** sem isso, a demo não fica de pé.
- **P1:** deixa a demo marcante.
- **P2:** só se sobrar tempo.

As estimativas são para uma pessoa. Tudo que depende de rota nova do backend pode começar no **modo mock**
(`VITE_USE_MOCK=true`): escreva o formato combinado em `src/mocks/` e troque pelo real quando a rota sair.

**O objetivo da tela não é mostrar tudo. É contar uma história em 3 minutos:**
1. "Hoje vocês só descobrem quando o pedido chega." (o problema)
2. "R$ 883 mil por mês estão em risco, e sabemos quem, por quê e quem deve agir." (visão geral)
3. "Veja este cliente: as quedas subiram, ele já cancelou um ponto, e a ação é esta." (cliente 360)
4. "Testamos no passado: teríamos visto 49% dos pedidos com antecedência." (como funciona)

## O que já está pronto

- Tema escuro em toda a base (`index.css`, `formato.js`).
- Painel: 4 indicadores, distribuição por motivo e por time (clicáveis, viram filtro), filtros por nível,
  busca, ordenação (risco, perda esperada, receita) e tabela com motivo, explicação e time.
- Página do cliente: score, motivo, fatores, ação + time, 4 mini gráficos de 12 meses (sem biblioteca), chamados,
  quedas, títulos, pedidos anteriores e dados do contrato.
- Modo mock com dados reais da API (`npm run mocks`).

---

## Diretrizes visuais (valem para todas as tarefas)

- **Tema somente escuro.** Não criar modo claro nem alternador. Nada de `bg-white`, `text-black` ou `dark:` (não
  há variante a alternar). Fundo `slate-950`, cartões com o utilitário `cartao` (`slate-900/70` + borda `white/10`),
  texto principal `slate-100`, secundário `slate-400`.
- **Uma cor de destaque:** ciano (`cyan-400`) para navegação, ação sugerida e foco. Vermelho, laranja, âmbar e
  verde ficam **reservados aos níveis de risco** (`CORES_NIVEL`), e as cores por motivo vêm de `CORES_MOTIVO`. Não
  invente cores novas para esses conceitos: a consistência é o que faz a plateia entender sem explicação.
- **Pensar no projetor:** números-chave com 36 px ou mais, texto corrido com 14 px ou mais, contraste alto (projetores
  lavam cores escuras: teste com o brilho do monitor reduzido). Resoluções-alvo: 1366×768 e 1920×1080.
- **Cor nunca sozinha:** todo nível vem também escrito ("crítico"), para daltônicos e projetores ruins.
- **Números com `tabular-nums`**, valores em real com `brl()`/`brlCompacto()` e datas com `dataBR()`.
- **Animação com moderação:** contagem dos números ao abrir e transições suaves entre telas. Nada piscando.
- **Bibliotecas sugeridas** (instalar só o que usar): `recharts` (gráficos), `lucide-react` (ícones). Opcionais:
  `motion` (framer-motion) para transições e `@fontsource-variable/inter` para tipografia. Não use logotipos do
  Bitrix24, Omie ou Zabbix: cite os nomes em texto.

---

## Próximas 24 horas

### P0: base sólida para a demo (~6 h)

1. **Deploy na Vercel** (30 min). Ver README. Combine a URL com o dev do back (`VITE_API_URL` aqui,
   `ALLOWED_ORIGINS` lá). Mantenha também uma versão com `VITE_USE_MOCK=true` como plano B: se a API cair durante
   a apresentação, troca-se a aba.
2. **Instalar Recharts e trocar `BarrasMensais`** (2 h). Na página do cliente, use um gráfico de **24 meses** com
   duas ou três séries (quedas, chamados fora do SLA, títulos atrasados) e **marcadores verticais nas datas de
   pedidos de cancelamento** (vêm de `eventos.pedidos_cancelamento`). Esse é o gráfico que "conta a história" do
   cliente 1282.
3. **Linha do tempo unificada no cliente** (2 h). Junte chamados, quedas, títulos e pedidos de `/eventos` numa
   única lista ordenada por data, com ícone e cor por origem (Zabbix, Bitrix24, Omie). É a materialização de "os
   sinais ficam espalhados em sistemas diferentes e ninguém os cruza": aqui eles aparecem cruzados.
4. **Estado dos filtros na URL** (1 h). Use `useSearchParams` para níveis, motivo, time, ordenação e busca. Assim o
   apresentador abre links prontos (ex.: `/?motivo=Qualidade%20da%20rede`) e o "voltar" do navegador preserva a lista.
5. **Carregamento e vazios** (30 min). Skeletons no lugar de "Carregando…", mensagens para listas vazias e para o
   404 do cliente.

### P1: deixar marcante (~8 h)

6. **Tela "Visão geral" como abertura da demo** (3 h). Rota `/` vira a visão geral, e a lista de clientes vai para
   `/clientes`. Conteúdo:
   - um número-herói enorme: **receita mensal em risco** (`resumo.receita_em_risco`), com contagem animada e "%
     da carteira";
   - rosca (donut) por motivo e barras por time (`resumo.por_motivo`, `resumo.por_time`), clicáveis e levando à
     lista filtrada;
   - os 5 clientes mais urgentes por **perda esperada** (`/clientes?ordenar=perda_esperada&limite=5`) em cartões;
   - faixa "pedidos já abertos: 4" (`resumo.pedidos_em_andamento`), com link para a lista filtrada;
   - quando o back entregar `/api/alertas` (P1 dele): "N clientes entraram em risco este mês".
7. **Fila por time (kanban)** (2,5 h). Rota `/times`. Colunas: Suporte/NOC, Suporte, Financeiro + Comercial e Comercial.
   Cartões com cliente, score, motivo, ação e receita. Usa `/api/times` (P1 do back) ou, até ela sair, quatro
   chamadas a `/clientes?time=...`. Responde ao critério "sugerir ações práticas": cada time abre a tela e sabe
   o que fazer hoje.
   - **Registrar ação** no cartão e no cliente (modal: ação, responsável, status, observação) → `POST
     /tratativas` (P1 do back). Até a rota sair, guarde em estado local e mostre um selo "não salvo".
8. **Página "Como funciona"** (2,5 h). Rota `/como-funciona`. Serve de apoio aos slides e responde "por que
   confiar nisso?":
   - fluxo em 4 passos: Bitrix24 + Omie + Zabbix → cruzamento por cliente → modelo (risco em 90 dias) → motivo +
     ação + time;
   - **comparação v4 × v5** e o exemplo "se tivéssemos rodado em 25/05/2026" (números em `ia/MODELO.md`, seção 1;
     depois, via `/api/modelo`, P1 do back);
   - peso de cada família de sinal (`importancia_por_familia`);
   - limitações em linguagem simples (`ia/MODELO.md`, seção 4) e LGPD (dados fictícios, minimização no backend);
   - integração futura: o que vem de cada sistema e como (texto de `backend/PROXIMOS_PASSOS.md`).
9. **Navegação e identidade** (30 min). Menu com Visão geral, Clientes, Times e Como funciona. Favicon, título da
   aba e nome do produto consistentes.

### P2: se sobrar tempo

10. **Modo apresentação** (1 h). Tecla `P` (ou `?apresentacao=1`) aumenta fontes, esconde filtros e ativa setas
    ←/→ para percorrer um roteiro fixo: visão geral → cliente 1282 → cliente 6489 → kanban → como funciona.
11. **"Sinais vs. mediana" no cliente** (1,5 h). Barras horizontais comparando o cliente com a mediana dos ativos em
    cada indicador. Os valores e medianas já estão nos textos de `fatores`; o ideal é o back expor isso estruturado
    (combine com ele um campo `sinais: [{familia, indicador, valor, mediana}]`, que a IA consegue gerar).
12. **Mapa de calor por município** (2 h). Depende de `/api/mapa` (P2 do back). Pode ser um SVG simples dos
    estados atendidos (RN, CE, PB, PE...).
13. **Exportar CSV** (15 min) com os filtros atuais, quando o back entregar `/api/clientes.csv`.
14. **Botão "Criar tarefa no Bitrix24"** (30 min), com payload simulado (P2 do back), mostrando o que seria enviado.

---

## Clientes bons para a demo (dados de 31/08/2026)

| Cliente | Por que mostrar |
|---|---|
| **1282**, Parque Eólico Ventos Azul | Crítico, motivo rede (8,2 quedas por ponto contra mediana 2,9). Já cancelou um ponto por instabilidade em maio, o faturamento caiu de R$ 20,6 mil para R$ 16,1 mil, e as quedas continuam |
| **6489** | Motivo financeiro: 99 dias médios de atraso. Mostra que a ação vai para Financeiro + Comercial |
| **4706** | Já tem pedido aberto. Mostra o selo "pedido aberto" e a mudança de "prevenir" para "reverter" |
| **2967** | Rede: 15,7 quedas por ponto e 6 chamados fora do SLA. Caso "óbvio" que ninguém estava cruzando |

Confira antes da apresentação: se a IA retreinar, a lista pode mudar.

## Pontos de atenção

- **Probabilidades são baixas por natureza** (máximo ~40%). Na tela, destaque o **score/nível** (posição no
  ranking) e use a probabilidade só como detalhe. Mostrar "42% de chance" num cliente crítico é correto; mostrar
  "1%" num cliente médio confunde a plateia.
- **Textos de `fatores`** chegam no formato `"Família: frase"`. A tabela mostra só a frase porque o motivo já
  aparece no selo. Não reescreva os números.
- **`useApi`** é simples de propósito. Se o estado ficar complexo (cache entre telas, invalidar após registrar ação),
  troque por TanStack Query.
