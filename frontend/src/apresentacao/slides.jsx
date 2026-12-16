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
      <p className="relative mt-6 text-[26px] text-slate-400">
        {MARCA.letras.map(([l, resto], i) => (
          <span key={l}><b className="text-cyan-400">{l}</b>{resto}{i < MARCA.letras.length - 2 ? ', ' : i === MARCA.letras.length - 2 ? ' e ' : ''}</span>
        ))}
      </p>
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
    <Slide sobretitulo="Nossa solução" titulo="De reativo para preventivo: olhar todo cliente, todo mês, 90 dias à frente">
      <div className="grid grid-cols-4 items-start gap-6">
        {itens.map(([t, x], i) => <Cartao key={t} titulo={t} destaque={i === 0}>{x}</Cartao>)}
      </div>
      <p className="mt-8 text-[26px] text-slate-300">Prioriza também por <b className="text-cyan-300">dinheiro</b>: receita em jogo e perda esperada de cada cliente.</p>
    </Slide>
  )
}

function Dados() {
  return (
    <Slide sobretitulo="Os dados" titulo={`Três sistemas (Bitrix24, Omie e Zabbix): 8 tabelas e ${D.BASE.registros} registros em 2 anos`}>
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
        { titulo: 'Explicação', texto: 'Quanto cada grupo de sinais pesou na nota do cliente (SHAP) → motivo, frases, ação e time' },
      ]} />
      <div className="mt-10 grid flex-1 grid-cols-[1fr_1fr] gap-12">
        <div>
          <p className="mb-5 text-[22px] uppercase tracking-wider text-slate-400">Peso de cada família no modelo</p>
          <Barras itens={D.MODELO.familias.map((f) => ({ rotulo: f.rotulo, valor: f.valor, texto: `${f.valor}%` }))} largura="w-[300px]" />
        </div>
        <Cartao titulo="Por que florestas?">Só {D.MODELO.clientesComPedido} clientes pediram cancelamento. Com tão poucos casos, a média de centenas de árvores independentes erra menos que o boosting e a rede neural, que decoram os exemplos.</Cartao>
      </div>
    </Slide>
  )
}

function Mapa() {
  const m = D.MAPA
  return (
    <Slide sobretitulo="Como a IA funciona" titulo="Como escolhemos o algoritmo: o mapa oficial do scikit-learn, etapa por etapa">
      <div className="grid flex-1 grid-cols-[1.25fr_1fr] gap-10">
        <div className="flex flex-col">
          <div className="rounded-2xl bg-white p-3">
            <img src="/mapa-scikit-learn.svg" alt="Trecho de classificação do mapa Choosing the right estimator, do scikit-learn" className="w-full" />
          </div>
          <p className="mt-3 text-[18px] text-slate-400">
            Trecho de classificação do mapa "Choosing the right estimator" (scikit-learn, licença BSD):{' '}
            <a href="https://scikit-learn.org/stable/machine_learning_map.html" target="_blank" rel="noreferrer"
               className="text-cyan-300 underline decoration-cyan-300/40 underline-offset-4 hover:decoration-cyan-300">
              scikit-learn.org/stable/machine_learning_map.html
            </a>
          </p>
          <p className="mt-4 text-[22px] leading-snug text-slate-300">
            Escolha feita em 6 datas do passado; as 4 últimas ficaram guardadas para conferir no fim: <b className="text-cyan-300">{D.RESULTADOS.confirmacao.v6}</b> acertos contra {D.RESULTADOS.confirmacao.v5} do v5.
          </p>
        </div>
        <Tabela tamanho="text-[21px]" colunas={['Testamos cada etapa', 'Acertos*', '']}
                linhas={m.etapas.map((e) => [
                  e.destaque ? <b className="text-cyan-300">{e.etapa}</b> : e.etapa,
                  e.destaque ? <b className="text-cyan-300">{e.acertos}</b> : e.acertos,
                  e.destaque ? <b className="text-cyan-300">{e.veredito}</b> : <span className="text-slate-400">{e.veredito}</span>,
                ])} />
      </div>
      <p className="mt-2 text-right text-[16px] text-slate-500">* pedidos no top 10% da lista, período de escolha. Referência: modelo anterior (v5) com {m.referenciaV5}.</p>
    </Slide>
  )
}
function Acoes() {
  return (
    <Slide sobretitulo="Do risco à ação" titulo="Cada motivo vira uma ação e um time responsável">
      <Tabela tamanho="text-[25px]" colunas={['Motivo', 'Time', 'Ação sugerida']}
              linhas={D.ACOES.map((a) => [<b>{a.motivo}</b>, <span className="text-cyan-300">{a.time}</span>, a.acao])} />
      <p className="mt-8 text-[24px] text-slate-400">A ação é uma regra do negócio por motivo (editável sem retreinar o modelo) e um ponto de partida: o time ajusta e registra o que fez. O que muda por cliente são os números citados, ex.: "{D.EXEMPLO_FRASE}".</p>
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
          <Cartao destaque titulo="Prova na data de corte" className="mt-6 !p-6 [&>div]:!text-[22px]">
            Os <b>{D.VALIDACAO.pedidosAbertos} clientes</b> que já tinham pedido cancelamento em 31/08 estão em alto ou crítico, e o motivo bate:{' '}
            {D.VALIDACAO.casos.map((c) => `${c.cliente} (sistema: ${c.sistema}; cliente: ${c.cliente_disse})`).join(' · ')}.
          </Cartao>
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
      <p className="relative mt-8 text-[30px] text-cyan-300">{MARCA.site}</p>
      <p className="relative mt-2 text-[22px] text-slate-500">{MARCA.repositorio}</p>
    </div>
  )
}

