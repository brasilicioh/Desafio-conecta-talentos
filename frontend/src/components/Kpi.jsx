export default function Kpi({ rotulo, valor, detalhe, destaque = 'text-slate-100' }) {
  return (
    <div className="cartao p-5">
      <p className="text-xs uppercase tracking-wide text-slate-400">{rotulo}</p>
      <p className={`mt-2 text-3xl font-semibold tabular-nums ${destaque}`}>{valor}</p>
      {detalhe && <p className="mt-1 text-xs text-slate-500">{detalhe}</p>}
    </div>
  )
}
