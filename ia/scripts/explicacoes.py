"""Transforma o resultado do modelo em "motivo provável" + "ação sugerida".

Este arquivo é a parte que o time de negócio pode editar sem mexer no treino. Mudanças aqui valem com
    python ia/scripts/treinar_e_gerar_previsoes.py --so-prever
(não precisa treinar de novo).

Como o motivo é escolhido (ver ia/MODELO.md, decisão 5):
  1. o LightGBM diz quanto cada variável empurrou o risco DESTE cliente para cima (contribuição SHAP);
  2. cada variável pertence a uma família de sinal (familia_de) e as contribuições são somadas por família;
  3. a família acionável com maior soma positiva vira o motivo principal (a família "perfil" nunca vira motivo,
     porque não há ação para "ser B2B" ou "ser do RN");
  4. o texto mostra a variável da família que mais pesou, comparada com a mediana dos clientes ativos na
     mesma data. Uma família só vira motivo se tiver ao menos uma variável descrita em DESCRICAO e pior que a
     mediana (evita textos contraditórios como "1,5 problemas por ponto (mediana 2,9)").
"""

# Variáveis-chave de cada família (as que aparecem nos textos). Usadas também no teste de "lista enxuta"
# do avaliar_backtest.py. As demais colunas do snapshot são classificadas por prefixo em familia_de().
FAMILIAS = {
    "rede": [
        "problemas_por_ponto",              # problemas no Zabbix por ponto ativo (90 dias)
        "graves_por_ponto",                 # problemas de severidade alta/desastre por ponto (90 dias)
        "tempo_medio_resolucao_horas_90d",  # quanto tempo os problemas ficam abertos
        "delta_problemas_zabbix_90d",       # variação contra o snapshot anterior (piorou?)
    ],
    "atendimento": [
        "chamados_por_ponto",
        "chamados_fora_sla_90d",
        "taxa_fora_sla",
        "chamados_repetidos_90d",           # título "(Negócio repetido)" no Bitrix24
        "delta_chamados_90d",
    ],
    "financeiro": [
        "dias_atraso_medio",
        "atraso_sobre_aberto",              # parte do valor em aberto que já está vencida
        "pct_titulos_atrasados_90d",        # % dos títulos vencidos em 90 dias pagos com atraso ou não pagos
        "delta_valor_em_atraso",
    ],
    "contrato": [
        "pedidos_parciais_anteriores",      # já cancelou pontos antes (sinal mais forte da base)
        "pontos_encerrados_90d",
        "delta_pontos_ativos",
        "dias_ate_fim_vigencia",            # negativo = vigência já venceu
    ],
    "perfil": [
        "segmento_empresa",                 # B2B cancela ~3x mais que B2G nesta base
        "pontos_ativos",
    ],
}
# Prefixos para classificar as outras colunas do snapshot (a primeira regra que casar vale).
PREFIXOS = [
    ("rede", ("problemas_", "eventos_zabbix", "severidade_", "hosts_afetados", "tempo_medio_resolucao",
              "graves_por_ponto", "taxa_alta_severidade", "delta_problemas_")),
    ("atendimento", ("chamados_", "taxa_fora_sla", "delta_chamados_")),
    ("financeiro", ("contas_", "valor_em_atraso", "valor_total_em_aberto", "valor_contas_emitidas", "dias_atraso",
                    "atraso_sobre_aberto", "pct_titulos", "delta_valor_em_atraso", "delta_contas_")),
    ("contrato", ("pontos_", "pedidos_parciais", "dias_ate_fim_vigencia", "ocupacao_contrato", "capacidade_maxima",
                  "faturas_", "valor_faturado", "faturado_por_ponto", "delta_pontos_", "delta_valor_faturado")),
]
CATEGORICAS = ["segmento_empresa"]
FAMILIAS_ACIONAVEIS = ["rede", "atendimento", "financeiro", "contrato"]

NOMES_FAMILIA = {
    "rede": "Qualidade da rede",
    "atendimento": "Atendimento",
    "financeiro": "Financeiro",
    "contrato": "Contrato",
    "perfil": "Perfil do cliente",
}

