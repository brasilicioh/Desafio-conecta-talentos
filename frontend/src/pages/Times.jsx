import { useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { Erro } from '../components/Estado.jsx'
import { NivelBadge } from '../components/Badges.jsx'
import { api } from '../lib/api.js'
import { brlCompacto, capitalizar } from '../lib/formato.js'
import { useApi } from '../lib/useApi.js'

const TIMES = ['Suporte / NOC', 'Suporte', 'Financeiro + Comercial', 'Comercial']

const normalizar = (valor) => String(valor ?? '')
  .normalize('NFD')
  .replace(/\p{Diacritic}/gu, '')
  .toLowerCase()
  .trim()

export default function Times() {
  const [params, setParams] = useSearchParams()
  const busca = params.get('busca') ?? ''
  const timesSelecionados = params.getAll('time')
  const filas = useApi(() => api.times(100), [])
  const tratativasExistentes = useApi(() => api.tratativas(), [])
  const [selecionado, setSelecionado] = useState(null)
  const [tratativas, setTratativas] = useState({})
  const [salvando, setSalvando] = useState(false)
  const [erroSalvamento, setErroSalvamento] = useState('')
  const [formulario, setFormulario] = useState({ acao: '', responsavel: '', status: 'aberta', observacao: '' })
  // Ordem de cada coluna: pendentes (sem tratativa) primeiro, por padrão. Dentro de cada grupo, maior receita primeiro.
  const [ordem, setOrdem] = useState({})
  const tratativaDe = (clienteId) => tratativas[clienteId]
    ?? tratativasExistentes.dados?.itens.findLast((item) => item.cliente_id === clienteId)

  const abrir = (cliente) => {
    setSelecionado(cliente)
    setErroSalvamento('')
    setFormulario({ acao: cliente.acao_sugerida, responsavel: cliente.time_responsavel, status: 'aberta', observacao: '' })
  }

  const salvarTratativa = async (evento) => {
    evento.preventDefault()
    if (!formulario.acao.trim() || !formulario.responsavel.trim()) {
      setErroSalvamento('Informe a ação e o responsável.')
      return
    }
    setSalvando(true)
    setErroSalvamento('')
    try {
      const resposta = await api.criarTratativa(selecionado.id, {
        acao: formulario.acao.trim(),
        responsavel: formulario.responsavel.trim(),
        status: formulario.status,
        observacao: formulario.observacao.trim(),
      })
      setTratativas((atuais) => ({ ...atuais, [selecionado.id]: resposta.tratativa }))
      setSelecionado(null)
    } catch (erro) {
      if (erro.status === 401 || erro.status === 503) setErroSalvamento('O registro de tratativas não está habilitado neste ambiente.')
      else if (erro.status === 404) setErroSalvamento('Cliente não encontrado ou sem nota de risco.')
      else setErroSalvamento('Não foi possível salvar a tratativa agora. Tente de novo em instantes.')
    } finally {
      setSalvando(false)
    }
  }

  const definirBusca = (valor) => {
    setParams((atuais) => {
      const proximos = new URLSearchParams(atuais)
      if (valor) proximos.set('busca', valor)
      else proximos.delete('busca')
      return proximos
    })
  }

  const alternarTime = (time) => {
    setParams((atuais) => {
      const proximos = new URLSearchParams(atuais)
      const selecionados = proximos.getAll('time')
      const novaLista = selecionados.includes(time)
        ? selecionados.filter((item) => item !== time)
        : [...selecionados, time]
      proximos.delete('time')
      novaLista.forEach((item) => proximos.append('time', item))
      return proximos
    })
  }

  const limparFiltros = () => {
    setParams((atuais) => {
      const proximos = new URLSearchParams(atuais)
      proximos.delete('busca')
      proximos.delete('time')
      return proximos
    })
  }

  return (
    <div className="space-y-6">
      <section>
        <p className="text-sm text-cyan-300">Fila operacional</p>
        <h1 className="mt-1 text-3xl font-semibold tracking-tight">O que cada time deve fazer hoje</h1>
        <p className="mt-1 text-sm text-slate-400">Clientes em risco alto ou crítico de cada time. Pendentes primeiro e, dentro de cada grupo, do maior para o menor em receita mensal.</p>
      </section>

      <section className="cartao flex flex-wrap items-end gap-3 p-4">
        <label className="flex-1 min-w-64 text-xs text-slate-400">
          Buscar cartão
          <div className="mt-1 flex items-center gap-2">
            <input value={busca} onChange={(evento) => definirBusca(evento.target.value)}
                   placeholder="Título ou ID do cliente"
                   className="w-full rounded-lg bg-slate-950 px-3 py-2 text-sm text-slate-100 ring-1 ring-white/10 placeholder:text-slate-500 focus:outline-none focus:ring-cyan-400/50" />
            {busca && <button type="button" onClick={() => definirBusca('')} className="rounded-lg px-2 py-2 text-sm text-slate-400 hover:bg-white/5">Limpar</button>}
          </div>
        </label>
        <div className="flex flex-wrap items-center gap-2">
          <button type="button" onClick={limparFiltros}
                  className={`rounded-full px-3 py-1.5 text-sm ring-1 ring-white/15 ${timesSelecionados.length === 0 ? 'bg-cyan-400/15 text-cyan-300' : 'text-slate-400 hover:bg-white/5'}`}>Todos</button>
          {TIMES.map((time) => (
            <button key={time} type="button" onClick={() => alternarTime(time)}
                    className={`rounded-full px-3 py-1.5 text-sm ring-1 ring-white/15 ${timesSelecionados.includes(time) ? 'bg-cyan-400/15 text-cyan-300' : 'text-slate-400 hover:bg-white/5'}`}>
              {time}
            </button>
          ))}
        </div>
      </section>

      {filas.erro && <Erro erro={filas.erro} />}
      {filas.dados && (
        <section className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:h-[calc(100vh-19rem)] xl:min-h-[22rem] xl:grid-cols-4">
          {TIMES.map((time) => {
            if (timesSelecionados.length && !timesSelecionados.includes(time)) return null

            const dadosTime = filas.dados.find((item) => item.nome === time)
            const termo = normalizar(busca)
            const ordemTime = ordem[time] ?? 'pendentes'
            const clientes = (dadosTime?.fila ?? [])
              .filter((cliente) => cliente.nivel === 'crítico' || cliente.nivel === 'alto')
              .filter((cliente) => !termo || normalizar(cliente.nome).includes(termo) || String(cliente.id).includes(termo))
              .sort((a, b) => {  // sort estável: mantém a ordem por receita dentro de cada grupo
                const diferenca = Number(Boolean(tratativaDe(a.id))) - Number(Boolean(tratativaDe(b.id)))
                return ordemTime === 'pendentes' ? diferenca : -diferenca
              })
            const pendentes = clientes.filter((cliente) => !tratativaDe(cliente.id)).length
            return (
            <div key={time} className="flex min-h-96 flex-col rounded-xl bg-slate-900/40 ring-1 ring-white/10 xl:min-h-0 xl:self-stretch">
              <div className="border-b border-white/10 px-4 py-3">
                <p className="font-medium">{time}</p>
                <div className="mt-1 flex flex-wrap items-center justify-between gap-2">
                  <p className="text-xs text-slate-500">
                    {clientes.length} {clientes.length === 1 ? 'cliente' : 'clientes'} · {pendentes} {pendentes === 1 ? 'pendente' : 'pendentes'}
                  </p>
                  <select value={ordemTime} onChange={(e) => setOrdem((atuais) => ({ ...atuais, [time]: e.target.value }))}
                          aria-label={`Ordem da coluna ${time}`}
                          className="rounded-md bg-slate-950 px-2 py-1 text-xs text-slate-300 ring-1 ring-white/10">
                    <option value="pendentes">Pendentes primeiro</option>
                    <option value="tratados">Com tratativa primeiro</option>
                  </select>
                </div>
              </div>
              <div className="kanban-scroll space-y-3 overflow-y-scroll p-3 xl:min-h-0 xl:flex-1">
                {clientes.length === 0 && (
                  <p className="rounded-lg border border-dashed border-white/10 px-3 py-6 text-center text-sm text-slate-500">
                    Nenhum cartão corresponde aos filtros.
                  </p>
                )}
                {clientes.map((cliente) => (
                  <article key={cliente.id} className="rounded-lg bg-slate-900 p-4 ring-1 ring-white/10">
                    <div className="flex items-center justify-between gap-2">
                      <div>
                        <p className="text-xs text-slate-500">Cliente {cliente.id}</p>
                        <Link to={`/clientes/${cliente.id}`} className="font-medium hover:text-cyan-300">{cliente.nome}</Link>
                      </div>
                      <NivelBadge nivel={cliente.nivel} />
                    </div>
                    <p className="mt-2 text-sm text-slate-300">{cliente.acao_sugerida}</p>
                    <div className="mt-3 flex items-center justify-between text-xs text-slate-500">
                      <span>{cliente.motivo}</span>
                      <span className="tabular-nums">{brlCompacto(cliente.receita_mensal)}/mês</span>
                    </div>
                    <div className="mt-3 flex items-center justify-between">
                      {(() => {
                        const registrada = tratativaDe(cliente.id)
                        return registrada
                          ? <span className="rounded bg-cyan-400/15 px-2 py-1 text-xs text-cyan-300">Tratativa: {capitalizar(registrada.status)}</span>
                          : <span className="text-xs text-slate-500">Sem tratativa</span>
                      })()}
                      <button onClick={() => abrir(cliente)} className="rounded bg-cyan-400/15 px-3 py-1.5 text-xs font-medium text-cyan-300 hover:bg-cyan-400/25">Registrar ação</button>
                    </div>
                  </article>
                ))}
              </div>
            </div>
            )
          })}
        </section>
      )}

      {selecionado && (
        <div className="fixed inset-0 z-30 grid place-items-center bg-slate-950/80 p-4 backdrop-blur-sm">
          <form onSubmit={salvarTratativa} className="w-full max-w-lg rounded-xl bg-slate-900 p-6 ring-1 ring-white/10">
            <p className="text-xs text-slate-500">Cliente {selecionado.id}</p>
            <h2 className="mt-1 text-xl font-semibold">{selecionado.nome}</h2>
            <label className="mt-5 block text-xs text-slate-400">Ação
              <textarea value={formulario.acao} onChange={(e) => setFormulario({ ...formulario, acao: e.target.value })}
                        className="mt-1 h-20 w-full rounded-lg bg-slate-950 px-3 py-2 text-sm ring-1 ring-white/10" />
            </label>
            <div className="mt-4 grid grid-cols-2 gap-3">
              <label className="text-xs text-slate-400">Responsável
                <input value={formulario.responsavel} onChange={(e) => setFormulario({ ...formulario, responsavel: e.target.value })}
                       className="mt-1 w-full rounded-lg bg-slate-950 px-3 py-2 text-sm ring-1 ring-white/10" />
              </label>
              <label className="text-xs text-slate-400">Status
                <select value={formulario.status} onChange={(e) => setFormulario({ ...formulario, status: e.target.value })}
                        className="mt-1 w-full rounded-lg bg-slate-950 px-3 py-2 text-sm ring-1 ring-white/10">
                  <option value="aberta">Aberta</option>
                  <option value="em andamento">Em andamento</option>
                  <option value="concluída">Concluída</option>
                </select>
              </label>
            </div>
            <label className="mt-4 block text-xs text-slate-400">Observação
              <textarea value={formulario.observacao} onChange={(e) => setFormulario({ ...formulario, observacao: e.target.value })}
                        className="mt-1 h-20 w-full rounded-lg bg-slate-950 px-3 py-2 text-sm ring-1 ring-white/10" />
            </label>
            {erroSalvamento && <p className="mt-4 rounded-lg bg-red-500/10 px-3 py-2 text-sm text-red-300 ring-1 ring-red-500/30">{erroSalvamento}</p>}
            <div className="mt-5 flex justify-end gap-2">
              <button type="button" onClick={() => setSelecionado(null)} className="rounded-lg px-4 py-2 text-sm text-slate-400 hover:bg-white/5">Cancelar</button>
              <button type="submit" disabled={salvando} className="rounded-lg bg-cyan-400 px-4 py-2 text-sm font-semibold text-slate-950 disabled:cursor-not-allowed disabled:opacity-60">{salvando ? 'Registrando…' : 'Salvar tratativa'}</button>
            </div>
          </form>
        </div>
      )}
    </div>
  )
}
