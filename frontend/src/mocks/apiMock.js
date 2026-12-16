// Implementação "de mentira" da API, com os mesmos formatos de resposta, lendo src/mocks/dados.json.
// Os filtros imitam os do backend o suficiente para a tela funcionar.
import dados from './dados.json'

const atraso = (v) => new Promise((ok) => setTimeout(() => ok(structuredClone(v)), 150))
const naoAchou = () => Promise.reject(Object.assign(new Error('Erro 404 (mock): não encontrado'), { status: 404 }))
const tratativasMock = []

export const apiMock = {
  meta: () => atraso(dados.meta),
  resumo: () => atraso(dados.resumo),
  clientes: ({ nivel, motivo, time, segmento, busca, ordenar = 'score', limite = 50, offset = 0 } = {}) => {
    const chave = { score: 'score', receita: 'receita_mensal', perda_esperada: 'perda_esperada_anual' }[ordenar]
    let itens = dados.clientes
      .filter((c) => !nivel?.length || nivel.includes(c.nivel))
      .filter((c) => !motivo || c.motivo === motivo)
      .filter((c) => !time || c.time_responsavel === time)
      .filter((c) => !segmento || c.segmento === segmento)
      .filter((c) => !busca || c.nome.toLowerCase().includes(busca.trim().toLowerCase())
        || (c.municipio ?? '').toLowerCase().includes(busca.trim().toLowerCase()) || String(c.id).startsWith(busca.trim()))
      .sort((a, b) => b[chave] - a[chave])
    return atraso({ total: itens.length, itens: itens.slice(offset, offset + limite) })
  },
  cliente: (id) => (dados.detalhes[id] ? atraso(dados.detalhes[id].cliente) : naoAchou()),
  historico: (id) => (dados.detalhes[id] ? atraso(dados.detalhes[id].historico) : naoAchou()),
  eventos: (id) => (dados.detalhes[id] ? atraso(dados.detalhes[id].eventos) : naoAchou()),
  times: (limitePorTime = 100) => atraso(
    ['Suporte / NOC', 'Suporte', 'Financeiro + Comercial', 'Comercial'].map((time) => {
      const itens = dados.clientes
        .filter((cliente) => cliente.time_responsavel === time)
        .filter((cliente) => cliente.nivel === 'crítico' || cliente.nivel === 'alto')
        .sort((a, b) => b.receita_mensal - a.receita_mensal)
      return {
        nome: time,
        clientes: itens.length,
        receita_mensal: itens.reduce((total, cliente) => total + cliente.receita_mensal, 0),
        fila: itens.slice(0, limitePorTime),
      }
    }),
  ),
  tratativas: (status) => atraso({
    persistente: false,
    itens: status ? tratativasMock.filter((item) => item.status === status) : [...tratativasMock],
  }),
  tratativasCliente: (id) => atraso({
    persistente: false,
    itens: tratativasMock.filter((item) => item.cliente_id === Number(id)),
  }),
  criarTratativa: (id, dadosNovo) => {
    const cliente = dados.clientes.find((item) => item.id === Number(id))
    if (!cliente) return naoAchou()
    const tratativa = {
      id: crypto.randomUUID(),
      cliente_id: Number(id),
      ...dadosNovo,
      criada_em: new Date().toISOString(),
    }
    tratativasMock.push(tratativa)
    return atraso({ persistente: false, tratativa })
  },
  editarTratativa: (tid, dadosNovo) => {
    const tratativa = tratativasMock.find((item) => item.id === tid)
    if (!tratativa) return naoAchou()
    Object.assign(tratativa, dadosNovo, { atualizada_em: new Date().toISOString() })
    return atraso({ persistente: false, tratativa: { ...tratativa } })
  },
  apagarTratativa: (tid) => {
    const posicao = tratativasMock.findIndex((item) => item.id === tid)
    if (posicao < 0) return naoAchou()
    tratativasMock.splice(posicao, 1)
    return atraso(null)
  },
}
