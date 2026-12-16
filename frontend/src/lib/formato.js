export const brl = (v) =>
  (v ?? 0).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL', maximumFractionDigits: 0 })

export const brlCompacto = (v) =>
  (v ?? 0).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL', notation: 'compact', maximumFractionDigits: 1 })

export const pct = (v) => (v ?? 0).toLocaleString('pt-BR', { style: 'percent', maximumFractionDigits: 1 })

export const dataBR = (iso) => (iso ? new Date(iso).toLocaleDateString('pt-BR') : '—')

export const NIVEIS = ['crítico', 'alto', 'médio', 'baixo']

// Cores por nível (tema escuro). Use sempre estas para manter o painel consistente.
export const CORES_NIVEL = {
  crítico: 'bg-red-500/15 text-red-300 ring-red-500/40',
  alto: 'bg-orange-500/15 text-orange-300 ring-orange-500/40',
  médio: 'bg-amber-400/10 text-amber-200 ring-amber-400/30',
  baixo: 'bg-emerald-500/10 text-emerald-300 ring-emerald-500/30',
}
export const COR_TEXTO_NIVEL = {
  crítico: 'text-red-400', alto: 'text-orange-400', médio: 'text-amber-300', baixo: 'text-emerald-400',
}

// Cor por motivo (família de sinal do modelo)
export const CORES_MOTIVO = {
  'Qualidade da rede': 'bg-sky-500/15 text-sky-300 ring-sky-500/30',
  Atendimento: 'bg-violet-500/15 text-violet-300 ring-violet-500/30',
  Financeiro: 'bg-yellow-500/15 text-yellow-200 ring-yellow-500/30',
  Contrato: 'bg-pink-500/15 text-pink-300 ring-pink-500/30',
}

// "em andamento" → "Em andamento"
export const capitalizar = (texto) => (texto ? texto.charAt(0).toUpperCase() + texto.slice(1) : texto)
