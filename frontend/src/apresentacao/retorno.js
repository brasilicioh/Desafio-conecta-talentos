// Lembra de qual slide o apresentador saiu para a demo, para o botão "Voltar à apresentação".
// sessionStorage pode falhar (modo privado, bloqueios): por isso o try/catch.
const CHAVE = 'canudo:voltar-apresentacao'

export function salvarRetorno(numero) {
  try { sessionStorage.setItem(CHAVE, String(numero)) } catch { /* sem armazenamento: sem botão de volta */ }
}

export function lerRetorno() {
  try { return sessionStorage.getItem(CHAVE) } catch { return null }
}

export function limparRetorno() {
  try { sessionStorage.removeItem(CHAVE) } catch { /* nada a fazer */ }
}
