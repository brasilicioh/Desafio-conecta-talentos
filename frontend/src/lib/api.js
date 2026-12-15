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

async function post(caminho, dados) {
  if (FALTA_URL) {
    throw new Error('VITE_API_URL não configurada na Vercel (Settings → Environment Variables) — configure e faça Redeploy.')
  }
  const chave = (import.meta.env.VITE_WRITE_API_KEY ?? '').trim()
  const headers = { 'Content-Type': 'application/json' }
  if (chave) headers['X-API-Key'] = chave
  const resp = await fetch(`${BASE}/api${caminho}`, { method: 'POST', headers, body: JSON.stringify(dados) })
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
  return resp.json()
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
  criarTratativa: (id, dados) => post(`/clientes/${id}/tratativas`, dados),
}

// Os mocks só são carregados (import dinâmico) quando o modo mock está ligado: não pesam no build normal.
const apiMockPreguicoso = Object.fromEntries(
  Object.keys(apiReal).map((nome) => [nome, async (...args) => (await import('../mocks/apiMock.js')).apiMock[nome](...args)]),
)

export const api = USANDO_MOCK ? apiMockPreguicoso : apiReal
