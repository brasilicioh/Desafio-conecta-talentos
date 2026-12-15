import { Link, NavLink, Outlet, useLocation } from 'react-router-dom'
import { limparRetorno, lerRetorno } from '../apresentacao/retorno.js'
import { USANDO_MOCK, api } from '../lib/api.js'
import { dataBR } from '../lib/formato.js'
import { MARCA } from '../lib/marca.js'
import { useApi } from '../lib/useApi.js'
import Logo from './Logo.jsx'

const link = ({ isActive }) => (isActive ? 'text-slate-100' : 'hover:text-slate-200')

export default function Layout() {
  const { dados: meta } = useApi(api.meta)
  useLocation() // re-renderiza ao navegar (para o botão de volta)
  const retorno = lerRetorno()
  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-10 border-b border-white/10 bg-slate-950/80 backdrop-blur">
        <div className="mx-auto flex max-w-7xl items-center gap-8 px-6 py-3">
          <Link to="/"><Logo /></Link>
          <nav className="flex gap-5 text-sm text-slate-400">
            <NavLink to="/" end className={link}>Clientes em risco</NavLink>
            <NavLink to="/apresentacao/1" className={link}>Apresentação</NavLink>
          </nav>
          <div className="ml-auto flex items-center gap-3 text-xs text-slate-500">
            {USANDO_MOCK && <span className="rounded bg-amber-400/15 px-2 py-0.5 text-amber-300">dados de exemplo (mock)</span>}
            {meta && <span>Dados até {dataBR(new Date(new Date(meta.data_referencia + 'T12:00') - 864e5))} · previsão para {meta.horizonte_dias} dias</span>}
            <span>{MARCA.equipe} · dados fictícios</span>
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-7xl px-6 py-8">
        <Outlet />
      </main>
      {retorno && (
        <Link to={`/apresentacao/${retorno}`} onClick={limparRetorno}
              className="fixed bottom-6 left-1/2 z-20 -translate-x-1/2 rounded-full bg-cyan-400 px-6 py-3 text-sm font-semibold text-slate-950 shadow-lg shadow-cyan-500/30 hover:bg-cyan-300">
          ← Voltar à apresentação (slide {retorno})
        </Link>
      )}
    </div>
  )
}
