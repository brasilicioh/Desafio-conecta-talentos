// Conteúdo da apresentação. Cada item da lista é um slide:
//   id        identificador estável (usado em links: /apresentacao/<número>)
//   titulo    nome curto (aparece na visão geral, tecla G)
//   secao     de onde vêm os dados no APRESENTACAO.md da raiz
//   notas     o que falar (tecla N mostra durante o ensaio)
//   apendice  true = fica depois do "Obrigado", para responder perguntas
//   Conteudo  componente React do slide (desenhado no palco de 1600 x 900)
// Para adicionar, remover ou reordenar slides basta mexer nesta lista.
// Regra: nenhum número escrito à mão aqui. Todo valor vem de ./dados.js.
// Exceções: as notas do apresentador (texto de fala) e as referências bibliográficas.
import { Link } from 'react-router-dom'
import { MarcaIcone } from '../components/Logo.jsx'
import { api } from '../lib/api.js'
import { brlCompacto, pct } from '../lib/formato.js'
import { MARCA } from '../lib/marca.js'
import { useApi } from '../lib/useApi.js'
import { Barras, Cartao, Fluxo, Fundo, Numero, Selo, Slide, Tabela } from './blocos.jsx'
import * as D from './dados.js'
import { salvarRetorno } from './retorno.js'

function Capa() {
  return (
    <div className="relative flex h-full w-full flex-col overflow-hidden bg-slate-950 px-[120px] text-slate-100">
      <Fundo />
      <div className="relative flex flex-1 flex-col justify-center">
      <div className="relative flex items-center gap-8">
        <MarcaIcone className="h-[150px] w-[150px]" />
        <div>
          <p className="text-[120px] font-semibold leading-none tracking-tight">{MARCA.nome}</p>
          <p className="mt-3 text-[30px] text-slate-300">{MARCA.produto}: antecipando o cancelamento</p>
        </div>
      </div>
      <p className="relative mt-14 max-w-[1200px] text-[40px] leading-tight text-cyan-300">{MARCA.slogan}</p>
      </div>
      <div className="relative mb-[64px] flex items-end justify-between text-[24px] text-slate-400">
        <span>
          <b className="text-slate-200">{MARCA.equipe}</b> · {MARCA.evento}
          {MARCA.integrantes.length > 0 && (
            <span className="mt-2 block text-[20px] text-slate-500">{MARCA.integrantes.map((i) => i.nome).join(' · ')}</span>
          )}
        </span>
        <span>Dados fictícios · LGPD</span>
      </div>
    </div>
  )
}

function Problema() {
  return (
    <Slide sobretitulo="O problema" titulo="Hoje, o cancelamento só aparece quando o pedido chega. E aí a decisão já foi tomada.">
      <div className="grid grid-cols-3 items-start gap-8">
        <Cartao titulo="Os sinais existem">Quedas de rede, chamados repetidos, atrasos de pagamento: tudo aparece <b>meses antes</b> do pedido.</Cartao>
        <Cartao titulo="Mas estão espalhados">
          <span className="text-sky-300">Zabbix</span> vê a rede. <span className="text-violet-300">Bitrix24</span> vê chamados e contratos.{' '}
          <span className="text-yellow-200">Omie</span> vê os pagamentos.
        </Cartao>
        <Cartao titulo="E ninguém cruza a tempo" destaque>Suporte, Comercial e Financeiro só descobrem o risco quando ele já virou pedido.</Cartao>
      </div>
    </Slide>
  )
}

