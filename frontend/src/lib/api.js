// Todas as chamadas à API ficam aqui. O formato das respostas está em /api/docs do backend.
//
// Modo mock (VITE_USE_MOCK=true): usa os JSON de src/mocks, sem precisar do backend rodando.
// Útil para desenvolver o front de forma independente. Para atualizar os mocks: npm run mocks
const BASE = (import.meta.env.VITE_API_URL ?? '').trim().replace(/\/+$/, '') // tolera barra no final
export const USANDO_MOCK = import.meta.env.VITE_USE_MOCK === 'true'
// Em produção não existe o proxy do Vite: sem VITE_API_URL, "/api" cairia no próprio front.
const FALTA_URL = import.meta.env.PROD && !BASE && !USANDO_MOCK

async function get(caminho, params) {
  if (FALTA_URL) {
    throw new Error('VITE_API_URL não configurada na Vercel (Settings → Environment Variables) — configure e faça Redeploy.')
  }
  const qs = new URLSearchParams()
  Object.entries(params ?? {}).forEach(([k, v]) =>
    [].concat(v ?? []).filter((x) => x !== '').forEach((x) => qs.append(k, x)),
  )
  const url = `${BASE}/api${caminho}${qs.size ? `?${qs}` : ''}`
  const resp = await fetch(url)
  if (!resp.ok) throw new Error(`Erro ${resp.status} em ${url}`)
  return resp.json()
}

async function enviar(metodo, caminho, dados) {
  if (FALTA_URL) {
    throw new Error('VITE_API_URL não configurada na Vercel (Settings → Environment Variables) — configure e faça Redeploy.')
  }
  const chave = (import.meta.env.VITE_WRITE_API_KEY ?? '').trim()
  const headers = dados === undefined ? {} : { 'Content-Type': 'application/json' }
  if (chave) headers['X-API-Key'] = chave
  const resp = await fetch(`${BASE}/api${caminho}`, { method: metodo, headers, body: dados === undefined ? undefined : JSON.stringify(dados) })
  if (!resp.ok) {
    let detalhe = `Erro ${resp.status} em ${BASE}/api${caminho}`
    try {
      const corpo = await resp.json()
      if (corpo.detail) detalhe = corpo.detail
    } catch {}
    const erro = new Error(detalhe)
    erro.status = resp.status
    throw erro
  }
  return resp.status === 204 ? null : resp.json()
}

const apiReal = {
  meta: () => get('/meta'),
  resumo: () => get('/resumo'),
  // filtros: { nivel: [], segmento, motivo, time, busca, ordenar: 'score'|'receita'|'perda_esperada', limite, offset }
  clientes: (filtros) => get('/clientes', filtros),
  cliente: (id) => get(`/clientes/${id}`),
  historico: (id) => get(`/clientes/${id}/historico`),
  eventos: (id) => get(`/clientes/${id}/eventos`),
  times: (limitePorTime = 100) => get('/times', { limite_por_time: limitePorTime }),
  tratativas: (status) => get('/tratativas', status ? { status } : undefined),
  tratativasCliente: (id) => get(`/clientes/${id}/tratativas`),
  criarTratativa: (id, dados) => enviar('POST', `/clientes/${id}/tratativas`, dados),
  editarTratativa: (tid, dados) => enviar('PUT', `/tratativas/${tid}`, dados),
  apagarTratativa: (tid) => enviar('DELETE', `/tratativas/${tid}`),
}

// Os mocks só são carregados (import dinâmico) quando o modo mock está ligado: não pesam no build normal.
const apiMockPreguicoso = Object.fromEntries(
  Object.keys(apiReal).map((nome) => [nome, async (...args) => (await import('../mocks/apiMock.js')).apiMock[nome](...args)]),
)

const base = USANDO_MOCK ? apiMockPreguicoso : apiReal

// Tratativas: além da API, cada tratativa salva fica guardada neste navegador. Assim ela não some ao recarregar
// a página, mesmo quando a API não tem banco configurado (na Vercel, a memória da função é descartada).
// Com o Redis ligado no backend, a API já devolve tudo e as cópias locais só são somadas sem repetir (mesmo id).
const CHAVE_LOCAL = 'canudo:tratativas'
const lerLocais = () => {
  try { return JSON.parse(localStorage.getItem(CHAVE_LOCAL) ?? '[]') } catch { return [] }
}
const guardarLocal = (tratativa) => {
  try { localStorage.setItem(CHAVE_LOCAL, JSON.stringify([...lerLocais().filter((t) => t.id !== tratativa.id), tratativa])) } catch { /* sem armazenamento */ }
}
const removerLocal = (tid) => {
  try { localStorage.setItem(CHAVE_LOCAL, JSON.stringify(lerLocais().filter((t) => t.id !== tid))) } catch { /* sem armazenamento */ }
}
const juntar = (resposta, locais) => {
  const ids = new Set((resposta.itens ?? []).map((t) => t.id))
  return { ...resposta, itens: [...(resposta.itens ?? []), ...locais.filter((t) => !ids.has(t.id))] }
}
const semApi = { itens: [] }

export const api = {
  ...base,
  tratativas: async (status) => juntar(
    await base.tratativas(status).catch(() => semApi),
    lerLocais().filter((t) => !status || t.status === status),
  ),
  tratativasCliente: async (id) => juntar(
    await base.tratativasCliente(id).catch(() => semApi),
    lerLocais().filter((t) => t.cliente_id === Number(id)),
  ),
  criarTratativa: async (id, dados) => {
    const resposta = await base.criarTratativa(id, dados)
    guardarLocal(resposta.tratativa)
    return resposta
  },
  // Editar e apagar valem também para a cópia deste navegador. Se a API não tiver a tratativa (404: ela foi
  // guardada só na memória de uma instância que já foi descartada), a mudança vale só aqui, sem erro.
  editarTratativa: async (tratativa, dados) => {
    const agora = new Date().toISOString().slice(0, 19) + '+00:00'
    let editada = { ...tratativa, ...dados, atualizada_em: agora }
    try {
      editada = (await base.editarTratativa(tratativa.id, dados)).tratativa
    } catch (erro) {
      if (erro.status !== 404) throw erro
    }
    guardarLocal(editada)
    return editada
  },
  apagarTratativa: async (tratativa) => {
    try {
      await base.apagarTratativa(tratativa.id)
    } catch (erro) {
      if (erro.status !== 404) throw erro
    }
    removerLocal(tratativa.id)
  },
}
