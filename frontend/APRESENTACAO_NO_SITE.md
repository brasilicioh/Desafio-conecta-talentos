# Apresentação no site: especificação para o front

> **Para quem é:** o dev do front e qualquer IA de código que ele usar. Leia este arquivo inteiro antes de
> mudar a apresentação.
> **Prazo:** apresentação polida até **21h de 15/12**; ponto de checagem às **2h** (deploy + PDF); apresentação
> presencial em **16/12, às 8h30**. **Nada está congelado:** slides, dados, modelo e telas podem mudar até lá.
> Se algum dado mudar, siga a **seção 7** para atualizar os slides.
> **Fonte de verdade dos números e textos:** [`../APRESENTACAO.md`](../APRESENTACAO.md). Nunca invente números:
> todo valor nos slides precisa existir lá (ou em `src/apresentacao/dados.js`, que copia de lá).

---

## 1. O que já existe (base funcional, testada)

A apresentação **já funciona de ponta a ponta**: 21 slides com conteúdo real, navegação, notas, visão geral,
demo integrada e exportação para PDF. O trabalho agora é **polir**, não construir do zero.

| Rota | O que é |
|---|---|
| `/apresentacao/1` … `/apresentacao/21` | slides em tela cheia (sem o cabeçalho do app) |
| `/apresentacao?imprimir=1` | todos os slides em sequência, para Ctrl+P → PDF (uma página 16:9 por slide) |
| `/` e `/clientes/:id` | o app (painel e cliente 360), usado na demo |

**Teclas:** → / espaço / PageDown = próximo · ← / PageUp = anterior · Home / End · **F** = tela cheia ·
**N** = notas do apresentador · **G** = visão geral · Esc = fecha painéis. No canto inferior direito há
controles que aparecem ao passar o mouse.

**Demo:** o slide "Demonstração" tem links para o painel e para 4 clientes. Ao clicar, o app grava o número do
slide (`sessionStorage`) e mostra um botão flutuante **"← Voltar à apresentação (slide N)"** em todas as telas do app.

### Mapa de arquivos

```
src/lib/marca.js               nome, sigla, slogan, equipe, INTEGRANTES (preencher!)
src/components/Logo.jsx        <MarcaIcone/> (o "</>" com a barra-canudo) e <Logo/> (ícone + nome)
public/favicon.svg             mesma arte do ícone
src/apresentacao/
  Apresentacao.jsx             motor: rotas, escala, teclado, notas, visão geral, modo impressão
  blocos.jsx                   peças visuais: Slide, Cartao, Numero, Barras, Tabela, Fluxo, Selo, Fundo
  slides.jsx                   CONTEÚDO: a lista SLIDES (ordem, títulos, notas, componente de cada slide)
  dados.js                     números usados nos slides (copiados do APRESENTACAO.md)
  retorno.js                   lembra o slide de origem da demo (botão de volta)
src/index.css                  tema escuro + regras de impressão (@page 1600x900)
```

### Como o motor funciona (importante para não quebrar)

- **Palco fixo de 1600 × 900 px (16:9).** Cada slide é desenhado nesse tamanho, com tamanhos em px fixos
  (`text-[54px]` etc.), e o motor aplica `transform: scale()` para caber na janela. **Não use** unidades
  relativas à janela (`vw`, `vh`, `md:` / `lg:` do Tailwind) dentro dos slides: o palco não muda de tamanho,
  só de escala.
- **Tipos de slide:** a maioria usa `<Slide sobretitulo titulo>` (cabeçalho, conteúdo e rodapé com marca e
  número). Capa e Obrigado são telas cheias próprias.
- **Contexto:** `SlideCtx` fornece `{ numero, total }`. O componente do slide também recebe `numero` como prop
  (usado na Demo).
- **Impressão:** `?imprimir=1` renderiza todos os slides sem escala, cada um num `div.pagina-slide` com
  `break-after: page`. Animações precisam terminar no estado final na impressão: use
  `@media print { * { animation: none !important; transition: none !important } }`.
- **Dados ao vivo:** só o slide "Hoje" chama a API (`api.resumo`), com reserva em `dados.HOJE` se a chamada
  falhar. Mantenha os outros slides **estáticos**: apresentação não pode depender da internet.

### Formato de um item de `SLIDES`

