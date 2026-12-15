// Peças visuais dos slides. Tudo é desenhado num "palco" fixo de 1600 x 900 px (16:9),
// que depois é escalado para caber na tela (ver Palco.jsx). Por isso os tamanhos são em px fixos.
import { createContext, useContext } from 'react'
import { MarcaIcone } from '../components/Logo.jsx'
import { MARCA } from '../lib/marca.js'

export const SlideCtx = createContext({ numero: 1, total: 1 })

export function Slide({ sobretitulo, titulo, children, rodape = true, className = '' }) {
  const { numero, total } = useContext(SlideCtx)
  return (
    <div className={`relative flex h-full w-full flex-col overflow-hidden bg-slate-950 px-[88px] pt-[72px] pb-[64px] text-slate-100 ${className}`}>
      <Fundo />
      {sobretitulo && <p className="relative text-[20px] font-semibold uppercase tracking-[0.2em] text-cyan-400">{sobretitulo}</p>}
      {titulo && <h2 className="relative mt-3 max-w-[1300px] text-[54px] font-semibold leading-[1.1] tracking-tight">{titulo}</h2>}
      <div className="relative mt-10 flex min-h-0 flex-1 flex-col">{children}</div>
      {rodape && (
        <div className="absolute inset-x-[88px] bottom-[26px] flex items-center gap-3 text-[16px] text-slate-500">
          <MarcaIcone className="h-6 w-6" />
          <span>{MARCA.nome} · {MARCA.equipe}</span>
          <span className="ml-auto tabular-nums">{numero} / {total}</span>
        </div>
      )}
    </div>
  )
}

// Brilho de fundo discreto (some na impressão sem perder legibilidade)
export function Fundo() {
  return (
    <div aria-hidden className="pointer-events-none absolute inset-0">
      <div className="absolute -top-40 -right-40 h-[520px] w-[520px] rounded-full bg-cyan-500/10 blur-[120px]" />
      <div className="absolute -bottom-52 -left-40 h-[480px] w-[480px] rounded-full bg-violet-600/10 blur-[120px]" />
    </div>
  )
}

export function Cartao({ titulo, children, destaque = false, className = '' }) {
  return (
    <div className={`rounded-3xl p-8 ring-1 ${destaque ? 'bg-cyan-500/10 ring-cyan-400/40' : 'bg-slate-900/80 ring-white/10'} ${className}`}>
      {titulo && <p className={`mb-3 text-[18px] font-semibold uppercase tracking-wider ${destaque ? 'text-cyan-300' : 'text-slate-400'}`}>{titulo}</p>}
      <div className="text-[26px] leading-snug">{children}</div>
    </div>
  )
}

export function Numero({ valor, rotulo, cor = 'text-slate-50', tamanho = 'text-[96px]' }) {
  return (
    <div>
      <p className={`${tamanho} whitespace-nowrap font-semibold leading-none tracking-tight tabular-nums ${cor}`}>{valor}</p>
      <p className="mt-3 text-[24px] text-slate-400">{rotulo}</p>
    </div>
  )
}

// Barras horizontais. itens: [{ rotulo, valor, texto?, apagado? }]
export function Barras({ itens, cor = 'bg-cyan-400', largura = 'w-[360px]', larguraTexto = 'w-[190px]' }) {
  const max = Math.max(...itens.map((i) => i.valor))
  return (
    <div className="space-y-4">
      {itens.map((i) => (
        <div key={i.rotulo} className={`flex items-center gap-5 text-[24px] ${i.apagado ? 'opacity-45' : ''}`}>
          <span className={`${largura} shrink-0 truncate`}>{i.rotulo}</span>
          <span className="h-5 flex-1 rounded-full bg-white/5">
            <span className={`block h-5 rounded-full ${i.apagado ? 'bg-slate-500' : cor}`} style={{ width: `${(i.valor / max) * 100}%` }} />
          </span>
          <span className={`${larguraTexto} shrink-0 whitespace-nowrap text-right tabular-nums text-slate-300`}>{i.texto ?? i.valor}</span>
        </div>
      ))}
    </div>
  )
}

export function Tabela({ colunas, linhas, tamanho = 'text-[24px]' }) {
  return (
    <table className={`w-full ${tamanho}`}>
      <thead>
        <tr className="border-b border-white/15 text-left text-[18px] uppercase tracking-wider text-slate-400">
          {colunas.map((c) => <th key={c} className="py-3 pr-6 font-semibold">{c}</th>)}
        </tr>
      </thead>
      <tbody className="divide-y divide-white/5">
        {linhas.map((l, i) => (
          <tr key={i}>{l.map((cel, j) => <td key={j} className="py-3 pr-6 align-top">{cel}</td>)}</tr>
        ))}
      </tbody>
    </table>
  )
}

// Fluxo de etapas com setas. etapas: [{ titulo, texto }]
export function Fluxo({ etapas }) {
  return (
    <div className="flex items-stretch gap-4">
      {etapas.map((e, i) => (
        <div key={e.titulo} className="flex flex-1 items-center gap-4">
          <div className="flex h-full flex-1 flex-col rounded-3xl bg-slate-900/80 p-6 ring-1 ring-white/10">
            <p className="text-[18px] font-semibold uppercase tracking-wider text-cyan-300">{i + 1}. {e.titulo}</p>
            <p className="mt-2 text-[22px] leading-snug text-slate-200">{e.texto}</p>
          </div>
          {i < etapas.length - 1 && <span className="text-[40px] text-cyan-400">→</span>}
        </div>
      ))}
    </div>
  )
}

export function Selo({ children, cor = 'bg-cyan-400/15 text-cyan-200 ring-cyan-400/40' }) {
  return <span className={`inline-flex items-center rounded-full px-4 py-1 text-[20px] font-medium ring-1 ${cor}`}>{children}</span>
}