// Roteiro para ~10 minutos (tempos nas notas). Versão curta (~6 min): pule 3, 7, 14, 15 e 16.
export const SLIDES = [
  { id: 'capa', titulo: 'Capa', secao: '1', Conteudo: Capa,
    notas: '(20 s) Somos a equipe Canudos e este é o Canudo. Cada letra é uma fonte de sinal que cruzamos.' },
  { id: 'problema', titulo: 'O problema', secao: '2', Conteudo: Problema,
    notas: '(40 s) Hoje o grupo só descobre que o cliente quer sair quando o pedido chega. Os sinais existem antes, mas estão espalhados em três sistemas e ninguém cruza a tempo.' },
  { id: 'custo', titulo: 'O custo', secao: '5 (Cancelamentos)', Conteudo: Custo,
    notas: '(30 s) R$ 11,1 mi por ano em receita perdida nos pedidos. Instabilidade é o motivo evitável que mais custa.' },
  { id: 'ideia', titulo: 'Nossa solução', secao: '3', Conteudo: Ideia,
    notas: '(30 s) Todo mês, para cada cliente: quem está em risco nos próximos 90 dias, por quê, o que fazer e qual time faz.' },
  { id: 'dados', titulo: 'Os dados', secao: '4', Conteudo: Dados,
    notas: '(30 s) Bitrix24 (CRM: clientes, pontos, chamados, faturamento, pedidos), Omie (financeiro: títulos) e Zabbix (monitoramento: quedas). Tratamos as armadilhas: datas em 3 formatos, pares do Zabbix, ligação pelo CNPJ.' },
  { id: 'sinais', titulo: 'Sinais por motivo', secao: '6.1', Conteudo: Sinais,
    notas: '(30 s) Cada motivo deixa um rastro diferente. Instabilidade: quedas e chamados fora do SLA. Preço: atraso no pagamento.' },
  { id: 'achados', titulo: 'Três achados', secao: '6.2 a 6.4', Conteudo: Achados,
    notas: '(30 s) Um terço dos pedidos é encerramento de unidade, sem sinal: dizemos isso abertamente. Quem já cancelou um ponto tem 8x mais chance de pedir de novo.' },
  { id: 'como-funciona', titulo: 'Como a IA funciona', secao: '7 e 8', Conteudo: ComoFunciona,
    notas: '(45 s) Uma fotografia de cada cliente por mês, só com o que se sabia naquele dia. O modelo aprende com o que aconteceu depois. Três modelos votam juntos. Para cada cliente, medimos quanto cada grupo de sinais pesou: isso vira o motivo.' },
  { id: 'mapa', titulo: 'Como escolhemos o algoritmo', secao: '8', Conteudo: Mapa,
    notas: '(30 s) Não escolhemos por moda: seguimos o mapa oficial do scikit-learn e testamos cada etapa no mesmo teste. As florestas venceram. E a escolha foi confirmada num período que ficou guardado.' },
  { id: 'resultados', titulo: 'Resultados', secao: '9', Conteudo: Resultados,
    notas: '(45 s) Testamos no passado: dos pedidos que aconteceram, 62% estavam nos 10% do topo da nossa lista (a primeira versão pegava 40%). +15 pedidos sobre a versão anterior, com intervalo de confiança. 60% da receita perdida estava no topo. E 4 em 10 ainda escapam: parte não deixa sinal.' },
  { id: 'hoje', titulo: 'Hoje (31/08/2026)', secao: '10', Conteudo: Hoje,
    notas: '(30 s) Números ao vivo da API. R$ 1 mi por mês em 92 clientes. Suporte e NOC têm dois terços da receita em risco. Os 4 clientes que já pediram cancelamento estão em alto ou crítico, e o motivo bate.' },
  { id: 'acoes', titulo: 'Do risco à ação', secao: '12', Conteudo: Acoes,
    notas: '(20 s) Cada motivo vira uma ação e um time. A ação é um ponto de partida; o time decide e registra o que fez.' },
  { id: 'demo', titulo: 'Demonstração', secao: '11 e 13', Conteudo: Demo,
    notas: '(2–3 min) Painel → filtrar por rede → cliente 1282 (gráfico, pedido de cancelamento de um ponto em maio) → Registrar tratativa → Times (fila por receita). Voltar pelo botão "Voltar à apresentação".' },
  { id: 'arquitetura', titulo: 'Arquitetura e integração', secao: '14 e 15', Conteudo: Arquitetura,
    notas: '(30 s) Três projetos independentes. Hoje lê as planilhas; a API já tem a camada para trocar pelas APIs reais do Bitrix24, Omie e Zabbix sem mudar as telas.' },
  { id: 'etica', titulo: 'LGPD, ética e limites', secao: '16', Conteudo: Etica,
    notas: '(20 s) Dados fictícios, sem CNPJ nem contatos na API. O sistema sugere; quem decide é a pessoa do time.' },
  { id: 'processo', titulo: 'Processo criativo', secao: '17', Conteudo: Processo,
    notas: '(30 s) Exigido no regulamento. Duas viradas: primeiro a pergunta certa (90 dias, rótulo limpo), depois o algoritmo escolhido com método.' },
  { id: 'impacto', titulo: 'Impacto e próximos passos', secao: '19', Conteudo: Impacto,
    notas: '(20 s) Estimativa, não promessa. Próximo passo: medir a retenção de quem recebeu ação.' },
  { id: 'referencias', titulo: 'Benchmarks e referências', secao: '18', Conteudo: Referencias,
    notas: '(15 s) Exigido no regulamento. Diferença para o health score tradicional: aprendido dos dados e com motivo e ação.' },
  { id: 'obrigado', titulo: 'Obrigado', secao: '—', Conteudo: Obrigado, notas: 'Abrir para perguntas. Respostas prontas no APRESENTACAO.md, seção 20.' },
]
