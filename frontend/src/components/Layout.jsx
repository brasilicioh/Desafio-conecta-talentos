import { useEffect, useRef, useState } from 'react'
import { Link, NavLink, Outlet, useLocation } from 'react-router-dom'
import { limparRetorno, lerRetorno } from '../apresentacao/retorno.js'
import Logo from './Logo.jsx'

const link = ({ isActive }) => (isActive
  ? 'bg-cyan-400/10 text-cyan-300 md:bg-transparent md:text-slate-100'
  : 'text-slate-400 hover:bg-white/5 hover:text-slate-100 md:hover:bg-transparent md:hover:text-slate-200')

const links = [
  ['/', 'Visão geral', true],
  ['/clientes', 'Clientes', false],
  ['/times', 'Times', false],
  ['/como-funciona', 'Como funciona', false],
  ['/apresentacao/1', 'Apresentação', false],
]

export default function Layout() {
  const [menuAberto, setMenuAberto] = useState(false)
  const botaoMenuRef = useRef(null)
  const primeiroLinkRef = useRef(null)
  const location = useLocation()
  const retorno = lerRetorno()

  const fecharMenu = () => {
    setMenuAberto(false)
  }

  useEffect(() => {
    setMenuAberto(false)
  }, [location.pathname])

  useEffect(() => {
    const fecharComEscape = (evento) => {
      if (evento.key === 'Escape') {
        setMenuAberto(false)
        requestAnimationFrame(() => botaoMenuRef.current?.focus())
      }
    }
    document.addEventListener('keydown', fecharComEscape)
    return () => document.removeEventListener('keydown', fecharComEscape)
  }, [])

  useEffect(() => {
    if (!menuAberto) return

    const overflowAnterior = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    primeiroLinkRef.current?.focus()

    const fecharNoDesktop = () => {
      if (window.matchMedia('(min-width: 768px)').matches) setMenuAberto(false)
    }

    window.addEventListener('resize', fecharNoDesktop)
    return () => {
      document.body.style.overflow = overflowAnterior
      window.removeEventListener('resize', fecharNoDesktop)
    }
  }, [menuAberto])

  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-30 border-b border-white/10 bg-slate-950/90 backdrop-blur">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-2 sm:px-6 md:justify-start md:gap-8 md:py-3">
          <Link to="/" aria-label="Ir para a visão geral"><Logo tamanho="h-11 w-11 md:h-8 md:w-8" mostrarProduto={false} /></Link>
          <nav className="hidden gap-5 text-sm text-slate-400 md:flex">
            {links.map(([to, label, fim]) => (
              <NavLink key={to} to={to} end={fim} className={link}>{label}</NavLink>
            ))}
          </nav>
          <button
            ref={botaoMenuRef}
            type="button"
            onClick={() => setMenuAberto(true)}
            className="grid h-11 w-11 place-items-center rounded-lg text-slate-300 ring-1 ring-white/10 hover:bg-white/5 hover:text-cyan-300 focus:outline-none focus:ring-2 focus:ring-cyan-400 md:hidden"
            aria-label="Abrir menu"
            aria-expanded={menuAberto}
            aria-controls="menu-mobile"
          >
            <svg viewBox="0 0 24 24" className="h-6 w-6" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
              <path d="M4 7h16M4 12h16M4 17h16" />
            </svg>
          </button>
        </div>
      </header>

      {menuAberto && (
        <div className="fixed inset-0 z-40 md:hidden">
          <button type="button" className="absolute inset-0 bg-slate-950/75 backdrop-blur-sm" onClick={fecharMenu} aria-label="Fechar menu" />
          <aside
            id="menu-mobile"
            role="dialog"
            aria-modal="true"
            aria-label="Menu principal"
            onKeyDown={(evento) => {
              if (evento.key === 'Escape') {
                setMenuAberto(false)
                requestAnimationFrame(() => botaoMenuRef.current?.focus())
              }
            }}
            className="absolute inset-y-0 right-0 flex w-[min(20rem,85vw)] flex-col border-l border-white/10 bg-slate-950 p-4 shadow-2xl"
          >
            <div className="flex items-center justify-between border-b border-white/10 pb-4">
              <Logo tamanho="h-11 w-11" mostrarProduto={false} />
              <button type="button" onClick={fecharMenu} className="grid h-11 w-11 place-items-center rounded-lg ring-1 ring-white/10 hover:bg-white/5" aria-label="Fechar menu">
                <svg viewBox="0 0 24 24" className="h-6 w-6" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
                  <path d="M6 6l12 12M18 6L6 18" />
                </svg>
              </button>
            </div>
            <nav className="mt-4 flex flex-col gap-1">
              {links.map(([to, label, fim], indice) => (
                <NavLink
                  ref={indice === 0 ? primeiroLinkRef : undefined}
                  key={to}
                  to={to}
                  end={fim}
                  onClick={fecharMenu}
                  className={({ isActive }) => `rounded-lg px-4 py-3 text-base ${isActive ? 'bg-cyan-400/10 text-cyan-300' : 'text-slate-300 hover:bg-white/5'}`}
                >
                  {label}
                </NavLink>
              ))}
            </nav>
          </aside>
        </div>
      )}

      <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6 md:py-8">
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
