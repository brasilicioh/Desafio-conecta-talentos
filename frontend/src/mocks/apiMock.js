// Implementação "de mentira" da API, com os mesmos formatos de resposta, lendo src/mocks/dados.json.
// Os filtros imitam os do backend o suficiente para a tela funcionar.
import dados from './dados.json'

const atraso = (v) => new Promise((ok) => setTimeout(() => ok(structuredClone(v)), 150))
const naoAchou = () => Promise.reject(new Error('Erro 404 (mock): cliente fora da amostra'))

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
      .filter((c) => !busca || c.nome.toLowerCase().includes(busca.toLowerCase()))
      .sort((a, b) => b[chave] - a[chave])
    return atraso({ total: itens.length, itens: itens.slice(offset, offset + limite) })
  },
  cliente: (id) => (dados.detalhes[id] ? atraso(dados.detalhes[id].cliente) : naoAchou()),
  historico: (id) => (dados.detalhes[id] ? atraso(dados.detalhes[id].historico) : naoAchou()),
  eventos: (id) => (dados.detalhes[id] ? atraso(dados.detalhes[id].eventos) : naoAchou()),
}