```js
{
  id: 'resultados',          // único e estável
  titulo: 'Resultados',      // aparece na visão geral (G) e no título da aba
  secao: '9',                // seção do APRESENTACAO.md de onde vêm os dados
  notas: 'O que falar...',   // tecla N
  apendice: false,           // true = depois do "Obrigado"
  Conteudo: Resultados,      // componente React ({ numero }) => JSX
}
```

**Para adicionar um slide:** crie a função do componente em `slides.jsx` usando os blocos, depois insira o item
na posição desejada de `SLIDES`. Números novos vão para `dados.js`, com comentário da seção de origem. Exemplo:

```jsx
function Equipe() {
  return (
    <Slide sobretitulo="Quem somos" titulo="Equipe Canudos">
      <div className="grid grid-cols-5 items-start gap-6">
        {MARCA.integrantes.map((p) => <Cartao key={p.nome} titulo={p.papel}>{p.nome}</Cartao>)}
      </div>
    </Slide>
  )
}
// em SLIDES, logo depois da capa:
{ id: 'equipe', titulo: 'Equipe', secao: '—', Conteudo: Equipe, notas: 'Apresentar cada um em uma frase.' },
```

---

## 2. Identidade visual (obrigatória)

- **Nome:** **Canudo**, sigla de **C**ruzamento de **A**tendimento, **N**otas, **U**ptime, **D**ébitos e
  **O**corrências (cada letra é uma fonte de sinal; ver `MARCA.letras`). Slogan: *"Os sinais de cancelamento,
  puxados para um só lugar."* Equipe: **Canudos**. Produto: *Central de Experiência do Cliente*.
- **Ícone:** `</>` com a barra em ciano, dobrada como um canudo. Use `<MarcaIcone/>`; não redesenhe em outro lugar.
- **Tema somente escuro.** Fundo `slate-950`; cartões `slate-900/80` com borda `white/10`; texto `slate-100`
  (secundário `slate-400`). Não crie modo claro, alternador nem classes `dark:`.
- **Cores com significado (não reutilize para outra coisa):**
  - **ciano** `cyan-400`: marca, destaque, "nosso resultado";
  - **vermelho** `red-400`: dinheiro perdido ou em risco;
  - **âmbar** `amber-300`: sinal acima do normal (tabela de sinais);
  - níveis de risco e motivos: as constantes `CORES_NIVEL` e `CORES_MOTIVO` de `src/lib/formato.js`.
- **Tipografia no palco:** título 54 px; texto de cartão 26 px; números-herói 72–120 px; nada abaixo de 18 px (é
  ilegível no projetor).
