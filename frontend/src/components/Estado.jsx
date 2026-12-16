export function Carregando() {
  return <p className="animate-pulse text-sm text-slate-500">Carregando…</p>
}

export function Erro({ erro }) {
  return (
    <p className="rounded-xl bg-red-500/10 p-4 text-sm text-red-300 ring-1 ring-red-500/30">
      Não foi possível carregar os dados agora. Recarregue a página em alguns segundos.
      <span className="block text-red-400/70">{erro.message}</span>
    </p>
  )
}
