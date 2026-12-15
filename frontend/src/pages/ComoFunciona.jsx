export default function ComoFunciona() {
  return (
    <div className="space-y-8">
      <section>
        <p className="text-sm text-cyan-300">Como funciona</p>
        <h1 className="mt-1 text-3xl font-semibold tracking-tight">Do sinal cruzado à ação prática</h1>
      </section>

      <section className="grid gap-3 md:grid-cols-4">
        {[
          ['1', 'Sistemas', 'Bitrix24, Omie e Zabbix'],
          ['2', 'Cruza por cliente', 'Fotografias mensais das famílias de sinal'],
          ['3', 'Modelo', 'Ensemble estima risco de pedido em 90 dias'],
          ['4', 'Direciona a ação', 'Motivo + ação + time responsável'],
        ].map(([numero, titulo, texto]) => (
          <div key={numero} className="cartao p-5">
            <span className="text-2xl font-semibold text-cyan-300 tabular-nums">{numero}</span>
            <p className="mt-3 font-medium">{titulo}</p>
            <p className="mt-1 text-sm text-slate-400">{texto}</p>
          </div>
        ))}
      </section>

      <section className="grid gap-4 md:grid-cols-2">
        <div className="cartao p-5">
          <p className="text-xs uppercase tracking-wide text-slate-400">Validação temporal</p>
          <div className="mt-4 grid grid-cols-2 gap-4">
            <div>
              <p className="text-base font-semibold text-slate-300">v4</p>
              <p className="mt-1 text-4xl font-semibold tabular-nums text-slate-300">40%</p>
              <p className="mt-2 text-sm leading-snug text-slate-400">Recall no top 10% · AUC 0,68</p>
            </div>
            <div>
              <p className="text-base font-semibold text-cyan-300">v5</p>
              <p className="mt-1 text-4xl font-semibold tabular-nums text-cyan-300">49%</p>
              <p className="mt-2 text-sm leading-snug text-slate-400">Recall no top 10% · AUC 0,78</p>
            </div>
          </div>
          <p className="mt-5 text-sm text-slate-300">Em 25/05/2026, o v5 colocou o cliente 4658 na 3ª posição e o 4561 na 4ª, ambos pedidos reais nos 90 dias seguintes.</p>
        </div>

        <div className="cartao p-5">
          <p className="text-xs uppercase tracking-wide text-slate-400">Como nasce o motivo</p>
          <p className="mt-3 text-sm leading-7 text-slate-300">
            O modelo calcula quanto cada variável empurrou o risco e soma as contribuições em cinco famílias: rede,
            atendimento, financeiro, contrato e perfil. A família acionável com maior contribuição vira o motivo;
            perfil nunca vira motivo.
          </p>
          <div className="mt-3 flex flex-wrap gap-2 text-xs">
            {['Qualidade da rede', 'Atendimento', 'Financeiro', 'Contrato'].map((familia) => (
              <span key={familia} className="rounded bg-white/5 px-2 py-1 ring-1 ring-white/10">{familia}</span>
            ))}
          </div>
        </div>
      </section>

      <section className="grid gap-4 md:grid-cols-2">
        <div className="cartao p-5">
          <p className="text-xs uppercase tracking-wide text-slate-400">Limites</p>
          <ul className="mt-3 space-y-2 text-sm text-slate-300">
            <li>• Probabilidades são baixas por natureza; o score representa posição no ranking.</li>
            <li>• Motivo e campo de cancelamento são sugestões; precisam ser validados pelo time.</li>
            <li>• Encerramento da unidade não deixa sinais operacionais consistentes.</li>
            <li>• Variações pequenas no backtest podem ser ruído.</li>
          </ul>
        </div>
        <div className="cartao p-5">
          <p className="text-xs uppercase tracking-wide text-slate-400">LGPD e integração futura</p>
          <p className="mt-3 text-sm leading-7 text-slate-300">
            O protótipo usa dados fictícios e não expõe CNPJ, contatos ou endereços. Em produção, as integrações
            devem usar APIs com autenticação, minimização de dados e registro humano das decisões.
          </p>
        </div>
      </section>
    </div>
  )
}