# Como descrever cada variável no texto: (descrição, formato, "pior" quando o valor é...).
# Formato: "int", "dec" (1 casa), "pct" ou "dias". O texto só cita uma variável quando ela está pior que a
# mediana dos clientes ativos na mesma data. Variáveis sem descrição (variações, perfil) não viram texto.
DESCRICAO = {
    "problemas_por_ponto": ("problemas de rede por ponto em 90 dias", "dec", "alto"),
    "graves_por_ponto": ("problemas graves de rede por ponto em 90 dias", "dec", "alto"),
    "tempo_medio_resolucao_horas_90d": ("horas em média para resolver cada problema de rede", "dec", "alto"),
    "chamados_por_ponto": ("chamados por ponto em 90 dias", "dec", "alto"),
    "chamados_fora_sla_90d": ("chamados fora do SLA em 90 dias", "int", "alto"),
    "taxa_fora_sla": ("dos chamados de 90 dias fora do SLA", "pct", "alto"),
    "chamados_repetidos_90d": ("chamados repetidos em 90 dias", "int", "alto"),
    "dias_atraso_medio": ("dias médios de atraso nos títulos em aberto", "int", "alto"),
    "atraso_sobre_aberto": ("do valor em aberto já vencido", "pct", "alto"),
    "pct_titulos_atrasados_90d": ("dos títulos dos últimos 90 dias pagos com atraso", "pct", "alto"),
    "pedidos_parciais_anteriores": ("pedido(s) anterior(es) de cancelamento de pontos", "int", "alto"),
    "pontos_encerrados_90d": ("ponto(s) encerrado(s) em 90 dias", "int", "alto"),
    "dias_ate_fim_vigencia": ("", "dias", "vigencia"),
}
# Vigência entre 90 dias vencida e 180 dias a vencer conta como sinal. Vencida há mais tempo não: 56% dos clientes
# seguem faturando após a "Vigência Fim", o que indica campo desatualizado, não risco.
JANELA_VIGENCIA = (-90, 180)
MARGEM_MEDIANA = 1.5  # só cita a variável se estiver ao menos 50% acima da mediana (ou > 0 se a mediana for 0)

# Ação sugerida e time responsável por motivo principal.
ACOES = {
    "rede": ("Suporte / NOC",
             "Diagnóstico proativo nos pontos com mais quedas, abrir chamado preventivo e ligar para o cliente "
             "com um plano de correção e prazo."),
    "atendimento": ("Suporte",
                    "Revisar os chamados fora do SLA e repetidos, nomear um responsável único pela conta e dar "
                    "retorno ao cliente em até 48 h."),
    "financeiro": ("Financeiro + Comercial",
                   "Contato de cobrança amigável com proposta de renegociação; verificar se o atraso esconde "
                   "insatisfação com o preço."),
    "contrato": ("Comercial",
                 "Reunião de relacionamento: entender a redução de pontos ou antecipar a renovação, com proposta "
                 "de ajuste do contrato."),
    None: ("Comercial",
           "Sem sinal operacional forte: ligação de relacionamento para ouvir o cliente."),
}


def variaveis_chave():
    return [v for vs in FAMILIAS.values() for v in vs]


def familia_de(variavel):
    for fam, vs in FAMILIAS.items():
        if variavel in vs:
            return fam
    for fam, prefixos in PREFIXOS:
        if variavel.startswith(prefixos):
            return fam
    return "perfil"  # cadastro: segmento, área, UF, porte, SLA, dias desde o cadastro...


def _fmt(valor, formato):
    if formato == "pct":
        return f"{valor:.0%}"
    if formato == "dec":
        return f"{valor:.1f}".replace(".", ",")
    return f"{valor:.0f}"


def _pior_que_mediana(var, valor, mediana):
    _, _, direcao = DESCRICAO[var]
    if direcao == "vigencia":
        return JANELA_VIGENCIA[0] <= valor <= JANELA_VIGENCIA[1]
    mediana = mediana if mediana == mediana else 0
    return valor > mediana * MARGEM_MEDIANA if mediana > 0 else valor > 0


def texto_familia(fam, contribuicoes, linha, medianas):
    """Frase legível para uma família, ou None se nenhuma variável dela está pior que a mediana.

    Escolhe, dentro da família, a variável que MAIS empurrou o risco deste cliente (maior contribuição)
    entre as que estão piores que a mediana. Ex.: 'Qualidade da rede: 8,4 problemas de rede por ponto em
    90 dias (mediana dos clientes: 2,1)'.
    """
    candidatas = sorted((v for v in FAMILIAS.get(fam, []) if v in DESCRICAO and contribuicoes.get(v, 0) > 0),
                        key=lambda v: -contribuicoes[v])
    for var in candidatas:
        valor, mediana = linha.get(var), medianas.get(var, float("nan"))
        if valor is None or valor != valor or not _pior_que_mediana(var, valor, mediana):
            continue
        desc, fmt, _ = DESCRICAO[var]
        if var == "dias_ate_fim_vigencia":
            frase = (f"vigência do contrato venceu há {_fmt(-valor, 'int')} dias" if valor < 0
                     else f"vigência do contrato termina em {_fmt(valor, 'int')} dias")
            return f"{NOMES_FAMILIA[fam]}: {frase}"
        ref = f" (mediana dos clientes: {_fmt(mediana, fmt)})" if mediana == mediana else ""
        return f"{NOMES_FAMILIA[fam]}: {_fmt(valor, fmt)} {desc}{ref}"
    return None
