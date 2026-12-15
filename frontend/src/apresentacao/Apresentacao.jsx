// Apresentação dentro do site. Rota: /apresentacao/:numero (1, 2, 3...).
//
// Teclas: → / espaço / PageDown = próximo · ← / PageUp = anterior · Home / End = primeiro / último
//         F = tela cheia · N = notas do apresentador · G = visão geral · Esc = fechar painéis
// Impressão/PDF: /apresentacao?imprimir=1 mostra todos os slides em sequência; use Ctrl+P → "Salvar como PDF"
//                (marque "Gráficos de plano de fundo"). Cada slide vira uma página 16:9.
import { useCallback, useEffect, useLayoutEffect, useState } from 'react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { SlideCtx } from './blocos.jsx'
import { limparRetorno } from './retorno.js'
import { SLIDES } from './slides.jsx'

const LARGURA = 1600
const ALTURA = 900

function useEscala() {
  const calc = () => Math.min(window.innerWidth / LARGURA, window.innerHeight / ALTURA)
  const [escala, setEscala] = useState(calc)
  useLayoutEffect(() => {
    const f = () => setEscala(calc())
    window.addEventListener('resize', f)
    return () => window.removeEventListener('resize', f)
  }, [])
  return escala
}

function Quadro({ indice }) {
  const { Conteudo } = SLIDES[indice]
  return (
    <SlideCtx.Provider value={{ numero: indice + 1, total: SLIDES.length }}>
      <div style={{ width: LARGURA, height: ALTURA }} className="relative overflow-hidden">
        <Conteudo numero={indice + 1} />
      </div>
    </SlideCtx.Provider>
  )
}

function ModoImpressao() {
  return (
    <div className="apresentacao-impressao bg-slate-950">
      {SLIDES.map((s, i) => (
        <div key={s.id} className="pagina-slide">
          <Quadro indice={i} />
        </div>
      ))}
    </div>
  )
}

export default function Apresentacao() {
  const [params] = useSearchParams()
  if (params.get('imprimir')) return <ModoImpressao />
  return <Palco />
}

function Palco() {
  const { numero } = useParams()
  const navegar = useNavigate()
  const escala = useEscala()
  const total = SLIDES.length
  const indice = Math.min(Math.max((parseInt(numero, 10) || 1) - 1, 0), total - 1)
  const [notas, setNotas] = useState(false)
  const [grade, setGrade] = useState(false)

  const ir = useCallback((i) => navegar(`/apresentacao/${Math.min(Math.max(i, 0), total - 1) + 1}`, { replace: true }), [navegar, total])

  useEffect(() => { limparRetorno() }, [])
  useEffect(() => { document.title = `${indice + 1}. ${SLIDES[indice].titulo} · Canudo` }, [indice])

  useEffect(() => {
    const tecla = (e) => {
      if (e.target.closest('input, textarea, select')) return
      const k = e.key
      if (['ArrowRight', 'PageDown', ' '].includes(k)) { e.preventDefault(); ir(indice + 1) }
      else if (['ArrowLeft', 'PageUp'].includes(k)) { e.preventDefault(); ir(indice - 1) }
      else if (k === 'Home') ir(0)
      else if (k === 'End') ir(total - 1)
      else if (k.toLowerCase() === 'n') setNotas((v) => !v)
      else if (k.toLowerCase() === 'g') setGrade((v) => !v)
      else if (k.toLowerCase() === 'f') {
        if (document.fullscreenElement) document.exitFullscreen?.()
        else document.documentElement.requestFullscreen?.().catch(() => {})
      } else if (k === 'Escape') { setNotas(false); setGrade(false) }
    }
    window.addEventListener('keydown', tecla)
    return () => window.removeEventListener('keydown', tecla)
  }, [indice, ir, total])

  const slide = SLIDES[indice]
  return (
    <div className="fixed inset-0 flex items-center justify-center overflow-hidden bg-black">
      <div style={{ width: LARGURA * escala, height: ALTURA * escala }} className="relative">
        <div style={{ transform: `scale(${escala})`, transformOrigin: 'top left' }} className="absolute top-0 left-0">
          <Quadro indice={indice} />
        </div>
      </div>

      {/* Saída direta, sempre visível e discreta */}
      <Link
        to="/"
        className="absolute right-4 top-4 z-20 flex h-10 items-center gap-2 rounded-full border border-white/10 bg-slate-950/75 px-3 text-xs text-slate-300 backdrop-blur-sm transition hover:border-cyan-400/40 hover:text-cyan-300 focus:outline-none focus:ring-2 focus:ring-cyan-400"
        aria-label="Sair da apresentação e abrir a visão geral"
      >
        <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
          <path d="M15 18l-6-6 6-6" />
        </svg>
        <span>Visão geral</span>
      </Link>

      {/* Barra de progresso */}
      <div className="absolute inset-x-0 bottom-0 h-1 bg-white/5">
        <div className="h-1 bg-cyan-400 transition-all" style={{ width: `${((indice + 1) / total) * 100}%` }} />
      </div>

      {/* Controles discretos: aparecem ao passar o mouse no canto inferior direito */}
      <div className="group absolute right-0 bottom-0 flex h-24 w-[420px] items-end justify-end p-4">
        <div className="flex items-center gap-2 rounded-full bg-slate-900/90 px-3 py-2 text-sm text-slate-300 opacity-0 ring-1 ring-white/10 transition group-hover:opacity-100">
          <button onClick={() => setGrade(true)} className="px-2 hover:text-white">Slides (G)</button>
          <button onClick={() => setNotas((v) => !v)} className="px-2 hover:text-white">Notas (N)</button>
          <button onClick={() => ir(indice - 1)} className="px-2 hover:text-white" aria-label="Anterior">←</button>
          <span className="tabular-nums">{indice + 1}/{total}</span>
          <button onClick={() => ir(indice + 1)} className="px-2 hover:text-white" aria-label="Próximo">→</button>
        </div>
      </div>

      {notas && (
        <div className="absolute inset-x-0 bottom-1 bg-slate-900/95 px-8 py-5 text-lg text-slate-200 ring-1 ring-white/10">
          <p className="text-xs uppercase tracking-wider text-cyan-400">
            Notas · slide {indice + 1}: {slide.titulo} · guia: APRESENTACAO.md, seção {slide.secao}
          </p>
          <p className="mt-1">{slide.notas}</p>
        </div>
      )}

      {grade && (
        <div className="absolute inset-0 overflow-auto bg-slate-950/95 p-10" onClick={() => setGrade(false)}>
          <p className="mb-6 text-sm text-slate-400">Escolha um slide (Esc fecha)</p>
          <div className="grid grid-cols-4 gap-4">
            {SLIDES.map((s, i) => (
              <button key={s.id} onClick={() => { ir(i); setGrade(false) }}
                      className={`rounded-xl p-4 text-left ring-1 ${i === indice ? 'bg-cyan-500/20 ring-cyan-400' : 'bg-slate-900 ring-white/10 hover:ring-cyan-400/60'}`}>
                <span className="text-xs text-slate-500">{i + 1}{s.apendice ? ' · apêndice' : ''}</span>
                <span className="block text-base font-medium text-slate-100">{s.titulo}</span>
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