function Custo() {
  const c = D.CANCELAMENTOS
  return (
    <Slide sobretitulo="O custo" titulo={`Em dois anos, os pedidos de cancelamento somaram ${c.perdaAnual} por ano em receita`}>
      <div className="grid flex-1 grid-cols-[1fr_1.6fr] gap-14">
        <div className="space-y-8">
          <Numero valor={c.perdaMensal} rotulo="por mês em receita perdida (soma dos pedidos)" cor="text-red-400" tamanho="text-[76px]" />
          <Numero valor={`${c.pedidos}`} rotulo={`pedidos de ${c.clientes} clientes · ${c.contrato} contratos inteiros e ${c.pontos} pontos`} tamanho="text-[60px]" />
          <Numero valor={`${c.b2bContratos} × ${c.b2gContratos}`} rotulo="contratos perdidos: B2B × B2G" tamanho="text-[48px]" />
        </div>
        <div>
          <p className="mb-6 text-[22px] uppercase tracking-wider text-slate-400">Receita mensal perdida por motivo declarado</p>
          <Barras cor="bg-red-400" itens={c.motivos.map((m) => ({
            rotulo: m.rotulo, valor: m.valor, apagado: !m.evitavel, texto: `R$ ${m.valor} mil · ${m.pedidos}`,
          }))} largura="w-[400px]" />
          <p className="mt-8 text-[24px] text-slate-300"><b className="text-red-300">Instabilidade</b> é o motivo evitável que mais custa. Em cinza: encerramento da unidade, que não dá para evitar.</p>
        </div>
      </div>
    </Slide>
  )
}

function Ideia() {
  const itens = [
    ['Quem?', 'Nota de risco 0–100 e nível (crítico, alto, médio, baixo) para cada cliente ativo.'],
    ['Por quê?', 'Motivo principal e frases com os números do próprio cliente, comparados com a carteira.'],
    ['O que fazer?', 'Ação sugerida, específica para cada motivo.'],
    ['Quem faz?', 'Time responsável: Suporte/NOC, Suporte, Financeiro ou Comercial.'],
  ]
  return (
    <Slide sobretitulo="Nossa ideia" titulo="De reativo para preventivo: olhar todo cliente, todo mês, 90 dias à frente">
      <div className="grid grid-cols-4 items-start gap-6">
        {itens.map(([t, x], i) => <Cartao key={t} titulo={t} destaque={i === 0}>{x}</Cartao>)}
      </div>
      <p className="mt-8 text-[26px] text-slate-300">Prioriza também por <b className="text-cyan-300">dinheiro</b>: receita em jogo e perda esperada de cada cliente.</p>
    </Slide>
  )
}

function Nome() {
  return (
    <Slide sobretitulo="Por que Canudo?" titulo="Um canudo puxa para um só ponto o que está espalhado. E cada letra é um sinal que cruzamos.">
      <div className="grid flex-1 grid-cols-6 gap-5">
        {MARCA.letras.map(([l, resto, fonte]) => (
          <div key={l} className="flex flex-col rounded-3xl bg-slate-900/80 p-6 ring-1 ring-white/10">
            <p className="text-[110px] font-semibold leading-none text-cyan-400">{l}</p>
            <p className="mt-2 text-[28px] font-semibold">{l}{resto}</p>
            <p className="mt-3 text-[20px] leading-snug text-slate-400">{fonte}</p>
          </div>
        ))}
      </div>
    </Slide>
  )
}

function Dados() {
  return (
    <Slide sobretitulo="Os dados" titulo={`3 sistemas, 8 tabelas, ${D.BASE.registros} registros, 2 anos de histórico`}>
      <div className="grid flex-1 grid-cols-[1.3fr_1fr] gap-12">
        <Tabela tamanho="text-[22px]" colunas={['Tabela', 'Sistema', 'Linhas']}
                linhas={D.BASE.tabelas.map((t) => [t.arquivo, t.sistema, <span className="tabular-nums">{t.linhas}</span>])} />
        <div className="space-y-5">
          <p className="text-[22px] uppercase tracking-wider text-slate-400">Armadilhas que tratamos</p>
          {D.BASE.armadilhas.map((a) => <Cartao key={a} className="!p-5">{a}</Cartao>)}
        </div>
      </div>
    </Slide>
  )
}

