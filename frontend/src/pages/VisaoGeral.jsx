import { Link } from 'react-router-dom'
import { Erro } from '../components/Estado.jsx'
import Kpi from '../components/Kpi.jsx'
import { api } from '../lib/api.js'
import { brl, brlCompacto, pct } from '../lib/formato.js'
import { useApi } from '../lib/useApi.js'

const criarFiltro = (params) => {
  const qs = new URLSearchParams(params)
  return `/clientes?${qs.toString()}`
}

export default function VisaoGeral() {
  const resumo = useApi(api.resumo)
  const urgentes = useApi(() => api.clientes({ ordenar: 'perda_esperada', limite: 5 }), [])
  const r = resumo.dados

  return (
    <div className="space-y-8">
      <section>
        <p className="text-sm text-cyan-300">Visão geral</p>
        <h1 className="mt-1 text-3xl font-semibold tracking-tight">Os sinais que pedem ação agora</h1>
      </section>

      {resumo.erro && <Erro erro={resumo.erro} />}
      {r && (
        <>
          <section className="grid gap-4 md:grid-cols-4">
            <Kpi rotulo="Receita mensal em risco" valor={brlCompacto(r.receita_em_risco)} destaque="text-red-400"
                 detalhe={`${pct(r.receita_em_risco / r.receita_mensal_total)} da carteira`} />
            <Kpi rotulo="Clientes em risco" valor={r.por_nivel.crítico + r.por_nivel.alto}
                 detalhe={`${r.por_nivel.crítico} críticos · ${r.por_nivel.alto} altos`} />
            <Kpi rotulo="Perda esperada em 12 meses" valor={brlCompacto(r.perda_esperada_anual)} />
            <Link to={criarFiltro({ pedido: 'aberto' })} className="block">
              <Kpi rotulo="Pedidos já abertos" valor={r.pedidos_em_andamento}
                   destaque="text-cyan-300" detalhe="Ver clientes com pedido em andamento" />
            </Link>
          </section>

          <section className="grid gap-4 md:grid-cols-2">
            <div className="cartao p-5">
              <p className="mb-3 text-xs uppercase tracking-wide text-slate-400">Por motivo</p>
              <div className="space-y-2">
                {r.por_motivo.map((grupo) => (
                  <Link key={grupo.nome} to={criarFiltro({ motivo: grupo.nome })}
                        className="flex items-center gap-3 rounded-lg px-2 py-2 text-sm hover:bg-white/5">
                    <span className="w-44 truncate">{grupo.nome}</span>
                    <span className="h-2 flex-1 rounded bg-white/5">
                      <span className="block h-2 rounded bg-cyan-400/70"
                            style={{ width: `${(grupo.clientes / Math.max(...r.por_motivo.map((x) => x.clientes))) * 100}%` }} />
                    </span>
                    <span className="w-20 text-right text-xs text-slate-400 tabular-nums">{grupo.clientes} clientes</span>
                  </Link>
                ))}
              </div>
            </div>

            <div className="cartao p-5">
              <p className="mb-3 text-xs uppercase tracking-wide text-slate-400">Quem deve agir</p>
              <div className="space-y-2">
                {r.por_time.map((grupo) => (
                  <Link key={grupo.nome} to={criarFiltro({ time: grupo.nome })}
                        className="flex items-center gap-3 rounded-lg px-2 py-2 text-sm hover:bg-white/5">
                    <span className="w-44 truncate">{grupo.nome}</span>
                    <span className="h-2 flex-1 rounded bg-white/5">
                      <span className="block h-2 rounded bg-cyan-400/70"
                            style={{ width: `${(grupo.clientes / Math.max(...r.por_time.map((x) => x.clientes))) * 100}%` }} />
                    </span>
                    <span className="w-20 text-right text-xs text-slate-400 tabular-nums">{grupo.clientes} clientes</span>
                  </Link>
                ))}
              </div>
            </div>
          </section>
        </>
      )}

      <section>
        <div className="mb-3 flex items-end justify-between">
          <div>
            <p className="text-xs uppercase tracking-wide text-slate-400">Prioridade</p>
            <h2 className="mt-1 text-xl font-semibold">5 clientes com maior perda esperada</h2>
          </div>
          <Link to="/clientes?ordenar=perda_esperada" className="text-sm text-cyan-300 hover:text-cyan-200">Ver todos</Link>
        </div>
        {urgentes.erro && <Erro erro={urgentes.erro} />}
        {urgentes.dados && (
          <div className="grid gap-3 md:grid-cols-5">
            {urgentes.dados.itens.map((cliente) => (
              <Link key={cliente.id} to={`/clientes/${cliente.id}`}
                    className="cartao p-4 transition hover:-translate-y-0.5 hover:ring-cyan-400/40">
                <p className="text-xs text-slate-500">{cliente.id}</p>
                <p className="mt-1 font-medium leading-tight">{cliente.nome}</p>
                <p className="mt-4 text-xl font-semibold tabular-nums text-red-300">{brl(cliente.perda_esperada_anual)}</p>
                <p className="mt-1 text-xs text-slate-400">perda esperada / 12 meses</p>
              </Link>
            ))}
          </div>
        )}
      </section>
    </div>
  )
}
