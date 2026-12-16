import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { CHAVE_FILTROS } from '../lib/filtros.js'
import { Bar, BarChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { MotivoBadge, NivelBadge, PedidoBadge } from '../components/Badges.jsx'
import { Carregando, Erro } from '../components/Estado.jsx'
import { api } from '../lib/api.js'
import { brl, capitalizar, COR_TEXTO_NIVEL, dataBR, pct } from '../lib/formato.js'
import { useApi } from '../lib/useApi.js'

function Info({ rotulo, valor }) {
  return (
    <div>
      <dt className="text-xs text-slate-500">{rotulo}</dt>
      <dd className="text-sm">{valor ?? '—'}</dd>
    </div>
  )
}

function LinhaTempo({ eventos }) {
  const itens = [
    ...eventos.chamados.map((item) => ({ data: item.data, origem: 'Bitrix24', titulo: item.problema, detalhe: item.ponto, foraSla: item.fora_sla })),
    ...eventos.quedas.map((item) => ({ data: item.inicio, origem: 'Zabbix', titulo: item.tipo, detalhe: `${item.duracao_min ?? '—'} min`, severidade: item.severidade })),
    ...eventos.titulos.map((item) => ({ data: item.vencimento, origem: 'Omie', titulo: brl(item.valor), detalhe: `${item.status}${item.dias_atraso > 0 ? ` · ${item.dias_atraso} dias de atraso` : ''}` })),
    ...eventos.pedidos_cancelamento.map((item) => ({ data: item.data, origem: 'Pedido', titulo: `Pedido de cancelamento: ${item.tipo}`, detalhe: `${item.motivo ?? 'Sem motivo'} · ${item.etapa ?? ''}` })),
  ].filter((item) => item.data).sort((a, b) => b.data.localeCompare(a.data))

  const estiloOrigem = {
    Zabbix: 'bg-sky-400/15 text-sky-300',
    Bitrix24: 'bg-violet-400/15 text-violet-300',
    Omie: 'bg-yellow-400/15 text-yellow-200',
    Pedido: 'bg-red-400/15 text-red-300',
  }

  return (
    <section className="cartao p-5">
      <p className="mb-3 text-xs uppercase tracking-wide text-slate-400">Linha do tempo unificada</p>
      {itens.length ? (
        <ol className="max-h-96 space-y-2 overflow-y-auto pr-2">
          {itens.map((item, indice) => (
            <li key={`${item.data}-${indice}`} className="grid grid-cols-[92px_92px_1fr] gap-3 rounded-lg px-2 py-2 text-sm hover:bg-white/[0.03]">
              <time className="text-slate-500 tabular-nums">{dataBR(item.data)}</time>
              <span className={`h-fit w-fit rounded px-2 py-0.5 text-xs ${estiloOrigem[item.origem]}`}>{item.origem}</span>
              <span>{item.titulo} {item.detalhe && <span className="text-slate-500">· {item.detalhe}</span>}</span>
            </li>
          ))}
        </ol>
      ) : <p className="text-sm text-slate-500">Nenhum evento operacional recente.</p>}
    </section>
  )
}

export default function Cliente() {
  const { id } = useParams()
  const { dados: c, erro, carregando } = useApi(() => api.cliente(id), [id])
  const hist = useApi(() => api.historico(id), [id])
  const ev = useApi(() => api.eventos(id), [id])
  const tratativas = useApi(() => api.tratativasCliente(id), [id])
  const [modalTratativa, setModalTratativa] = useState(false)
  const [salvandoTratativa, setSalvandoTratativa] = useState(false)
  const [erroTratativa, setErroTratativa] = useState('')
  const [novas, setNovas] = useState([])
  const [ajustes, setAjustes] = useState({}) // id → tratativa editada, ou null se apagada
  const [editando, setEditando] = useState(null)
  const [formTratativa, setFormTratativa] = useState({ acao: '', responsavel: '', status: 'aberta', observacao: '' })
  const listaTratativas = [...(tratativas.dados?.itens ?? []), ...novas]
    .map((t) => (t.id in ajustes ? ajustes[t.id] : t))
    .filter(Boolean)

  const abrirModalTratativa = () => {
    setErroTratativa('')
    setEditando(null)
    setFormTratativa({ acao: c.acao_sugerida, responsavel: c.time_responsavel, status: 'aberta', observacao: '' })
    setModalTratativa(true)
  }

  const abrirEdicao = (tratativa) => {
    setErroTratativa('')
    setEditando(tratativa)
    setFormTratativa({ acao: tratativa.acao, responsavel: tratativa.responsavel, status: tratativa.status, observacao: tratativa.observacao ?? '' })
    setModalTratativa(true)
  }

  const apagar = async (tratativa) => {
    if (!window.confirm('Apagar esta tratativa? Não dá para desfazer.')) return
    try {
      await api.apagarTratativa(tratativa)
      setAjustes((atuais) => ({ ...atuais, [tratativa.id]: null }))
    } catch {
      window.alert('Não foi possível apagar a tratativa agora. Tente de novo em instantes.')
    }
  }

  const criarTratativa = async (evento) => {
    evento.preventDefault()
    if (!formTratativa.acao.trim() || !formTratativa.responsavel.trim()) {
      setErroTratativa('Informe a ação e o responsável.')
      return
    }
    setSalvandoTratativa(true)
    setErroTratativa('')
    try {
      const dados = {
        acao: formTratativa.acao.trim(),
        responsavel: formTratativa.responsavel.trim(),
        status: formTratativa.status,
        observacao: formTratativa.observacao.trim(),
      }
      if (editando) {
        const editada = await api.editarTratativa(editando, dados)
        setAjustes((atuais) => ({ ...atuais, [editada.id]: editada }))
      } else {
        const resposta = await api.criarTratativa(id, dados)
        setNovas((atuais) => [...atuais, resposta.tratativa])
      }
      setModalTratativa(false)
    } catch (erro) {
      if (erro.status === 401 || erro.status === 503) setErroTratativa('O registro de tratativas não está habilitado neste ambiente.')
      else if (erro.status === 404) setErroTratativa('Cliente não encontrado ou sem nota de risco.')
      else setErroTratativa('Não foi possível salvar a tratativa agora. Tente de novo em instantes.')
    } finally {
      setSalvandoTratativa(false)
    }
  }

  if (carregando) return <Carregando />
  if (erro) return <Erro erro={erro} />
  const e = ev.dados
  let filtrosDaLista = ''
  try { filtrosDaLista = sessionStorage.getItem(CHAVE_FILTROS) ?? '' } catch { /* sem armazenamento */ }

  return (
    <div className="space-y-6">
      <Link to={`/clientes${filtrosDaLista}`} className="text-sm text-slate-400 hover:text-slate-200">← Voltar aos clientes</Link>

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

      <section className="cartao p-5">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className="text-xs uppercase tracking-wide text-slate-400">Tratativas</p>
            <p className="mt-1 text-sm text-slate-500">O que o time já fez com este cliente.</p>
          </div>
          <button type="button" onClick={abrirModalTratativa}
                  className="rounded-lg bg-cyan-400 px-3 py-2 text-sm font-semibold text-slate-950 hover:bg-cyan-300">
            Registrar tratativa
          </button>
        </div>
        {tratativas.erro && <Erro erro={tratativas.erro} />}
        {listaTratativas.length ? (
          <ul className="space-y-2">
            {listaTratativas.map((item) => (
              <li key={item.id} className="rounded-lg bg-slate-950/50 px-3 py-3 ring-1 ring-white/5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <p className="text-sm font-medium text-slate-200">{item.acao}</p>
                  <span className="rounded-full bg-cyan-400/10 px-2 py-1 text-xs text-cyan-300 ring-1 ring-cyan-400/30">{capitalizar(item.status)}</span>
                </div>
                <p className="mt-1 text-xs text-slate-400">Responsável: {item.responsavel}</p>
                {item.observacao && <p className="mt-1 text-sm text-slate-500">{item.observacao}</p>}
                <div className="mt-2 flex flex-wrap items-center justify-between gap-2">
                  <p className="text-xs text-slate-500">
                    {item.criada_em && dataBR(item.criada_em)}
                    {item.atualizada_em && ` · editada em ${dataBR(item.atualizada_em)}`}
                  </p>
                  <div className="flex gap-1">
                    <button type="button" onClick={() => abrirEdicao(item)}
                            className="rounded px-2 py-1 text-xs text-slate-400 hover:bg-white/5 hover:text-slate-200">Editar</button>
                    <button type="button" onClick={() => apagar(item)}
                            className="rounded px-2 py-1 text-xs text-slate-400 hover:bg-red-500/10 hover:text-red-300">Apagar</button>
                  </div>
                </div>
              </li>
            ))}
          </ul>
        ) : <p className="text-sm text-slate-500">Nenhuma tratativa registrada.</p>}
      </section>

      {hist.dados && (
        <section className="cartao p-5">
          <div className="mb-4 flex flex-wrap items-end justify-between gap-3">
            <div>
              <p className="text-xs uppercase tracking-wide text-slate-400">Histórico de 24 meses</p>
              <p className="mt-1 text-sm text-slate-300">Quedas, chamados fora do SLA e títulos atrasados</p>
            </div>
            <div className="flex gap-4 text-xs text-slate-400">
              <span><i className="mr-1 inline-block h-2 w-2 rounded-sm bg-sky-400" />Quedas</span>
              <span><i className="mr-1 inline-block h-2 w-2 rounded-sm bg-violet-400" />Fora do SLA</span>
              <span><i className="mr-1 inline-block h-2 w-2 rounded-sm bg-yellow-400" />Títulos atrasados</span>
              <span><i className="mr-1 inline-block h-3 w-0 border-l border-dashed border-rose-400 align-middle" /> Pedido de cancelamento</span>
            </div>
          </div>
          <div className="grid grid-cols-1 gap-4">
            {[
              ['quedas', 'Quedas por mês', '#38bdf8'],
              ['chamados_fora_sla', 'Chamados fora do SLA', '#a78bfa'],
              ['titulos_atrasados', 'Títulos atrasados', '#facc15'],
            ].map(([campo, titulo, cor]) => (
              <div key={campo} className="rounded-lg bg-slate-950/50 p-3 ring-1 ring-white/5">
                <p className="mb-2 text-xs text-slate-400">{titulo}</p>
                <p className="mb-2 text-[11px] text-slate-500 md:hidden">Arraste horizontalmente para ver todos os meses.</p>
                <div className="cliente-chart-scroll h-72 overflow-x-auto overflow-y-hidden pb-2">
                  <div className="h-full min-w-[720px] md:min-w-0">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart layout="horizontal" barCategoryGap="8%" data={hist.dados.meses.slice(-24)} margin={{ top: 10, right: 2, bottom: 0, left: -22 }}>
                      <XAxis dataKey="mes" tick={{ fill: '#94a3b8', fontSize: 9 }} tickLine={false} interval={2} />
                      <YAxis tick={{ fill: '#94a3b8', fontSize: 10 }} tickLine={false} axisLine={false} allowDecimals={false} />
                      <Tooltip
                        cursor={{ fill: 'rgba(255,255,255,.04)' }}
                        contentStyle={{ background: '#0f172a', borderColor: 'rgba(255,255,255,.1)', borderRadius: 8 }}
                        labelStyle={{ color: '#cbd5e1' }}
                      />
                      <Bar dataKey={campo} name={titulo} fill={cor} radius={[4, 4, 0, 0]} barSize={16} maxBarSize={16} />
                      {e?.pedidos_cancelamento?.map((pedido, indice) => pedido.data && (
                        <ReferenceLine
                          key={`${pedido.data}-${indice}`}
                          x={pedido.data.slice(0, 7)}
                          stroke="#fb7185"
                          strokeDasharray="3 3"
                          label={{ value: 'Pedido de cancelamento', fill: '#fda4af', position: 'insideTopLeft', fontSize: 9 }}
                        />
                      ))}
                    </BarChart>
                  </ResponsiveContainer>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </section>
      )}

      {e && <LinhaTempo eventos={e} />}

      {modalTratativa && (
        <div className="fixed inset-0 z-40 grid place-items-center bg-slate-950/80 p-4 backdrop-blur-sm">
          <form onSubmit={criarTratativa} className="w-full max-w-lg rounded-xl bg-slate-900 p-6 ring-1 ring-white/10">
            <p className="text-xs text-slate-500">Cliente {id}</p>
            <h2 className="mt-1 text-xl font-semibold">{editando ? 'Editar tratativa' : 'Registrar tratativa'}</h2>
            <label className="mt-5 block text-xs text-slate-400">Ação
              <textarea value={formTratativa.acao} onChange={(evento) => setFormTratativa({ ...formTratativa, acao: evento.target.value })}
                        className="mt-1 h-20 w-full rounded-lg bg-slate-950 px-3 py-2 text-sm ring-1 ring-white/10" />
            </label>
            <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2">
              <label className="text-xs text-slate-400">Responsável
                <input value={formTratativa.responsavel} onChange={(evento) => setFormTratativa({ ...formTratativa, responsavel: evento.target.value })}
                       className="mt-1 w-full rounded-lg bg-slate-950 px-3 py-2 text-sm ring-1 ring-white/10" />
              </label>
              <label className="text-xs text-slate-400">Status
                <select value={formTratativa.status} onChange={(evento) => setFormTratativa({ ...formTratativa, status: evento.target.value })}
                        className="mt-1 w-full rounded-lg bg-slate-950 px-3 py-2 text-sm ring-1 ring-white/10">
                  <option value="aberta">Aberta</option>
                  <option value="em andamento">Em andamento</option>
                  <option value="concluída">Concluída</option>
                </select>
              </label>
            </div>
            <label className="mt-4 block text-xs text-slate-400">Observação
              <textarea value={formTratativa.observacao} onChange={(evento) => setFormTratativa({ ...formTratativa, observacao: evento.target.value })}
                        className="mt-1 h-20 w-full rounded-lg bg-slate-950 px-3 py-2 text-sm ring-1 ring-white/10" />
            </label>
            {erroTratativa && <p className="mt-4 rounded-lg bg-red-500/10 px-3 py-2 text-sm text-red-300 ring-1 ring-red-500/30">{erroTratativa}</p>}
            <div className="mt-5 flex justify-end gap-2">
              <button type="button" onClick={() => setModalTratativa(false)} className="rounded-lg px-4 py-2 text-sm text-slate-400 hover:bg-white/5">Cancelar</button>
              <button type="submit" disabled={salvandoTratativa} className="rounded-lg bg-cyan-400 px-4 py-2 text-sm font-semibold text-slate-950 disabled:opacity-60">
                {salvandoTratativa ? 'Salvando…' : editando ? 'Salvar alterações' : 'Salvar tratativa'}
              </button>
            </div>
          </form>
        </div>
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
