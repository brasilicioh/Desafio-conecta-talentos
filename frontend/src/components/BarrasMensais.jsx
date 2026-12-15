// Gráfico de barras mínimo, sem biblioteca. Provisório: ver PROXIMOS_PASSOS.md (trocar por Recharts).
export default function BarrasMensais({ meses, campo, titulo, cor = 'bg-cyan-400', ultimos = 12 }) {
  const dados = meses.slice(-ultimos)
  const max = Math.max(1, ...dados.map((m) => m[campo]))
  return (
    <div className="cartao p-4">
      <p className="mb-3 text-xs text-slate-400">{titulo}</p>
      <div className="flex h-24 items-end gap-1">
        {dados.map((m) => (
          <div key={m.mes} className="group relative flex-1">
            <div className={`${cor} rounded-t opacity-80 group-hover:opacity-100`} style={{ height: `${(m[campo] / max) * 96}px` }} />
            <span className="pointer-events-none absolute -top-6 left-1/2 -translate-x-1/2 rounded bg-slate-800 px-1 text-[10px] opacity-0 group-hover:opacity-100">
              {m[campo]}
            </span>
          </div>
        ))}
      </div>
      <div className="mt-1 flex justify-between text-[10px] text-slate-500">
        <span>{dados[0]?.mes}</span>
        <span>{dados.at(-1)?.mes}</span>
      </div>
    </div>
  )
}
