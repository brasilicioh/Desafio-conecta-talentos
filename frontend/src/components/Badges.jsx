import { CORES_MOTIVO, CORES_NIVEL } from '../lib/formato.js'

const base = 'inline-flex items-center whitespace-nowrap rounded-full px-2 py-0.5 text-xs font-medium ring-1 ring-inset'

export function NivelBadge({ nivel }) {
  return <span className={`${base} capitalize ${CORES_NIVEL[nivel]}`}>{nivel}</span>
}

export function MotivoBadge({ motivo }) {
  return <span className={`${base} ${CORES_MOTIVO[motivo] ?? 'bg-slate-500/15 text-slate-300 ring-slate-500/30'}`}>{motivo ?? '—'}</span>
}

export function PedidoBadge() {
  return (
    <span className={`${base} bg-fuchsia-500/20 text-fuchsia-200 ring-fuchsia-400/50`} title="Já existe pedido de cancelamento aberto">
      pedido aberto
    </span>
  )
}