- **Uma ideia por slide.** O título é uma frase com a conclusão ("O problema estava na pergunta, não no
  algoritmo"), não um rótulo ("Processo").

---

## 3. Lista dos slides atuais

Ordem principal (cerca de 12–15 min com a demo). Coluna "Polir": o que mais vale melhorar.

| # | id | Mensagem-chave | Fonte (APRESENTACAO.md) | Polir |
|---|---|---|---|---|
| 1 | capa | Canudo, da equipe Canudos | 1 | preencher `MARCA.integrantes`; animação de entrada do ícone |
| 2 | problema | hoje o grupo descobre tarde demais | 2 | ícones simples para Zabbix, Bitrix24 e Omie (texto, sem logos de marca) |
| 3 | custo | R$ 11,1 mi/ano em pedidos; instabilidade é o motivo evitável nº 1 | 5 | contagem animada no número grande |
| 4 | ideia | quem · por quê · o que fazer · quem faz | 3 | ícone por cartão |
| 5 | nome | o que significa CANUDO | — | revelar as letras uma a uma |
| 6 | dados | 3 sistemas, 8 tabelas, 258 mil registros | 4 | diagrama das ligações entre tabelas (seção 4) |
| 7 | sinais | cada motivo deixa um rastro diferente | 6.1 | destacar a linha da instabilidade ao falar |
| 8 | achados | 1/3 imprevisível · parcial vira total (8x) · B2B 3x | 6.2–6.4 | ok |
| 9 | como-funciona | fotografias mensais → ensemble → SHAP → ação | 7 e 8 | ok |
| 10 | acoes | cada motivo vira ação e time | 12 | ok |
| 11 | resultados | 40% → 49%, AUC 0,68 → 0,78, IC95% +4 a +18 | 9 | gráfico de barras v4 × v5 |
| 12 | exemplo | "se tivéssemos rodado em 25/05/2026" | 9 | ok |
| 13 | hoje | R$ 882,7 mil/mês, 93 clientes (ao vivo) | 10 | ok |
| 14 | demo | links para o app | 11 e 13 | ok |
| 15 | arquitetura | pronto para trocar planilhas por APIs | 14 e 15 | ok |
| 16 | etica | LGPD, decisão humana, viés, limites | 16 | ok |
| 17 | processo | o problema estava na pergunta | 17 | linha do tempo horizontal em vez de grade |
| 18 | impacto | agir antes, medir se funcionou | 19 | ok |
| 19 | referencias | benchmarks e referências (exigido) | 18 | ok |
| 20 | obrigado | perguntas | — | QR code com o link do site (P1) |
| 21 | mudancas | apêndice: o que mudou no modelo | 9 | — |

**Corte sugerido se o tempo de fala for curto (~7 min):** mova para o apêndice (`apendice: true` e reposicione
depois do "Obrigado") os slides 5, 6, 10, 15 e 16, e mantenha 1–4, 7–9, 11–14, 17–19. Os slides 17 (processo
criativo) e 19 (benchmarks e referências) **ficam no PDF de qualquer jeito**, porque o regulamento exige.

---

## 4. Tarefas priorizadas (até 21h)

Critério geral de pronto para todas: `npm run build` sem erro, navegação por teclado funcionando, PDF ainda com
um slide por página e nada cortado em 1366×768 e 1920×1080.

### P0: obrigatórias (~3 h)

1. **Integrantes (15 min).** Preencher `MARCA.integrantes` em `src/lib/marca.js` com nome e papel dos 5.
   Opcional: slide "Equipe" (exemplo de código na seção 1).
2. **Revisão de conteúdo (1 h, com o apresentador).** Para cada slide, conferir números e frases com a seção
   indicada do `APRESENTACAO.md`. Ajustar `notas` com a fala real do apresentador.
3. **Transição entre slides (30 min).** Fade + leve deslocamento ao trocar de slide, só com CSS, sem biblioteca.
   Sugestão: em `Quadro`, colocar `key={indice}` e uma classe com `@keyframes entrar { from { opacity:0;
   transform: translateY(12px) } }` de 300 ms. Desligar na impressão.
4. **Teste em resoluções e no PDF (30 min).** DevTools com 1366×768, 1280×720 e 1920×1080; gerar o PDF
   (`ENTREGAS.md`, seção 4) e abrir. Nada sobrepondo o rodapé.
5. **Deploy (15 min)** e conferir `<FRONT>/apresentacao/1` numa aba anônima.

### P1: deixam memorável (~3 h; faça na ordem e pare quando der 21h)

6. **Slide "A história de um cliente"** (depois do slide 12 ou antes da demo). Gráfico de 24 meses do cliente
   **1282** (quedas por mês e faturamento) com uma marcação em **mai/2026: "cancelou 1 ponto (instabilidade)"**
   e outra em **ago/2026: "Canudo: crítico, score 100"**.
   - Dados: `GET /api/clientes/1282/historico` (campos `quedas`, `faturado`) e `/eventos` (`pedidos_cancelamento`).
     Para não depender da internet, **copie a série para `dados.js`** uma vez (rode `npm run dev`, abra
     `http://localhost:8000/api/clientes/1282/historico` ou use `src/mocks/dados.json`, chave `detalhes["1282"]`).
   - Desenho: SVG simples ou Recharts (`npm i recharts`).
7. **Números que contam ao entrar (45 min).** Componente `<Contagem valor={882.7} formato=.../>` que anima de 0
   até o valor em ~800 ms quando o slide aparece. Use nos números-herói dos slides 3, 11 e 13. Na impressão,
   mostrar direto o valor final.
8. **Revelação por passos (1 h).** Campo opcional `passos: n` no item do slide; o motor guarda `passo` (0..n) e
   → avança o passo antes de ir para o próximo slide. Componente `<Passo n={1}>...</Passo>` que fica invisível
   (`opacity-0`) até `passo >= n`. Usar nos slides 5 (letras), 7 (linhas da tabela) e 11. Na impressão, todos os
   passos visíveis.
9. **Gráfico v4 × v5 no slide 11 (30 min):** barras lado a lado para os três indicadores.
10. **QR code no "Obrigado" (15 min):** `npm i qrcode.react` e `<QRCodeSVG value="<FRONT>" />`, para a banca
    abrir o site no celular.

### P2: só se tudo acima estiver pronto

11. Modo apresentador em segunda tela (janela com notas + próximo slide, sincronizada por `BroadcastChannel`).
12. Cronômetro discreto no modo notas.
13. Diagrama das ligações entre tabelas no slide 6.

### Cuidados

- Novas telas no app (kanban, mapa, registro de ação) são bem-vindas. Se forem usadas na demo, adicione um link no
  slide "Demonstração" (`D.DEMO` ou um novo cartão) e teste o botão "Voltar à apresentação".
- Logotipos de Bitrix24, Omie, Zabbix ou outras marcas: não use; cite os nomes em texto.
- Fotos de banco de imagem ou ilustrações de pessoas reais: não use.
- Antes de instalar um framework de slides (reveal.js etc.), lembre que o motor já existe; prefira estendê-lo.

---

## 5. Prompt pronto para uma IA de código

> Você vai trabalhar no projeto `frontend/` (React 19 + Vite 8 + Tailwind CSS 4, tema somente escuro). Leia
> primeiro `frontend/APRESENTACAO_NO_SITE.md` (este arquivo) e depois `src/apresentacao/Apresentacao.jsx`,
> `blocos.jsx`, `slides.jsx` e `dados.js`. A apresentação é desenhada num palco fixo de 1600×900 px escalado com
> `transform`: use tamanhos em px fixos e nunca breakpoints responsivos dentro dos slides. Todo número exibido
> precisa existir em `dados.js` ou no `APRESENTACAO.md` da raiz; não invente dados. Respeite a identidade (seção 2).
> Mantenha o modo `?imprimir=1` funcionando (uma página por slide, sem animações). Números novos ou alterados vão
> em `dados.js`, nunca escritos direto em `slides.jsx` (seção 7). Tarefa: **[cole aqui a tarefa da seção 4]**.
> Ao terminar, rode `npm run build` e descreva o que mudou.

---

## 6. Checklist (rode depois de cada mudança grande e antes de gerar o PDF)

- [ ] `MARCA.integrantes` preenchido
- [ ] Todos os números conferidos com o `APRESENTACAO.md`
- [ ] Navegação: → ← Home End F N G Esc
- [ ] Demo: slide 14 → cliente 1282 → "Voltar à apresentação" → slide 14
- [ ] `?imprimir=1` → PDF com 21 páginas (ou o número atual de slides), nada cortado
- [ ] Testado em 1366×768 e 1920×1080
- [ ] Versão mock (`VITE_USE_MOCK=true`) abre todos os slides e os 4 clientes da demo
- [ ] Deploy feito e conferido numa aba anônima

---

## 7. Atualizar os slides quando os dados ou o modelo mudarem

**Regra:** todo número dos slides vive em `src/apresentacao/dados.js`. `slides.jsx` só lê de lá; as únicas exceções
são as notas do apresentador e as referências bibliográficas. Para mudar um número, edite `dados.js` e o mesmo
número no `APRESENTACAO.md` da raiz (ele tem ⟳ nos que mudam com o modelo).

### De onde vem cada valor

| Export em `dados.js` | Fonte | Como recalcular | Muda quando |
|---|---|---|---|
| `BASE`, `CANCELAMENTOS`, `SINAIS`, `ACHADOS` (exceto ⟳) | planilhas em `ia/dados/brutos/datasets_pacote_alunos_v1/dados/` | contagens e somas descritas no `APRESENTACAO.md`, seções 4 a 6 (pandas) | a base de dados muda |
| `ACHADOS.parcialComPedido/SemPedido` ⟳ | `ia/dados/processados/snapshots_clientes.csv` | taxa média de `cancelou_90d` agrupada por `pedidos_parciais_anteriores > 0` (sem as linhas só com "Encerramento") | os snapshots são regerados |
| `MODELO.datas`, `linhasTreino`, `positivos`, `clientesComPedido` ⟳ | 1ª linha impressa por `python ia/scripts/treinar_e_gerar_previsoes.py` | "N amostras \| D datas \| V variáveis \| positivos: P \| clientes distintos com pedido: C" | retreino |
| `MODELO.variaveis` ⟳ | `ia/saidas/treino_v5/metricas.json` | tamanho da lista `variaveis` | retreino |
| `MODELO.familias` ⟳ | `ia/saidas/treino_v5/importancia_por_familia.csv` | `importancia × 100`, arredondado; nomes: contrato→Contrato, rede→Qualidade da rede, perfil→Perfil (cadastro), financeiro→Financeiro, atendimento→Atendimento | retreino |
| `RESULTADOS.v4`, `v5`, `total`, `ganho`, `logistica` ⟳ | `ia/saidas/treino_v5/backtest_resumo.csv` (gerado por `python ia/scripts/avaliar_backtest.py`) | linhas com `verdade = cancelou_90d`: config `A  v4 original` → v4; `D  v5 final` → v5. `auc_media` → auc (2 casas, vírgula); `recall_top10 × 100` → recall; `acertos_top50` → top50; `acertos_top10` → acertos; `positivos` → total; ganho = acertos D − A; logistica = acertos F − D | retreino ou mudança no backtest |
| `RESULTADOS.ic` ⟳ | `ia/saidas/treino_v5/backtest_por_data.csv` | bootstrap (5000×) da soma das diferenças de `acertos_top10` por data entre D e A; percentis 2,5 e 97,5 | idem |
| `RESULTADOS.lift` ⟳ | `backtest_resumo.csv` | `precisao_top10_media` de D ÷ taxa base (`positivos` ÷ total de clientes avaliados nas datas) | idem |
| `RESULTADOS.mudancas` ⟳ | `backtest_resumo.csv` | comparar configs A→B (horizonte) e B→C (sem "Encerramento") | idem |
| `RESULTADOS.exemplo` ⟳ | `ia/saidas/treino_v5/backtest_2026-05-25_top30.csv` (posições do v5) | a posição v4 veio de uma análise pontual; se o modelo mudar, refaça ou retire a coluna v4 | retreino |
| `HOJE` ⟳ | **ao vivo:** `GET /api/resumo`. Os valores no arquivo são só reserva | copiar `receita_em_risco`, `receita_mensal_total`, `perda_esperada_anual`, `por_nivel`, `pedidos_em_andamento`, `por_motivo` da resposta | novas previsões importadas no backend |
| `VALIDACAO` ⟳ | `GET /api/clientes?limite=1000` (campo `pedido_em_andamento`) + `GET /api/clientes/{id}/eventos` (motivo declarado) | quantos têm pedido aberto e se estão em alto/crítico; comparar `motivo` com o motivo do pedido | idem |
| `DEMO`, `EXEMPLO_FRASE` ⟳ | `GET /api/clientes/{id}` e `/historico` | conferir se os 4 clientes continuam críticos e se os textos batem com `fatores`; senão, escolher outros em `/api/clientes?nivel=crítico` e **rodar `npm run mocks`** para a demo offline | idem |
| `ACOES` | `ia/scripts/explicacoes.py` (dicionário `ACOES`) | copiar time e ação de cada motivo | regras de negócio mudam |
| `STACK`, `INTEGRACAO`, `PROCESSO`, `REFERENCIAS` | texto | manual | quando quiserem |

### Roteiro quando o modelo for retreinado

1. `python ia/scripts/treinar_e_gerar_previsoes.py` (e `avaliar_backtest.py`, se quiserem números de resultado novos).
2. `cd backend && python scripts/importar_dados.py && pytest` → o slide "Hoje" e o app já mostram os novos números.
3. `cd frontend && npm run mocks` (com a API rodando) → a versão offline também se atualiza.
4. Atualizar `dados.js` pela tabela acima e os ⟳ do `APRESENTACAO.md`.
5. `npm run build`, passar pelos slides, gerar o PDF de novo.

### Prompt pronto para uma IA atualizar os números

> Os dados ou o modelo do projeto mudaram. Leia `frontend/APRESENTACAO_NO_SITE.md`, seção 7, e
> `frontend/src/apresentacao/dados.js`. Para cada export marcado com ⟳, recalcule o valor a partir da fonte indicada
> na tabela (arquivos em `ia/saidas/treino_v5/`, `ia/dados/processados/` ou a API local em `http://localhost:8000/api`).
> Atualize `dados.js` mantendo o formato dos textos (vírgula decimal, "R$ … mil"). Atualize os mesmos números no
> `APRESENTACAO.md` da raiz. Não altere `slides.jsx`, a não ser que um slide precise de um campo novo. Liste o que
> mudou (antes → depois) e rode `npm run build`.