function Sinais() {
  return (
    <Slide sobretitulo="O que descobrimos" titulo="Cada motivo deixa um rastro diferente nos 90 dias antes do pedido">
      <Tabela tamanho="text-[26px]" colunas={['Motivo do pedido', ...D.SINAIS.colunas]} linhas={D.SINAIS.linhas.map((l) => [
        <span className={l.referencia ? 'text-slate-400 italic' : ''}>{l.motivo}</span>,
        ...l.valores.map((v, j) => (
          <span className={`tabular-nums ${l.destaques.includes(j) ? 'font-semibold text-amber-300' : l.referencia ? 'text-slate-400' : ''}`}>{v}</span>
        )),
      ])} />
      <p className="mt-8 text-[28px]">Quem sai por <b className="text-sky-300">instabilidade</b> avisa pela rede e pelo suporte. Quem sai por <b className="text-yellow-200">preço</b> avisa pelo financeiro.</p>
    </Slide>
  )
}

function Achados() {
  const A = D.ACHADOS
  return (
    <Slide sobretitulo="O que descobrimos" titulo="Três achados que moldaram o sistema">
      <div className="grid grid-cols-3 items-start gap-8">
        <Cartao titulo="1/3 é imprevisível"><Numero valor={A.imprevisivel} rotulo='dos pedidos são "encerramento da unidade": perfil igual ao de quem fica. Saem do treino.' tamanho="text-[80px]" /></Cartao>
        <Cartao titulo="Parcial vira total" destaque><Numero valor={A.parcialVezes} rotulo={`mais chance de novo pedido para quem já cancelou pontos (${A.parcialComPedido} × ${A.parcialSemPedido}). ${A.parcialDepoisTotal} depois cancelaram tudo.`} tamanho="text-[80px]" cor="text-cyan-300" /></Cartao>
        <Cartao titulo="B2B cancela mais"><Numero valor={A.b2bVezes} rotulo="mais contratos perdidos no B2B, e por motivos evitáveis como instabilidade." tamanho="text-[80px]" /></Cartao>
      </div>
    </Slide>
  )
}

function ComoFunciona() {
  return (
    <Slide sobretitulo="Como a IA funciona" titulo="Uma fotografia de cada cliente por mês, e um modelo que aprende com o que veio depois">
      <Fluxo etapas={[
        { titulo: 'Fotografias', texto: `${D.MODELO.datas} datas · ${D.MODELO.linhasTreino} linhas · só o que se sabia em cada dia` },
        { titulo: 'Sinais', texto: `${D.MODELO.variaveis} variáveis em 5 famílias: rede, atendimento, financeiro, contrato, perfil` },
        { titulo: 'Modelo', texto: `Ensemble ${D.MODELO.algoritmos.join(' + ')}: média dos rankings, calibrada` },
        { titulo: 'Explicação', texto: 'SHAP por família → motivo, frases, ação e time' },
      ]} />
      <div className="mt-10 grid flex-1 grid-cols-[1fr_1fr] gap-12">
        <div>
          <p className="mb-5 text-[22px] uppercase tracking-wider text-slate-400">Peso de cada família no modelo</p>
          <Barras itens={D.MODELO.familias.map((f) => ({ rotulo: f.rotulo, valor: f.valor, texto: `${f.valor}%` }))} largura="w-[300px]" />
        </div>
        <Cartao titulo="Por que florestas?">Só {D.MODELO.clientesComPedido} clientes pediram cancelamento. O boosting corrige caso a caso e decora esses poucos exemplos; a floresta tira a média de centenas de árvores independentes (bagging) e erra menos. Rede neural também decorou: ficou entre os piores.</Cartao>
      </div>
    </Slide>
  )
}

function Mapa() {
  const m = D.MAPA
  return (
    <Slide sobretitulo="Como a IA funciona" titulo="Como escolhemos o algoritmo: o mapa do scikit-learn, etapa por etapa">
      <div className="grid flex-1 grid-cols-[1.5fr_1fr] gap-12">
        <Tabela tamanho="text-[24px]" colunas={['Etapa do mapa', 'Acertos no top 10%', 'Resultado']}
                linhas={m.etapas.map((e) => [
                  e.destaque ? <b className="text-cyan-300">{e.etapa}</b> : e.etapa,
                  e.destaque ? <b className="text-cyan-300">{e.acertos}</b> : e.acertos,
                  e.destaque ? <b className="text-cyan-300">{e.veredito}</b> : <span className="text-slate-400">{e.veredito}</span>,
                ])} />
        <div className="space-y-6">
          <Cartao destaque titulo="Método, não moda">Seguimos o guia oficial "Choosing the right estimator" e medimos um modelo de cada etapa no mesmo teste no passado. Referência: v5 com <b>{m.referenciaV5}</b> acertos.</Cartao>
          <Cartao titulo="Sem olhar a prova">{D.MODELO.configuracoes} configurações comparadas em 6 datas; as 4 últimas ficaram guardadas para confirmar no fim: <b>{D.RESULTADOS.confirmacao.v6}</b> acertos contra {D.RESULTADOS.confirmacao.v5} do v5.</Cartao>
        </div>
      </div>
    </Slide>
  )
}

