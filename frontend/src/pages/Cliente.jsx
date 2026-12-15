import { Link, useParams } from 'react-router-dom'
import BarrasMensais from '../components/BarrasMensais.jsx'
import { MotivoBadge, NivelBadge, PedidoBadge } from '../components/Badges.jsx'
import { Carregando, Erro } from '../components/Estado.jsx'
import { api } from '../lib/api.js'
import { brl, COR_TEXTO_NIVEL, dataBR, pct } from '../lib/formato.js'
import { useApi } from '../lib/useApi.js'

function Info({ rotulo, valor }) {
  return (
    <div>
      <dt className="text-xs text-slate-500">{rotulo}</dt>
      <dd className="text-sm">{valor ?? '—'}</dd>
    </div>
  )
}

function Lista({ titulo, itens, vazio, render }) {
  return (
    <div className="cartao p-5">
      <p className="mb-3 text-xs uppercase tracking-wide text-slate-400">{titulo}</p>
      {itens?.length ? <ul className="space-y-2 text-sm">{itens.map(render)}</ul> : <p className="text-sm text-slate-500">{vazio}</p>}
    </div>
  )
}

export default function Cliente() {
  const { id } = useParams()
  const { dados: c, erro, carregando } = useApi(() => api.cliente(id), [id])
  const hist = useApi(() => api.historico(id), [id])
  const ev = useApi(() => api.eventos(id), [id])

  if (carregando) return <Carregando />
  if (erro) return <Erro erro={erro} />
  const e = ev.dados

  return (
    <div className="space-y-6">
      <Link to="/" className="text-sm text-slate-400 hover:text-slate-200">← voltar</Link>

      <section className="flex flex-wrap items-start gap-6">
        <div className="flex-1">
          <div className="flex flex-wrap items-center gap-3">
            <h1 className="text-3xl font-semibold tracking-tight">{c.nome}</h1>
            <NivelBadge nivel={c.nivel} />
            {c.pedido_em_andamento && <PedidoBadge />}
          </div>
          <p className="mt-1 text-slate-400">
            {c.segmento} · {c.area} · {c.municipio}/{c.uf} · {c.pontos_ativos} pontos ativos · {brl(c.receita_mensal)}/mês
          </p>
        </div>
        <div className="cartao px-6 py-4 text-center">
          <p className="text-xs text-slate-400">Score de risco</p>
          <p className={`text-5xl font-semibold tabular-nums ${COR_TEXTO_NIVEL[c.nivel]}`}>{c.score.toFixed(0)}</p>
          <p className="text-xs text-slate-500">chance de pedido em 90 dias: {pct(c.probabilidade)}</p>
        </div>
      </section>

      <section className="grid gap-4 md:grid-cols-3">
        <div className="cartao p-5 md:col-span-2">
          <div className="mb-3 flex items-center gap-2">
            <p className="text-xs uppercase tracking-wide text-slate-400">Por que está em risco</p>
            <MotivoBadge motivo={c.motivo} />
          </div>
          <ul className="space-y-2">
            {c.fatores.length ? c.fatores.map((f) => <li key={f} className="text-sm">• {f}</li>)
              : <li className="text-sm text-slate-500">Sem sinal operacional forte.</li>}
          </ul>
        </div>
        <div className="cartao bg-cyan-500/10 p-5 ring-cyan-400/30">
          <p className="text-xs uppercase tracking-wide text-cyan-300">Ação sugerida · {c.time_responsavel}</p>
          <p className="mt-2 font-medium">{c.acao_sugerida}</p>
        </div>
      </section>

      {hist.dados && (
        <section className="grid gap-4 md:grid-cols-4">
          <BarrasMensais meses={hist.dados.meses} campo="quedas" titulo="Quedas/instabilidades por mês (Zabbix)" cor="bg-sky-400" />
          <BarrasMensais meses={hist.dados.meses} campo="chamados" titulo="Chamados por mês (Bitrix24)" cor="bg-violet-400" />
          <BarrasMensais meses={hist.dados.meses} campo="chamados_fora_sla" titulo="Chamados fora do SLA" cor="bg-red-400" />
          <BarrasMensais meses={hist.dados.meses} campo="titulos_atrasados" titulo="Títulos pagos com atraso (Omie)" cor="bg-yellow-400" />
        </section>
      )}

      {e && (
        <section className="grid gap-4 md:grid-cols-2">
          <Lista titulo="Chamados recentes" itens={e.chamados.slice(0, 8)} vazio="Nenhum chamado."
                 render={(x) => (
                   <li key={x.protocolo} className="flex gap-3">
                     <span className="w-20 shrink-0 text-slate-500">{dataBR(x.data)}</span>
                     <span className="flex-1">{x.problema} <span className="text-slate-500">· {x.ponto}</span></span>
                     {x.fora_sla && <span className="text-xs text-red-300">fora do SLA</span>}
                     {x.repetido && <span className="text-xs text-violet-300">repetido</span>}
                   </li>
                 )} />
          <Lista titulo="Quedas recentes" itens={e.quedas.slice(0, 8)} vazio="Nenhuma queda."
                 render={(x, i) => (
                   <li key={i} className="flex gap-3">
                     <span className="w-20 shrink-0 text-slate-500">{dataBR(x.inicio)}</span>
                     <span className="flex-1">{x.tipo}</span>
                     <span className={`text-xs ${x.severidade >= 4 ? 'text-red-300' : 'text-slate-400'}`}>sev. {x.severidade}</span>
                     <span className="w-16 text-right text-xs text-slate-400">{x.duracao_min ?? '—'} min</span>
                   </li>
                 )} />
          <Lista titulo="Títulos (Omie)" itens={e.titulos.slice(0, 6)} vazio="Nenhum título."
                 render={(x, i) => (
                   <li key={i} className="flex gap-3">
                     <span className="w-20 shrink-0 text-slate-500">{dataBR(x.vencimento + 'T12:00')}</span>
                     <span className="flex-1">{brl(x.valor)}</span>
                     <span className={`text-xs ${x.dias_atraso > 5 ? 'text-yellow-300' : 'text-slate-400'}`}>
                       {x.status}{x.dias_atraso > 0 ? ` · ${x.dias_atraso} dias de atraso` : ''}
                     </span>
                   </li>
                 )} />
          <Lista titulo="Pedidos de cancelamento" itens={e.pedidos_cancelamento} vazio="Nenhum pedido anterior."
                 render={(x, i) => (
                   <li key={i} className="flex gap-3">
                     <span className="w-20 shrink-0 text-slate-500">{dataBR(x.data)}</span>
                     <span className="flex-1">{x.tipo} · {x.motivo}</span>
                     <span className="text-xs text-slate-400">{x.etapa}</span>
                   </li>
                 )} />
        </section>
      )}

      <section className="cartao p-5">
        <p className="mb-3 text-xs uppercase tracking-wide text-slate-400">Contrato</p>
        <dl className="grid grid-cols-2 gap-4 md:grid-cols-4">
          <Info rotulo="Empresa do grupo" valor={c.empresa_grupo} />
          <Info rotulo="Tipo de contrato" valor={c.tipo_contrato} />
          <Info rotulo="SLA base" valor={c.sla_base} />
          <Info rotulo="Vigência até" valor={c.vigencia_fim && dataBR(c.vigencia_fim + 'T12:00')} />
          <Info rotulo="Cliente desde" valor={c.cliente_desde && dataBR(c.cliente_desde + 'T12:00')} />
          <Info rotulo="Pontos (ativos / capacidade)" valor={`${c.pontos_ativos} / ${c.capacidade_pontos}`} />
          <Info rotulo="Prioridade no suporte" valor={c.prioridade_suporte} />
          <Info rotulo="Trazido por" valor={c.cadastrado_por} />
        </dl>
      </section>
    </div>
  )
}
