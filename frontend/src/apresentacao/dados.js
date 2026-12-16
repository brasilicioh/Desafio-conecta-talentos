// TODOS os números exibidos nos slides vêm deste arquivo: slides.jsx não tem números escritos à mão.
// Se os dados ou o modelo mudarem, atualize aqui (os comentários dizem de qual arquivo de ia/saidas/ vem cada valor)
// e os mesmos números em APRESENTACAO.md (raiz), que é a fonte de verdade dos textos.
// Marcados com ⟳: mudam quando o modelo é retreinado. O slide "Hoje" busca os seus ao vivo na API (/api/resumo)
// e usa HOJE só como reserva.

export const BASE = {
  periodo: '01/09/2024 a 31/08/2026',
  clientes: 1000, ativos: 920, cancelados: 80,
  b2g: 698, b2b: 302,
  pontos: 4579,
  registros: '258 mil',
  tabelas: [
    { arquivo: 'Empresas', sistema: 'Bitrix24', linhas: '1.000' },
    { arquivo: 'Pontos (instalações)', sistema: 'Bitrix24', linhas: '4.579' },
    { arquivo: 'Chamados de suporte', sistema: 'Bitrix24', linhas: '15.831' },
    { arquivo: 'Faturamento mensal', sistema: 'Bitrix24', linhas: '21.484' },
    { arquivo: 'Pedidos de cancelamento', sistema: 'Bitrix24', linhas: '138' },
    { arquivo: 'Clientes financeiros', sistema: 'Omie', linhas: '1.045' },
    { arquivo: 'Contas a receber', sistema: 'Omie', linhas: '21.484' },
    { arquivo: 'Eventos de rede', sistema: 'Zabbix', linhas: '192.701' },
  ],
  armadilhas: [
    'Três formatos de data: ISO com fuso, dd/mm/aaaa e Unix em UTC',
    'Zabbix em pares: início e recuperação de cada problema',
    'Omie sem o ID do CRM: ligação pelo CNPJ',
    'Status "de hoje" reconstruído para cada data do passado',
  ],
  chamadosForaSla: '31,6%', chamadosRepetidos: '6,8%', problemasRede: '96.353',
  titulosComAtraso: '42%',
}

export const CANCELAMENTOS = {
  pedidos: 138, clientes: 123, contrato: 80, pontos: 58,
  perdaMensal: 'R$ 926,6 mil', perdaAnual: 'R$ 11,1 mi',
  previsiveis: '64,5%',
  motivos: [ // receita mensal perdida, em R$ mil
    { rotulo: 'Instabilidade / qualidade', pedidos: 32, valor: 257, evitavel: true },
    { rotulo: 'Preço', pedidos: 24, valor: 249, evitavel: true },
    { rotulo: 'Encerramento da unidade', pedidos: 49, valor: 185, evitavel: false },
    { rotulo: 'Comunicação', pedidos: 16, valor: 140, evitavel: true },
    { rotulo: 'Atendimento', pedidos: 12, valor: 67, evitavel: true },
    { rotulo: 'Fim de contrato / licitação', pedidos: 5, valor: 28, evitavel: true },
  ],
  b2bContratos: '14,9%', b2gContratos: '5,0%',
}

// Slide "Três achados" (APRESENTACAO.md, seção 6)
export const ACHADOS = {
  imprevisivel: '35%',          // pedidos por "Encerramento da unidade" / total de pedidos
  parcialVezes: '8x',           // taxa com pedido parcial anterior / sem (arredondado)
  parcialComPedido: '10,1%',    // ⟳ taxa de novo pedido em 90 dias para quem já tem pedido parcial
  parcialSemPedido: '1,2%',     // ⟳ idem para quem não tem
  parcialDepoisTotal: '15 de 58', // clientes com pedido parcial que depois pediram o contrato inteiro
  b2bVezes: '3x',               // 14,9% / 5,0% de contratos perdidos
}

// Validação na data de corte (APRESENTACAO.md, seção 9)
export const VALIDACAO = {
  pedidosAbertos: 4,            // ⟳ clientes ativos com pedido aberto em 31/08; todos em alto ou crítico
  casos: [                      // ⟳ motivo apontado pelo modelo × motivo declarado no pedido
    { cliente: '4706', sistema: 'rede', cliente_disse: 'instabilidade' },
    { cliente: '6366', sistema: 'financeiro', cliente_disse: 'preço' },
  ],
}

// Frase de exemplo do slide "Do risco à ação" ⟳ (fatores do cliente 1282 em /api/clientes/1282)
export const EXEMPLO_FRASE = '8,2 problemas de rede por ponto em 90 dias (mediana: 2,9)'