function Acoes() {
  return (
    <Slide sobretitulo="Do risco à ação" titulo="Cada motivo vira uma ação e um time responsável">
      <Tabela tamanho="text-[25px]" colunas={['Motivo', 'Time', 'Ação sugerida']}
              linhas={D.ACOES.map((a) => [<b>{a.motivo}</b>, <span className="text-cyan-300">{a.time}</span>, a.acao])} />
      <p className="mt-8 text-[24px] text-slate-400">O texto cita o número do próprio cliente só quando ele está ao menos 50% pior que a mediana. Ex.: "{D.EXEMPLO_FRASE}".</p>
    </Slide>
  )
}

function Resultados() {
  const r = D.RESULTADOS
  const comparar = [
    ['Pedidos no top 10% da lista', `${r.v4.recall}%`, `${r.v5.recall}%`, `${r.v6.recall}%`],
    ['AUC', r.v4.auc, r.v5.auc, r.v6.auc],
    ['Pedidos entre os 50 primeiros', r.v4.top50, r.v5.top50, r.v6.top50],
  ]
  return (
    <Slide sobretitulo="Funciona?" titulo={`Teste no passado em ${r.datas} datas: treinamos só com o que se sabia e conferimos o que aconteceu`}>
      <div className="grid flex-1 grid-cols-[1.2fr_1fr] gap-14">
        <div className="space-y-6">
          {comparar.map(([rot, a, b, c]) => (
            <div key={rot}>
              <p className="text-[22px] uppercase tracking-wider text-slate-400">{rot}</p>
              <p className="mt-1 flex items-baseline gap-5 tabular-nums">
                <span className="text-[40px] text-slate-500">{a}</span><span className="text-[32px] text-slate-600">→</span>
                <span className="text-[44px] text-slate-400">{b}</span><span className="text-[32px] text-slate-600">→</span>
                <span className="text-[64px] font-semibold leading-none text-cyan-300">{c}</span>
              </p>
            </div>
          ))}
          <p className="text-[20px] text-slate-500">Primeira versão (v4) → v5 → versão final (v6). {r.total} casos de pedido, {r.pedidosDistintos} pedidos distintos.</p>
        </div>
        <div className="space-y-6">
          <Cartao destaque titulo="Não é sorte"><b>{r.ganho} pedidos</b> sobre o v5, com IC de 95% de <b>{r.ic}</b>.</Cartao>
          <Cartao titulo="Lift e dinheiro"><b>{r.lift}</b> mais pedidos que a média e <b>{r.receitaTop10.v6}</b> da receita perdida no topo (v5: {r.receitaTop10.v5}).</Cartao>
          <Cartao titulo="Honestidade">Cerca de 4 em 10 pedidos ainda escapam: parte não deixa sinal nos dados.</Cartao>
        </div>
      </div>
    </Slide>
  )
}

