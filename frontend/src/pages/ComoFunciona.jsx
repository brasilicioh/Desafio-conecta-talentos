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
          ['3', 'Modelo', 'Random Forest + Extra Trees + regressão logística estimam o risco de pedido em 90 dias'],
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
          <div className="mt-4 grid grid-cols-3 gap-4">
            {[
              ['v4', '40%', 'AUC 0,68', false],
              ['v5', '49%', 'AUC 0,78', false],
              ['v6 (atual)', '62%', 'AUC 0,84', true],
            ].map(([versao, recall, auc, atual]) => (
              <div key={versao}>
                <p className={`text-base font-semibold ${atual ? 'text-cyan-300' : 'text-slate-300'}`}>{versao}</p>
                <p className={`mt-1 text-4xl font-semibold tabular-nums ${atual ? 'text-cyan-300' : 'text-slate-300'}`}>{recall}</p>
                <p className="mt-2 text-sm leading-snug text-slate-400">Pedidos no top 10% · {auc}</p>
              </div>
            ))}
          </div>
          <p className="mt-5 text-sm leading-6 text-slate-300">
            <b>Pedidos no top 10%:</b> pegamos os 10% de clientes com nota mais alta e conferimos quantos dos pedidos de
            cancelamento dos 90 dias seguintes estavam nessa lista. No v6, 62 de cada 100 pedidos estavam lá.
          </p>
          <p className="mt-2 text-sm leading-6 text-slate-300">
            <b>AUC:</b> a chance de o modelo dar nota maior para um cliente que pediu cancelamento do que para um que
            ficou, sorteando um de cada. 0,5 é um palpite ao acaso; 1,0 seria perfeito. O v6 tem 0,84.
          </p>
          <p className="mt-2 text-sm leading-6 text-slate-400">
            Teste no passado em 10 datas: o modelo treina só com o que se sabia em cada data e é conferido nos 90 dias
            seguintes. O v6 (Random Forest + Extra Trees + regressão logística) capturou 15 pedidos a mais que o v5 e
            concentrou no top 10% 60% da receita que de fato foi perdida.
          </p>
        </div>

        <div className="cartao p-5">
          <p className="text-xs uppercase tracking-wide text-slate-400">Como nasce o motivo</p>
          <p className="mt-3 text-sm leading-7 text-slate-300">
            Para cada cliente, calculamos quanto cada sinal empurrou a nota para cima (método SHAP) e somamos esses
            pesos em cinco grupos: rede, atendimento, financeiro, contrato e perfil. O grupo que mais pesou vira o
            motivo. Perfil (ex.: ser B2B) nunca vira motivo, porque não há ação para ele.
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
            <li>• O motivo e a ação são sugestões: quem decide é o time do Grupo Interjato que atende o cliente (Suporte, NOC, Financeiro ou Comercial).</li>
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
