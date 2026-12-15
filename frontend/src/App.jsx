import { Route, Routes } from 'react-router-dom'
import Apresentacao from './apresentacao/Apresentacao.jsx'
import Layout from './components/Layout.jsx'
import Cliente from './pages/Cliente.jsx'
import Painel from './pages/Painel.jsx'

export default function App() {
  return (
    <Routes>
      {/* Apresentação em tela cheia, sem o cabeçalho do app */}
      <Route path="/apresentacao" element={<Apresentacao />} />
      <Route path="/apresentacao/:numero" element={<Apresentacao />} />
      <Route element={<Layout />}>
        <Route path="/" element={<Painel />} />
        <Route path="/clientes/:id" element={<Cliente />} />
      </Route>
    </Routes>
  )
}