// Média nos 90 dias antes do pedido (APRESENTACAO.md, seção 6)
export const SINAIS = {
  colunas: ['Quedas por ponto', 'Chamados fora do SLA', 'Chamados repetidos', 'Faturas com atraso'],
  linhas: [
    { motivo: 'Instabilidade', valores: ['8,4', '4,8', '1,3', '24%'], destaques: [0, 1, 2] },
    { motivo: 'Atendimento', valores: ['3,4', '2,3', '0,9', '31%'], destaques: [1, 2] },
    { motivo: 'Comunicação', valores: ['4,5', '2,1', '0,2', '38%'], destaques: [0, 1] },
    { motivo: 'Preço', valores: ['2,8', '0,9', '0,0', '76%'], destaques: [3] },
    { motivo: 'Encerramento da unidade', valores: ['2,9', '0,8', '0,1', '44%'], destaques: [] },
    { motivo: 'Clientes ativos (referência)', valores: ['2,7', '0,8', '0,15', '43%'], destaques: [], referencia: true },
  ],
}

export const MODELO = {
  algoritmos: ['Random Forest', 'Extra Trees', 'Regressão logística'], // v6: média dos rankings, calibrada
  variaveis: 56, variaveisLogistica: 19,
  linhasTreino: '17.114', positivos: 235, clientesComPedido: 74, datas: 19,
  configuracoes: '70+', // configurações testadas na bancada (ia/saidas/experimentos/resultados.csv)
  familias: [ // peso no modelo ⟳ (ia/saidas/treino_v6/importancia_por_familia.csv)
    { rotulo: 'Qualidade da rede', valor: 26 }, { rotulo: 'Atendimento', valor: 23 },
    { rotulo: 'Contrato', valor: 22 }, { rotulo: 'Financeiro', valor: 17 }, { rotulo: 'Perfil (cadastro)', valor: 13 },
  ],
}

// Slide "Como escolhemos o algoritmo": caminho do mapa "Choosing the right estimator" do scikit-learn.
// Acertos no top 10% nas 6 datas de desenvolvimento (v5 = 36). Fonte: ia/MODELO.md, seção 3 (fase B).
export const MAPA = {
  referenciaV5: 36,
  etapas: [
    { etapa: 'Linear SVC / regressão logística', acertos: '37–39', veredito: 'empate' },
    { etapa: 'Naive Bayes', acertos: '39', veredito: 'empate, mas lista imprecisa' },
    { etapa: 'kNN', acertos: '28–29', veredito: 'pior' },
    { etapa: 'SVC (kernel RBF)', acertos: '28', veredito: 'pior' },
    { etapa: 'Ensembles: Random Forest / Extra Trees', acertos: '42 / 39', veredito: 'melhores', destaque: true },
    { etapa: 'Fora do mapa: boosting, CatBoost, rede neural', acertos: '36 / 33 / 27', veredito: 'não superaram' },
  ],
}

export const RESULTADOS = {
  v4: { auc: '0,68', recall: 40, top50: 32, acertos: 44 },
  v5: { auc: '0,78', recall: 49, top50: 48, acertos: 54 },
  v6: { auc: '0,84', recall: 62, top50: 56, acertos: 69 }, // ⟳ ia/saidas/treino_v6/backtest_resumo.csv (config G)
  total: 111, pedidosDistintos: 'cerca de 40', datas: 10,
  ganho: '+15', ic: '+1 a +27',        // ⟳ v6 − v5 (ia/saidas/treino_v6/backtest_intervalos.csv)
  ganhoV4: '+25', icV4: '+9 a +44',    // ⟳ v6 − v4
  lift: '~6x',                         // ⟳ precisão no top 10% (7,5%) / taxa base (1,2%)
  receitaTop10: { v5: '39%', v6: '60%' }, // ⟳ receita perdida em pedidos que estava no top 10%
  confirmacao: { v5: 18, v6: 25 },     // ⟳ acertos nas 4 datas reservadas (nunca usadas para escolher)
  mudancas: [
    { mudanca: 'Prever 90 dias (era 30)', efeito: 'AUC 0,68 → 0,79 · recall 40% → 51%' },
    { mudanca: 'Tirar "Encerramento da unidade" do treino', efeito: 'AP 0,14 → 0,18 · top 50: 39 → 47' },
    { mudanca: 'Manter quem cancelou só alguns pontos', efeito: '+39 clientes ativos com nota' },
    { mudanca: 'Contar pedidos ainda em andamento', efeito: 'rótulo correto (ex.: cliente 4658)' },
    { mudanca: 'v6: florestas + logística, sem variáveis de cadastro', efeito: 'recall 49% → 62% · AUC 0,78 → 0,84' },
  ],
  exemplo: [ // se tivéssemos rodado em 25/05/2026 ⟳ (ia/saidas/treino_v6/backtest_2026-05-25_exemplo.csv)
    { cliente: '4658', fato: 'pediu o contrato inteiro em 29/07 (preço)', v4: 'sem nota', v5: '3º', v6: '2º' },
    { cliente: '2480', fato: 'pediu cancelamento (instabilidade)', v4: '11º', v5: '12º', v6: '4º' },
    { cliente: '4561', fato: 'pediu cancelamento (instabilidade)', v4: '244º', v5: '4º', v6: '18º' },
    { cliente: '6366', fato: 'pediu cancelamento (preço)', v4: '52º', v5: '160º', v6: '28º' },
    { cliente: '3629', fato: 'pediu cancelamento (preço)', v4: '7º', v5: '15º', v6: '61º' },
  ],
}