function Exemplo() {
  return (
    <Slide sobretitulo="Funciona?" titulo='"Se tivéssemos rodado em 25/05/2026"'>
      <div className="grid flex-1 grid-cols-[1.4fr_1fr] gap-12">
        <Tabela tamanho="text-[23px]" colunas={['Cliente', 'O que aconteceu depois', 'v4', 'v5', 'v6']}
                linhas={D.RESULTADOS.exemplo.map((e) => [e.cliente, e.fato, <span className="text-slate-500">{e.v4}</span>, <span className="text-slate-400">{e.v5}</span>, <b className="text-cyan-300">{e.v6}</b>])} />
        <Cartao destaque titulo="Validação na data de corte">
          Os <b>{D.VALIDACAO.pedidosAbertos} clientes</b> que já tinham pedido aberto em 31/08 estão em <b>alto ou crítico</b>. E o motivo bate com o declarado:
          {D.VALIDACAO.casos.map((c) => (
            <span key={c.cliente} className="mt-3 block text-[24px] text-slate-300">{c.cliente} · sistema: {c.sistema} · cliente: {c.cliente_disse}</span>
          ))}
        </Cartao>
      </div>
    </Slide>
  )
}

function Hoje() {
  const { dados } = useApi(api.resumo)
  const r = dados ?? D.HOJE // ao vivo da API; HOJE (dados.js) só se a API falhar
  const emRisco = r.por_nivel['crítico'] + r.por_nivel.alto
  const receitaSuporte = r.por_motivo.filter((m) => ['Atendimento', 'Qualidade da rede'].includes(m.nome))
    .reduce((t, m) => t + m.receita_mensal, 0)
  return (
    <Slide sobretitulo="O que o sistema diz hoje · 31/08/2026" titulo="Onde o grupo deve agir agora">
      <div className="grid flex-1 grid-cols-[1fr_1.5fr] gap-14">
        <div className="space-y-10">
          <Numero valor={brlCompacto(r.receita_em_risco)} rotulo={`por mês em clientes de risco alto ou crítico (${pct(r.receita_em_risco / r.receita_mensal_total)} da carteira)`} cor="text-red-400" tamanho="text-[104px]" />
          <Numero valor={emRisco} rotulo="clientes para agir (top 10%)" tamanho="text-[72px]" />
          <Numero valor={brlCompacto(r.perda_esperada_anual)} rotulo="perda esperada em 12 meses" tamanho="text-[56px]" />
        </div>
        <div>
          <p className="mb-6 text-[22px] uppercase tracking-wider text-slate-400">Por que estão em risco (clientes · receita/mês)</p>
          <Barras itens={r.por_motivo.map((m) => ({ rotulo: m.nome, valor: m.clientes, texto: `${m.clientes} · ${brlCompacto(m.receita_mensal)}` }))} largura="w-[340px]" larguraTexto="w-[250px]" />
          <p className="mt-8 text-[24px] text-slate-300">Suporte e NOC (atendimento + rede) têm nas mãos <b className="text-cyan-300">{pct(receitaSuporte / r.receita_em_risco)}</b> da receita em risco.</p>
        </div>
      </div>
    </Slide>
  )
}

function Demo({ numero }) {
  return (
    <Slide sobretitulo="Demonstração" titulo="O Canudo funcionando">
      <div className="grid flex-1 grid-cols-2 gap-6">
        <Link to="/clientes" onClick={() => salvarRetorno(numero)}
              className="flex flex-col justify-center rounded-3xl bg-cyan-500/15 p-8 ring-1 ring-cyan-400/50 hover:bg-cyan-500/25">
          <p className="text-[40px] font-semibold">Abrir o painel →</p>
          <p className="mt-2 text-[22px] text-slate-300">Receita em risco, motivos, times e a lista de clientes</p>
        </Link>
        {D.DEMO.map((c) => (
          <Link key={c.id} to={`/clientes/${c.id}`} onClick={() => salvarRetorno(numero)}
                className="rounded-3xl bg-slate-900/80 p-7 ring-1 ring-white/10 hover:ring-cyan-400/50">
            <p className="text-[28px] font-semibold">{c.id} · {c.nome} →</p>
            <p className="mt-2 text-[21px] leading-snug text-slate-400">{c.resumo}</p>
          </Link>
        ))}
      </div>
    </Slide>
  )
}

