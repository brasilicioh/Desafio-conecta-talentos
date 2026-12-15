import { NavLink, Outlet } from 'react-router-dom'
import { USANDO_MOCK, api } from '../lib/api.js'
import { dataBR } from '../lib/formato.js'
import { useApi } from '../lib/useApi.js'

export default function Layout() {
  const { dados: meta } = useApi(api.meta)
  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-10 border-b border-white/10 bg-slate-950/80 backdrop-blur">
        <div className="mx-auto flex max-w-7xl items-center gap-8 px-6 py-4">
          <span className="font-semibold tracking-tight">
            <span className="text-cyan-400">●</span> Central de Experiência do Cliente
          </span>
          <nav className="flex gap-5 text-sm text-slate-400">
            <NavLink to="/" end className={({ isActive }) => (isActive ? 'text-slate-100' : 'hover:text-slate-200')}>
              Clientes em risco
            </NavLink>
          </nav>
          <div className="ml-auto flex items-center gap-3 text-xs text-slate-500">
            {USANDO_MOCK && <span className="rounded bg-amber-400/15 px-2 py-0.5 text-amber-300">dados de exemplo (mock)</span>}
            {meta && <span>Referência {dataBR(meta.data_referencia + 'T12:00')} · horizonte {meta.horizonte_dias} dias</span>}
            <span>Dados fictícios · Grupo Interjato</span>
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-7xl px-6 py-8">
        <Outlet />
      </main>
    </div>
  )
}
