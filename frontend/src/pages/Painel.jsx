import { useEffect } from 'react'
import { Link, useLocation, useSearchParams } from 'react-router-dom'
import { MotivoBadge, NivelBadge, PedidoBadge } from '../components/Badges.jsx'
import { Carregando, Erro } from '../components/Estado.jsx'
import Kpi from '../components/Kpi.jsx'
import { api } from '../lib/api.js'
import { brl, brlCompacto, NIVEIS, pct, COR_TEXTO_NIVEL } from '../lib/formato.js'
import { CHAVE_FILTROS } from '../lib/filtros.js'
import { useApi } from '../lib/useApi.js'

const ORDENS = { score: 'Maior risco', perda_esperada: 'Maior perda esperada', receita: 'Maior receita' }
const POR_PAGINA = 50


export default function Painel() {
  const [params, setParams] = useSearchParams()
  const niveisDaUrl = params.getAll('nivel')
  const niveis = niveisDaUrl.length ? niveisDaUrl : ['crítico', 'alto']
  const motivo = params.get('motivo') ?? ''
  const time = params.get('time') ?? ''
  const ordenar = params.get('ordenar') ?? 'score'
  const busca = params.get('busca') ?? ''
  const pedido = params.get('pedido') ?? ''
  const pagina = Math.max(1, Number(params.get('pagina')) || 1)
  const { search } = useLocation()
  useEffect(() => {
    try { sessionStorage.setItem(CHAVE_FILTROS, search) } catch { /* sem armazenamento */ }
  }, [search])

  const resumo = useApi(api.resumo)
  // "Pedido aberto" é filtrado aqui no front: nesse caso busca a lista inteira de uma vez (são poucos clientes).
  const lista = useApi(
    () => api.clientes(pedido === 'aberto'
      ? { nivel: niveis, motivo, time, ordenar, busca, limite: 1000 }
      : { nivel: niveis, motivo, time, ordenar, busca, limite: POR_PAGINA, offset: (pagina - 1) * POR_PAGINA }),
    [niveis.join(), motivo, time, ordenar, busca, pedido, pagina],
  )
  const r = resumo.dados
  const dadosLista = lista.dados ? {
    ...lista.dados,
    itens: pedido === 'aberto'
      ? lista.dados.itens.filter((cliente) => cliente.pedido_em_andamento)
      : lista.dados.itens,
  } : null

  // Mudar qualquer filtro volta para a página 1. A busca troca o endereço sem empilhar o histórico a cada letra.
  const definir = (chave, valor, opcoes) => {
    setParams((atuais) => {
      const proximos = new URLSearchParams(atuais)
      if (valor) proximos.set(chave, valor)
      else proximos.delete(chave)
      if (chave !== 'pagina') proximos.delete('pagina')
      return proximos
    }, opcoes)
  }
  const irPara = (numero) => {
    definir('pagina', numero > 1 ? String(numero) : '')
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }
  const alternar = (nivel) => {
    setParams((atuais) => {
      const proximos = new URLSearchParams(atuais)
      const atuaisNiveis = proximos.getAll('nivel').length ? proximos.getAll('nivel') : niveis
      const novaLista = atuaisNiveis.includes(nivel)
        ? atuaisNiveis.filter((item) => item !== nivel)
        : [...atuaisNiveis, nivel]
      proximos.delete('nivel')
      proximos.delete('pagina')
      novaLista.forEach((item) => proximos.append('nivel', item))
      return proximos
    })
  }
  const setMotivo = (valor) => definir('motivo', valor)
  const setTime = (valor) => definir('time', valor)
  const setBusca = (valor) => definir('busca', valor, { replace: true })
  const setOrdenar = (valor) => definir('ordenar', valor)

  return (
    <div className="space-y-8">
      <section>
        <h1 className="text-3xl font-semibold tracking-tight">Clientes em risco de cancelamento</h1>
        <p className="mt-1 text-slate-400">Quem pode pedir cancelamento nos próximos 90 dias, por quê e o que cada time deve fazer.</p>
      </section>

      {resumo.erro && <Erro erro={resumo.erro} />}
      {r && (
        <section className="grid gap-4 md:grid-cols-4">
          <Kpi rotulo="Receita mensal em risco" valor={brlCompacto(r.receita_em_risco)} destaque="text-red-400"
               detalhe={`${pct(r.receita_em_risco / r.receita_mensal_total)} da carteira · clientes alto + crítico`} />
          <Kpi rotulo="Clientes em risco" valor={r.por_nivel['crítico'] + r.por_nivel.alto}
               detalhe={`${r.por_nivel['crítico']} críticos · ${r.por_nivel.alto} altos · de ${r.total_clientes} ativos`} />
          <Kpi rotulo="Perda esperada em 12 meses" valor={brlCompacto(r.perda_esperada_anual)}
               detalhe="Soma de probabilidade × receita anual" />
          <Kpi rotulo="Pedidos já abertos" valor={r.pedidos_em_andamento} destaque="text-fuchsia-300"
               detalhe="Clientes ativos com pedido de cancelamento em andamento" />
        </section>
      )}

      {r && (
        <section className="grid gap-4 md:grid-cols-2">
          {[['Por que estão em risco', r.por_motivo, setMotivo, motivo], ['Quem deve agir', r.por_time, setTime, time]].map(
            ([titulo, grupos, set, atual]) => {
              const maximo = Math.max(...grupos.map((g) => g.clientes), 1)
              return (
                <div key={titulo} className="cartao p-4 sm:p-5">
                  <p className="mb-4 text-xs uppercase tracking-wide text-slate-400">{titulo} · alto + crítico</p>
                  <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">
                    {grupos.map((g) => (
                      <button key={g.nome} type="button" onClick={() => set(atual === g.nome ? '' : g.nome)}
                              title={g.nome}
                              className={`min-w-0 rounded-lg px-2 py-2 text-left text-sm hover:bg-white/5 ${atual === g.nome ? 'bg-cyan-400/10 ring-1 ring-cyan-400/40' : ''}`}>
                        <span className="block h-8 text-xs leading-4 text-slate-300">{g.nome}</span>
                        <span className="mt-2 flex h-24 items-end rounded-md bg-white/5">
                          <span className="block w-full rounded-t-md bg-cyan-400/75"
                                style={{ height: `${(g.clientes / maximo) * 100}%` }} />
                        </span>
                        <span className="mt-2 flex items-end justify-between gap-1 text-xs tabular-nums">
                          <strong className="text-base text-slate-100">{g.clientes}</strong>
                          <span className="max-w-20 text-right text-[10px] leading-tight text-slate-400">
                            {brlCompacto(g.receita_mensal)}/mês
                          </span>
                        </span>
                      </button>
                    ))}
                  </div>
                </div>
              )
            },
          )}
        </section>
      )}

      <section className="space-y-3">
        <div className="flex flex-wrap items-center gap-2">
          {NIVEIS.map((n) => (
            <button key={n} onClick={() => alternar(n)}
                    className={`rounded-full px-3 py-1 text-sm capitalize ring-1 ring-white/15 ${niveis.includes(n) ? 'bg-white/15' : 'text-slate-400'}`}>
              <span className={COR_TEXTO_NIVEL[n]}>●</span> {n} {r && <span className="text-slate-500">{r.por_nivel[n]}</span>}
            </button>
          ))}
          {(motivo || time) && (
            <button onClick={() => { setMotivo(''); setTime(''); setParams((atuais) => { const proximos = new URLSearchParams(atuais); proximos.delete('pedido'); return proximos }) }} className="rounded-full bg-cyan-400/15 px-3 py-1 text-sm text-cyan-300">
              {[motivo, time].filter(Boolean).join(' · ')} ✕
            </button>
          )}
          <input value={busca} onChange={(e) => setBusca(e.target.value)} placeholder="Buscar por nome, município ou ID"
                 className="ml-auto w-64 rounded-lg bg-slate-900 px-3 py-1.5 text-sm ring-1 ring-white/10 placeholder:text-slate-500 focus:outline-none focus:ring-cyan-400/50" />
          <select value={ordenar} onChange={(e) => setOrdenar(e.target.value)}
                  className="rounded-lg bg-slate-900 px-3 py-1.5 text-sm ring-1 ring-white/10">
            {Object.entries(ORDENS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </select>
        </div>

        {lista.carregando && <Carregando />}
        {lista.erro && <Erro erro={lista.erro} />}
        {dadosLista && (
          <div className="cartao overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="text-xs uppercase text-slate-500">
                <tr className="border-b border-white/10">
                  <th className="px-4 py-3">Cliente</th>
                  <th className="px-4 py-3">Score</th>
                  <th className="px-4 py-3">Motivo</th>
                  <th className="px-4 py-3">Por quê</th>
                  <th className="px-4 py-3">Quem age</th>
                  <th className="px-4 py-3 text-right">Receita/mês</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/5">
                {dadosLista.itens.map((c) => (
                  <tr key={c.id} className="hover:bg-white/[0.03]">
                    <td className="px-4 py-3">
                      <Link to={`/clientes/${c.id}`} className="font-medium hover:text-cyan-300">{c.nome}</Link>
                      <div className="mt-0.5 flex items-center gap-2 text-xs text-slate-500">
                        {c.segmento} · {c.area} · {c.municipio}/{c.uf} {c.pedido_em_andamento && <PedidoBadge />}
                      </div>
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-2">
                        <span className={`text-lg font-semibold tabular-nums ${COR_TEXTO_NIVEL[c.nivel]}`}>{c.score.toFixed(0)}</span>
                        <NivelBadge nivel={c.nivel} />
                      </div>
                    </td>
                    <td className="px-4 py-3"><MotivoBadge motivo={c.motivo} /></td>
                    <td className="max-w-sm px-4 py-3 text-slate-300">{c.fatores[0]?.split(': ').slice(1).join(': ') ?? '—'}</td>
                    <td className="px-4 py-3 text-slate-300">{c.time_responsavel}</td>
                    <td className="px-4 py-3 text-right tabular-nums">{brl(c.receita_mensal)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            {pedido === 'aberto' ? (
              <p className="border-t border-white/10 px-4 py-2 text-xs text-slate-500">
                {dadosLista.itens.length} {dadosLista.itens.length === 1 ? 'cliente' : 'clientes'} com pedido aberto
              </p>
            ) : (
              <Paginacao pagina={pagina} total={dadosLista.total} visiveis={dadosLista.itens.length} irPara={irPara} />
            )}
          </div>
        )}
      </section>
    </div>
  )
}

function Paginacao({ pagina, total, visiveis, irPara }) {
  const paginas = Math.max(1, Math.ceil(total / POR_PAGINA))
  const inicio = total ? (pagina - 1) * POR_PAGINA + 1 : 0
  const botao = 'rounded-lg px-3 py-1.5 ring-1 ring-white/10 hover:bg-white/5 disabled:cursor-not-allowed disabled:opacity-40'
  return (
    <div className="flex flex-wrap items-center justify-between gap-3 border-t border-white/10 px-4 py-3 text-xs text-slate-400">
      <span className="tabular-nums">Mostrando {inicio}–{inicio + visiveis - 1 < inicio ? inicio : inicio + visiveis - 1} de {total}</span>
      {paginas > 1 && (
        <div className="flex items-center gap-2">
          <button type="button" className={botao} disabled={pagina <= 1} onClick={() => irPara(pagina - 1)}>← Anterior</button>
          <span className="tabular-nums">Página {pagina} de {paginas}</span>
          <button type="button" className={botao} disabled={pagina >= paginas} onClick={() => irPara(pagina + 1)}>Próxima →</button>
        </div>
      )}
    </div>
  )
}