function Arquitetura() {
  return (
    <Slide sobretitulo="Arquitetura e integração" titulo="Pronto para trocar as planilhas pelas APIs reais">
      <Fluxo etapas={[
        { titulo: 'Fontes', texto: 'Bitrix24 · Omie · Zabbix (hoje: exportações no mesmo formato)' },
        { titulo: 'IA', texto: 'Python: fotografias, treino, teste no passado e previsões' },
        { titulo: 'API', texto: 'FastAPI com camada de fontes plugável' },
        { titulo: 'Interface', texto: 'React: painel, cliente 360 e esta apresentação' },
      ]} />
      <div className="mt-10 grid flex-1 grid-cols-[1.3fr_1fr] gap-12">
        <Tabela tamanho="text-[22px]" colunas={['Sistema', 'Endpoints que vamos usar']} linhas={D.INTEGRACAO.map((i) => [<b>{i.sistema}</b>, i.endpoints])} />
        <div className="flex flex-wrap content-start gap-3">
          {D.STACK.flatMap((s) => s.itens).map((i) => <Selo key={i}>{i}</Selo>)}
        </div>
      </div>
    </Slide>
  )
}

function Etica() {
  return (
    <Slide sobretitulo="LGPD, ética e limites" titulo="Feito para ajudar a atender melhor, com os pés no chão">
      <div className="grid grid-cols-2 items-start gap-8">
        <Cartao titulo="Dados">Só dados fictícios. A API não expõe CNPJ, contatos, atendentes nem endereços: minimização desde o protótipo.</Cartao>
        <Cartao titulo="Decisão humana">O motivo é uma hipótese para o time investigar, não um diagnóstico. O objetivo é atender melhor, não pressionar o cliente.</Cartao>
        <Cartao titulo="Viés">B2B cancela mais, então o perfil pesa no risco. Por isso o motivo é sempre um sinal operacional acionável, nunca o perfil.</Cartao>
        <Cartao titulo="Limites">Poucos eventos ({D.MODELO.clientesComPedido} clientes com pedido no treino). A probabilidade é baixa por natureza: o que importa é a ordem da lista.</Cartao>
      </div>
    </Slide>
  )
}

function Processo() {
  return (
    <Slide sobretitulo="Processo criativo" titulo="Primeiro a pergunta certa, depois o algoritmo certo">
      <div className="grid grid-cols-3 items-start gap-6">
        {D.PROCESSO.map((p, i) => (
          <Cartao key={p.etapa} titulo={`${i + 1}. ${p.etapa}`} destaque={p.etapa === 'Insight'}>{p.texto}</Cartao>
        ))}
      </div>
    </Slide>
  )
}

function Impacto() {
  return (
    <Slide sobretitulo="Impacto e próximos passos" titulo="Agir antes do pedido, e medir se funcionou">
      <div className="grid flex-1 grid-cols-[1fr_1.3fr] gap-14">
        <div className="space-y-8">
          <Numero valor={D.CANCELAMENTOS.perdaAnual} rotulo={`por ano em receita perdida no histórico; ${D.CANCELAMENTOS.previsiveis} dos pedidos têm sinal antecipável`} cor="text-red-400" tamanho="text-[80px]" />
          <Cartao destaque titulo="Ordem de grandeza">Se a ação preventiva reverter 1 em cada 5 casos antecipados, a economia chega a centenas de milhares de reais por ano. A premissa deve ser validada com o grupo.</Cartao>
        </div>
        <ol className="space-y-5 text-[26px]">
          {['Registrar a ação tomada e medir a retenção', 'Integração real com Bitrix24, Omie e Zabbix, e tarefas criadas no Bitrix24',
            'Alertas de "quem piorou este mês"', 'Retreinar todo mês; priorizar por receita', 'Criar no Bitrix24 os campos [Sugerido] de motivo e valor'].map((t, i) => (
            <li key={t} className="flex gap-4"><span className="text-cyan-400">{i + 1}.</span>{t}</li>
          ))}
        </ol>
      </div>
    </Slide>
  )
}

