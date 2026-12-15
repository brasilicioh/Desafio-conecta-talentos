import { useEffect, useState } from 'react'

// Hook simples de carregamento. Se o projeto crescer, troque por TanStack Query.
export function useApi(fn, deps = []) {
  const [estado, setEstado] = useState({ dados: null, erro: null, carregando: true })
  useEffect(() => {
    let ativo = true
    setEstado((s) => ({ ...s, carregando: true }))
    fn()
      .then((dados) => ativo && setEstado({ dados, erro: null, carregando: false }))
      .catch((erro) => ativo && setEstado({ dados: null, erro, carregando: false }))
    return () => { ativo = false }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps)
  return estado
}