// Situação em 31/08/2026 ⟳ (fallback caso a API não responda)
export const HOJE = {
  receita_em_risco: 1016844, receita_mensal_total: 10678883, perda_esperada_anual: 1531470,
  por_nivel: { 'crítico': 28, alto: 64, 'médio': 185, baixo: 643 },
  pedidos_em_andamento: 4,
  por_motivo: [
    { nome: 'Atendimento', clientes: 35, receita_mensal: 429177 },
    { nome: 'Qualidade da rede', clientes: 22, receita_mensal: 252045 },
    { nome: 'Financeiro', clientes: 21, receita_mensal: 196128 },
    { nome: 'Contrato', clientes: 13, receita_mensal: 129127 },
    { nome: 'Sem sinal operacional forte', clientes: 1, receita_mensal: 10366 },
  ],
}

export const DEMO = [
  { id: 1282, nome: 'Parque Eólico Ventos Azul', resumo: 'Quedas 3x acima da mediana, já cancelou um ponto em maio, faturamento caiu de R$ 20,6 mil para R$ 16,1 mil.' },
  { id: 4706, nome: 'Secretaria de Educação Lagoa Firme', resumo: 'Abriu pedido em 26/08 por instabilidade, o mesmo motivo que o sistema aponta.' },
  { id: 2967, nome: 'Logística Aurora Mansa', resumo: '15,7 quedas por ponto (5x a mediana) e 6 chamados fora do SLA.' },
  { id: 6489, nome: 'Subestação Ventos Clara', resumo: '99 dias médios de atraso: a ação vai para Financeiro + Comercial.' },
]

export const ACOES = [
  { motivo: 'Qualidade da rede', time: 'Suporte / NOC', acao: 'Diagnóstico proativo nos pontos com mais quedas, chamado preventivo e ligação com plano de correção.' },
  { motivo: 'Atendimento', time: 'Suporte', acao: 'Revisar chamados fora do SLA e repetidos, responsável único pela conta, retorno em até 48 h.' },
  { motivo: 'Financeiro', time: 'Financeiro + Comercial', acao: 'Cobrança amigável com renegociação; checar se o atraso esconde insatisfação com preço.' },
  { motivo: 'Contrato', time: 'Comercial', acao: 'Reunião de relacionamento: entender a redução de pontos ou antecipar a renovação.' },
]

export const STACK = [
  { camada: 'IA', itens: ['Python', 'pandas', 'scikit-learn', 'LightGBM (SHAP)'] },
  { camada: 'API', itens: ['FastAPI', 'Pydantic', 'pytest', 'OpenAPI'] },
  { camada: 'Interface', itens: ['React 19', 'Vite 8', 'Tailwind CSS 4', 'React Router'] },
  { camada: 'Nuvem', itens: ['Vercel', 'GitHub'] },
]

export const INTEGRACAO = [
  { sistema: 'Bitrix24', endpoints: 'crm.company.list · crm.item.list · crm.deal.list · tasks.task.add' },
  { sistema: 'Omie', endpoints: 'ListarClientes · ListarContasReceber (ligação por CNPJ)' },
  { sistema: 'Zabbix', endpoints: 'event.get (tag = etiqueta do ponto)' },
]

export const PROCESSO = [
  { etapa: 'Entender e explorar', texto: 'Desafio, dicionário e armadilhas da base; cruzar 8 tabelas e comparar quem saiu com quem ficou' },
  { etapa: 'v1–v4', texto: 'Regressão logística, random forest, PyTorch e uma bateria de boostings: pouca diferença entre eles' },
  { etapa: 'Insight', texto: 'O problema era a formulação (30 dias, rótulo com ruído), não o algoritmo' },
  { etapa: 'v5', texto: '90 dias, rótulo limpo, sinais novos, explicação por família; cada mudança medida sozinha' },
  { etapa: 'v6', texto: 'Com a pergunta certa, o mapa do scikit-learn etapa por etapa: florestas venceram (49% → 62%)' },
  { etapa: 'Produto', texto: 'Quem · por quê · o que fazer · quem faz' },
]

export const REFERENCIAS = [
  'Reichheld & Sasser. Zero Defections: Quality Comes to Services. Harvard Business Review, 1990.',
  'Reichheld. The Loyalty Effect. Harvard Business School Press, 1996.',
  'Gainsight. Customer Health Score Explained (gainsight.com/guides/customer-health-scores).',
  'scikit-learn. Choosing the right estimator (mapa de estimadores). scikit-learn.org, 2026.',
  'Breiman. Random Forests. Machine Learning, 2001.',
  'Geurts, Ernst & Wehenkel. Extremely Randomized Trees. Machine Learning, 2006.',
  'Lundberg & Lee. A Unified Approach to Interpreting Model Predictions (SHAP). NeurIPS, 2017.',
  'Pedregosa et al. Scikit-learn: Machine Learning in Python. JMLR, 2011.',
  'López de Prado. Advances in Financial Machine Learning (purga e embargo). Wiley, 2018.',
]