function Referencias() {
  return (
    <Slide sobretitulo="Benchmarks e referências" titulo="O que já existe, e o que fazemos diferente">
      <div className="grid flex-1 grid-cols-[1fr_1.2fr] gap-12">
        <div className="space-y-6">
          <Cartao titulo="Customer health score">Prática consagrada em Customer Success (Gainsight, ChurnZero, Totango): pesos definidos à mão. O nosso é <b>aprendido dos dados</b> e já vem com <b>motivo e ação</b>.</Cartao>
          <Cartao titulo="Por que reter">Reichheld (Bain): +5% de retenção pode elevar o lucro de 25% a 95%, conforme o setor.</Cartao>
        </div>
        <ul className="space-y-3 text-[20px] leading-snug text-slate-300">
          {D.REFERENCIAS.map((r) => <li key={r}>• {r}</li>)}
        </ul>
      </div>
    </Slide>
  )
}

function Obrigado() {
  return (
    <div className="relative flex h-full w-full flex-col items-center justify-center overflow-hidden bg-slate-950 text-center text-slate-100">
      <Fundo />
      <MarcaIcone className="relative h-[120px] w-[120px]" />
      <p className="relative mt-8 text-[96px] font-semibold tracking-tight">Obrigado!</p>
      <p className="relative mt-4 text-[32px] text-cyan-300">{MARCA.slogan}</p>
      <p className="relative mt-12 text-[26px] text-slate-400">{MARCA.equipe} · {MARCA.evento}</p>
      {MARCA.integrantes.length > 0 && (
        <p className="relative mt-4 text-[22px] text-slate-300">
          {MARCA.integrantes.map((i) => `${i.nome} (${i.papel})`).join(' · ')}
        </p>
      )}
      <p className="relative mt-3 text-[22px] text-slate-500">github.com/brasilicioh/Desafio-conecta-talentos</p>
    </div>
  )
}

function Mudancas() {
  return (
    <Slide sobretitulo="Apêndice · Modelo" titulo="O que gerou a melhora (cada mudança testada sozinha)">
      <Tabela tamanho="text-[26px]" colunas={['Mudança', 'Efeito no teste no passado']}
              linhas={D.RESULTADOS.mudancas.map((m) => [m.mudanca, <span className="text-cyan-300">{m.efeito}</span>])} />
      <p className="mt-8 text-[24px] text-slate-400">Hipóteses rejeitadas: reduzir para 19 variáveis nos boostings; 14 variáveis novas (tendência de 30 dias, quedas concentradas num ponto, horas fora do ar); peso maior para datas recentes. Nenhuma melhorou o ranking.</p>
    </Slide>
  )
}

