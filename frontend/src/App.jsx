import { Route, Routes } from 'react-router-dom'
import Layout from './components/Layout.jsx'
import Cliente from './pages/Cliente.jsx'
import Painel from './pages/Painel.jsx'

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route path="/" element={<Painel />} />
        <Route path="/clientes/:id" element={<Cliente />} />
      </Route>
    </Routes>
  )
}
