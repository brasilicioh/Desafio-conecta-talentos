// Gera src/mocks/dados.json a partir de uma API rodando (só via HTTP: o front não depende do código do back).
//   API_URL=http://localhost:8000 npm run mocks
// Amostra: resumo, meta, todos os clientes alto/crítico + 40 dos demais, detalhes dos 25 primeiros + os da demo.
import { writeFileSync } from 'node:fs'

const API = (process.env.API_URL ?? 'http://localhost:8000') + '/api'
const get = async (p) => {
  const r = await fetch(API + p)
  if (!r.ok) throw new Error(`${r.status} em ${p}`)
  return r.json()
}

const [meta, resumo, risco, demais] = await Promise.all([
  get('/meta'), get('/resumo'),
  get('/clientes?nivel=crítico&nivel=alto&limite=1000'),
  get('/clientes?nivel=médio&nivel=baixo&limite=40&ordenar=receita'),
])
const clientes = [...risco.itens, ...demais.itens]
// Clientes usados na demonstração (slide "Demonstração") sempre entram, para a demo funcionar offline.
const DEMO = [1282, 4706, 2967, 6489]
const comDetalhe = [...new Set([...DEMO, ...clientes.slice(0, 25).map((c) => c.id)])]
const detalhes = {}
for (const c of comDetalhe.map((id) => ({ id }))) {
  const [cliente, historico, eventos] = await Promise.all([
    get(`/clientes/${c.id}`), get(`/clientes/${c.id}/historico`), get(`/clientes/${c.id}/eventos`),
  ])
  detalhes[c.id] = { cliente, historico, eventos }
}
writeFileSync(new URL('../src/mocks/dados.json', import.meta.url), JSON.stringify({ meta, resumo, clientes, detalhes }))
console.log(`mocks: ${clientes.length} clientes, ${Object.keys(detalhes).length} com detalhe`)