export const SLIDES = [
  { id: 'capa', titulo: 'Capa', secao: '1', Conteudo: Capa,
    notas: 'Apresentar a equipe Canudos e o produto Canudo. Uma frase: cruzamos os sinais espalhados para antecipar o cancelamento.' },
  { id: 'problema', titulo: 'O problema', secao: '2', Conteudo: Problema,
    notas: 'Contar a dor com as palavras do desafio: hoje o grupo é reativo. Citar os três sistemas.' },
  { id: 'custo', titulo: 'O custo', secao: '5 (Cancelamentos)', Conteudo: Custo,
    notas: 'R$ 926,6 mil/mês somados nos pedidos, R$ 11,1 mi/ano. Instabilidade é o motivo evitável que mais custa. B2B perde 3x mais contratos.' },
  { id: 'ideia', titulo: 'Nossa ideia', secao: '3', Conteudo: Ideia,
    notas: 'Quatro perguntas: quem, por quê, o que fazer, quem faz. 90 dias é o horizonte que o desafio pede.' },
  { id: 'nome', titulo: 'Por que Canudo?', secao: '—', Conteudo: Nome,
    notas: 'O nome vem da equipe e é uma sigla: cada letra é uma fonte de sinal que cruzamos.' },
  { id: 'dados', titulo: 'Os dados', secao: '4', Conteudo: Dados,
    notas: 'Base fictícia no formato real. Destacar as armadilhas: mostram que a integração foi pensada.' },
  { id: 'sinais', titulo: 'Sinais por motivo', secao: '6.1', Conteudo: Sinais,
    notas: 'Ler a linha da instabilidade (3x quedas, 6x fora do SLA, 8x repetidos) e a de preço (76% com atraso).' },
  { id: 'achados', titulo: 'Três achados', secao: '6.2 a 6.4', Conteudo: Achados,
    notas: 'Um terço é imprevisível, e dizemos isso abertamente. Pedido parcial é alarme. B2B 3x.' },
  { id: 'como-funciona', titulo: 'Como a IA funciona', secao: '7 e 8', Conteudo: ComoFunciona,
    notas: 'Fotografias mensais sem olhar o futuro; Random Forest + Extra Trees + regressão logística; SHAP para explicar. Por que florestas: poucos casos, a média de muitas árvores decora menos.' },
  { id: 'mapa', titulo: 'Como escolhemos o algoritmo', secao: '8', Conteudo: Mapa,
    notas: 'Ponto de skill, sem aprofundar: seguimos o mapa oficial do scikit-learn e medimos cada etapa. Ensembles venceram. Escolha feita em 6 datas e confirmada nas 4 guardadas.' },
  { id: 'acoes', titulo: 'Do risco à ação', secao: '12', Conteudo: Acoes,
    notas: 'Mostrar que cada time sabe o que fazer. As regras são editáveis pelo negócio, sem retreinar.' },
  { id: 'resultados', titulo: 'Resultados', secao: '9', Conteudo: Resultados,
    notas: '40% → 49% → 62% no top 10%. +15 pedidos sobre o v5, IC95% +1 a +27. Lift ~6x, 60% da receita perdida no topo. Falar dos ~4 em 10 que escapam antes que perguntem.' },
  { id: 'exemplo', titulo: 'Exemplo 25/05', secao: '9 (exemplo)', Conteudo: Exemplo,
    notas: '4658 era invisível no v4 e ficou em 2º no v6; 2480 e 6366 subiram muito. Nenhuma versão vence caso a caso: o ganho aparece na soma das 10 datas. Os 4 pedidos abertos estão em alto ou crítico, e o motivo bate.' },
  { id: 'hoje', titulo: 'Hoje (31/08/2026)', secao: '10', Conteudo: Hoje,
    notas: 'Números ao vivo da API (ou do fallback). 92 clientes, R$ 1,02 mi/mês. Suporte e NOC têm 2/3 da receita em risco.' },
  { id: 'demo', titulo: 'Demonstração', secao: '11 e 13', Conteudo: Demo,
    notas: 'Painel → filtrar por rede → cliente 1282 (gráfico, ponto cancelado em maio) → 4706 (pedido aberto). Voltar pelo botão "Voltar à apresentação".' },
  { id: 'arquitetura', titulo: 'Arquitetura e integração', secao: '14 e 15', Conteudo: Arquitetura,
    notas: 'Três projetos independentes. A camada de fontes da API troca as planilhas pelas APIs reais sem mudar telas.' },
  { id: 'etica', titulo: 'LGPD, ética e limites', secao: '16', Conteudo: Etica,
    notas: 'Minimização de dados, decisão humana, cuidado com viés, limites do modelo.' },
  { id: 'processo', titulo: 'Processo criativo', secao: '17', Conteudo: Processo,
    notas: 'Exigido no regulamento. Duas viradas: primeiro a formulação (v5), depois o algoritmo escolhido com método (v6).' },
  { id: 'impacto', titulo: 'Impacto e próximos passos', secao: '19', Conteudo: Impacto,
    notas: 'Estimativa, não promessa: deixar a premissa explícita. Fechar o ciclo medindo a retenção.' },
  { id: 'referencias', titulo: 'Benchmarks e referências', secao: '18', Conteudo: Referencias,
    notas: 'Exigido no regulamento. Diferencial em relação ao health score tradicional: aprendido dos dados e com ação.' },
  { id: 'obrigado', titulo: 'Obrigado', secao: '—', Conteudo: Obrigado, notas: 'Abrir para perguntas. Usar o apêndice e o guia (seção 20) para respostas.' },
  { id: 'mudancas', titulo: 'Apêndice: o que mudou no modelo', secao: '9', Conteudo: Mudancas, apendice: true,
    notas: 'Usar se perguntarem o que mudou entre as versões ou se houve teste de hipóteses.' },
]
