import { Route, Routes } from 'react-router-dom'
import Apresentacao from './apresentacao/Apresentacao.jsx'
import Layout from './components/Layout.jsx'
import Cliente from './pages/Cliente.jsx'
import Painel from './pages/Painel.jsx'
import VisaoGeral from './pages/VisaoGeral.jsx'
import Times from './pages/Times.jsx'
import ComoFunciona from './pages/ComoFunciona.jsx'

export default function App() {
  return (
    <Routes>
      {/* Apresentação em tela cheia, sem o cabeçalho do app */}
      <Route path="/apresentacao" element={<Apresentacao />} />
      <Route path="/apresentacao/:numero" element={<Apresentacao />} />
      <Route element={<Layout />}>
        <Route path="/" element={<VisaoGeral />} />
        <Route path="/clientes" element={<Painel />} />
        <Route path="/clientes/:id" element={<Cliente />} />
        <Route path="/times" element={<Times />} />
        <Route path="/como-funciona" element={<ComoFunciona />} />
      </Route>
    </Routes>
  )
}
