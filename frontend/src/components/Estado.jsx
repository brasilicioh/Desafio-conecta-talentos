export function Carregando() {
  return <p className="animate-pulse text-sm text-slate-500">Carregando…</p>
}

export function Erro({ erro }) {
  return (
    <p className="rounded-xl bg-red-500/10 p-4 text-sm text-red-300 ring-1 ring-red-500/30">
      Não foi possível falar com a API. Ela está rodando? Para usar dados de exemplo, defina VITE_USE_MOCK=true.
      <span className="block text-red-400/70">{erro.message}</span>
    </p>
  )
}
