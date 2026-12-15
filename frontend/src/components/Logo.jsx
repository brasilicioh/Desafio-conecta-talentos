import { MARCA } from '../lib/marca.js'

// Marca: o "</>" de código, com a barra em ciano fazendo o papel de canudo.
// A mesma arte está em public/favicon.svg.
export function MarcaIcone({ className = 'h-8 w-8' }) {
  return (
    <svg viewBox="0 0 64 64" className={className} aria-hidden="true">
      <rect width="64" height="64" rx="14" fill="#0f172a" />
      <rect x="1" y="1" width="62" height="62" rx="13" fill="none" stroke="#22d3ee" strokeOpacity=".35" strokeWidth="2" />
      <path d="M21 20 L10 32 L21 44" fill="none" stroke="#e2e8f0" strokeWidth="5" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M43 20 L54 32 L43 44" fill="none" stroke="#e2e8f0" strokeWidth="5" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M27 50 L35 22 Q36.5 17 41 15.5" fill="none" stroke="#22d3ee" strokeWidth="6" strokeLinecap="round" />
    </svg>
  )
}

export default function Logo({ tamanho = 'h-8 w-8', mostrarProduto = true }) {
  return (
    <span className="flex items-center gap-3">
      <MarcaIcone className={tamanho} />
      <span className="leading-tight">
        <span className="block font-semibold tracking-tight">{MARCA.nome}</span>
        {mostrarProduto && <span className="block text-[11px] text-slate-400">{MARCA.produto}</span>}
      </span>
    </span>
  )
}
