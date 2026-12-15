from pathlib import Path
import re
import unicodedata
import pandas as pd

# -----------------------------------------------------------------------------
# Monta a base de treino: uma linha por (cliente, data de referência), com variáveis dos
# 90 dias anteriores e o rótulo "pediu cancelamento nos 90 dias seguintes".
# Versão v5. Diferenças para o v4 estão marcadas com "v5" e explicadas em ia/MODELO.md.
# A versão anterior está em ia/_arquivo_v4/ (pode ser apagada quando não precisar mais comparar).
# -----------------------------------------------------------------------------
RAIZ = Path(__file__).resolve().parents[2]
PASTA = RAIZ / "dados" / "brutos" / "datasets_pacote_alunos_v1" / "dados"
SAIDA = RAIZ / "dados" / "processados"
ARQUIVOS = {
    "empresas": "bitrix_empresas.xlsx",
    "pontos": "bitrix_pontos.xlsx",
    "chamados": "bitrix_chamados_suporte.xlsx",
    "faturamento": "bitrix_faturamento.xlsx",
    "cancelamentos": "bitrix_cancelamentos.xlsx",
    "omie_clientes": "omie_clientes.xlsx",
    "contas": "omie_contas_receber.xlsx",
    "zabbix": "zabbix_eventos.xlsx",
}
DATA_INICIAL = "2024-12-01"
# v5: último snapshot cuja janela de 90 dias termina até a data de corte (31/08/2026).
# 2026-05-25 + 90 dias = 2026-08-23. O próximo da cadência (2026-06-24) já não teria rótulo completo.
DATA_FINAL = "2026-05-25"
DIAS_OBSERVACAO = 90   # olha 90 dias para trás para montar as variáveis
CADENCIA_DIAS = 30     # um snapshot a cada 30 dias
HORIZONTE_DIAS = 90    # v5: prevê pedidos nos 90 dias seguintes (era 30 no v4). É o que o desafio pergunta.
# Motivo excluído do alvo: não deixa sinal nos dados (ver ia/MODELO.md, decisão 2).
MOTIVOS_SEM_SINAL = {"Encerramento da unidade"}
TOLERANCIA_ATRASO_DIAS = 5  # pagamento até 5 dias após o vencimento não conta como atraso
TOLERANCIAS_EXTRAS = (0, 15)  # v6: mesma variável com outras tolerâncias (análise de sensibilidade)
DIAS_RECENTES = 30            # v6: janela curta para medir tendência (últimos 30 dias contra os 90)
FUSO_SNAPSHOTS = "America/Sao_Paulo"
ARQUIVO_SAIDA = "snapshots_clientes.csv"


# -----------------------------------------------------------------------------
# FUNÇÕES AUXILIARES
# -----------------------------------------------------------------------------
def ler_planilhas():
    dados = {}
    ausentes = [nome for nome in ARQUIVOS.values() if not (PASTA / nome).exists()]
    if ausentes:
        raise FileNotFoundError(
            "Não encontrei estas planilhas na pasta do script:\n- " +
            "\n- ".join(ausentes)
        )
    for chave, nome in ARQUIVOS.items():
        dados[chave] = pd.read_excel(PASTA / nome)
    return dados


def exigir_colunas(df, nome, colunas):
    faltantes = [c for c in colunas if c not in df.columns]
    if faltantes:
        raise ValueError(f"Na planilha {nome}, faltam as colunas: {faltantes}")


def data_iso(serie):
    """Datas ISO com ou sem fuso, como as exportadas pelo Bitrix."""
    return pd.to_datetime(serie, errors="coerce", utc=True)


def data_br(serie):
    """Datas brasileiras dd/mm/aaaa, como as exportadas pelo Omie/Bitrix."""
    return pd.to_datetime(serie, errors="coerce", dayfirst=True, utc=True)


def numero(serie):
    return pd.to_numeric(serie, errors="coerce").fillna(0)


def id_texto(serie):
    return serie.astype("string").str.strip().str.replace(r"\.0$", "", regex=True)


def nome_coluna_seguro(valor):
    texto = unicodedata.normalize("NFKD", str(valor))
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    texto = re.sub(r"[^a-zA-Z0-9]+", "_", texto.lower()).strip("_")
    return texto or "sem_categoria"


def somar_por_cliente(df, coluna_valor, nome_saida):
    if df.empty:
        return pd.Series(dtype="float64", name=nome_saida)
    return df.groupby("cliente_id")[coluna_valor].sum().rename(nome_saida)


def contar_por_cliente(df, nome_saida):
    if df.empty:
        return pd.Series(dtype="int64", name=nome_saida)
    return df.groupby("cliente_id").size().rename(nome_saida)


def adicionar_serie(base, serie, nome=None):
    if serie is None:
        return
    if nome is not None:
        serie = serie.rename(nome)
    base[serie.name] = serie


def validar_relacionamentos(dados):
    empresas = dados["empresas"]
    pontos = dados["pontos"]
    chamados = dados["chamados"]
    faturamento = dados["faturamento"]
    cancelamentos = dados["cancelamentos"]
    omie_clientes = dados["omie_clientes"]
    contas = dados["contas"]
    zabbix = dados["zabbix"]

    ids_empresas = set(id_texto(empresas["ID"]).dropna())
    ids_omie = set(id_texto(omie_clientes["codigo_cliente_omie"]).dropna())
    cnpj_omie = set(omie_clientes["cnpj_cpf"].astype(str).str.replace(r"\D", "", regex=True))
    etiquetas = set(pontos["Etiqueta"].astype(str).str.strip())

    verificacoes = {
        "pontos sem empresa": (~id_texto(pontos["Cliente (ID da empresa)"]).isin(ids_empresas)).sum(),
        "chamados sem empresa": (~id_texto(chamados["Cliente (ID da empresa)"]).isin(ids_empresas)).sum(),
        "faturamento sem empresa": (~id_texto(faturamento["Cliente (ID da empresa)"]).isin(ids_empresas)).sum(),
        "cancelamentos sem empresa": (~id_texto(cancelamentos["Cliente (ID da empresa)"]).isin(ids_empresas)).sum(),
        "empresas sem Omie por CNPJ": (~empresas["CNPJ"].astype(str).str.replace(r"\D", "", regex=True).isin(cnpj_omie)).sum(),
        "contas sem cliente Omie": (~id_texto(contas["codigo_cliente_fornecedor"]).isin(ids_omie)).sum(),
        "eventos Zabbix sem ponto": (~zabbix["tag_CODIGO_INTEGRACAO_PONTO_ACESSO"].astype(str).str.strip().isin(etiquetas)).sum(),
    }
    if any(verificacoes.values()):
        detalhes = "\n".join(f"- {k}: {v}" for k, v in verificacoes.items())
        raise ValueError("Foram encontrados problemas nos relacionamentos:\n" + detalhes)
    return verificacoes


def preparar_dados(dados):
    # Empresas
    empresas = dados["empresas"].copy()
    exigir_colunas(empresas, ARQUIVOS["empresas"], [
        "ID", "Criado em", "CNPJ", "Segmento da Empresa", "Área de atuação Empresa",
        "Tipo de contrato", "SLA Base", "Porte", "Colaboradores", "UF", "Município",
        "Capacidade Máxima de Pontos"
    ])
    empresas["cliente_id"] = id_texto(empresas["ID"])
    empresas["criado_em"] = data_iso(empresas["Criado em"])
    empresas = empresas.drop_duplicates("cliente_id").set_index("cliente_id", drop=False)

    # Pontos: não usar o campo atual "Ponto Ativo" em snapshots históricos.
    pontos = dados["pontos"].copy()
    exigir_colunas(pontos, ARQUIVOS["pontos"], [
        "ID", "Cliente (ID da empresa)", "Etiqueta", "Data Início Contrato", "Data Fim Contrato"
    ])
    pontos["cliente_id"] = id_texto(pontos["Cliente (ID da empresa)"])
    pontos["ponto_inicio"] = data_iso(pontos["Data Início Contrato"])
    pontos["ponto_fim"] = data_iso(pontos["Data Fim Contrato"])

    # Chamados: recriar as datas a partir das colunas originais.
    chamados = dados["chamados"].copy()
    exigir_colunas(chamados, ARQUIVOS["chamados"], [
        "Cliente (ID da empresa)", "Data Criação do Ticket", "Data de fechamento",
        "[Suporte] - Prazo (SLA)", "[Suporte] - Problema", "[Suporte] Escalonamento"
    ])
    chamados["cliente_id"] = id_texto(chamados["Cliente (ID da empresa)"])
    chamados["abertura"] = data_iso(chamados["Data Criação do Ticket"])
    chamados["fechamento"] = data_iso(chamados["Data de fechamento"])
    chamados["prazo_sla"] = data_iso(chamados["[Suporte] - Prazo (SLA)"])
    # v5: o Bitrix marca no título quando o cliente já tinha chamado parecido aberto recentemente.
    chamados["repetido"] = chamados["Título"].astype(str).str.contains("Negócio repetido", regex=False)

    # Faturamento: Competência a Faturar é a data de referência temporal.
    faturamento = dados["faturamento"].copy()
    exigir_colunas(faturamento, ARQUIVOS["faturamento"], [
        "Cliente (ID da empresa)", "Competência a Faturar", "Valor Bruto da Nota",
        "Quantidade de pontos faturados"
    ])
    faturamento["cliente_id"] = id_texto(faturamento["Cliente (ID da empresa)"])
    faturamento["competencia"] = data_br(faturamento["Competência a Faturar"])
    faturamento["valor"] = numero(faturamento["Valor Bruto da Nota"])
    faturamento["pontos_faturados"] = numero(faturamento["Quantidade de pontos faturados"])
    # v5: fim da vigência do contrato (um valor por cliente nesta base). Contrato perto do fim é sinal citado no desafio.
    vigencia_fim = data_br(faturamento["Vigência Fim"]).groupby(faturamento["cliente_id"]).max()

    # Contas Omie: ignorar status atual; reconstruir a situação na data do snapshot.
    contas = dados["contas"].copy()
    exigir_colunas(contas, ARQUIVOS["contas"], [
        "codigo_cliente_fornecedor", "data_emissao", "data_vencimento",
        "data_pagamento", "valor_documento"
    ])
    mapa_cnpj = dados["omie_clientes"][["codigo_cliente_omie", "cnpj_cpf"]].copy()
    mapa_cnpj["cnpj_limpo"] = mapa_cnpj["cnpj_cpf"].astype(str).str.replace(r"\D", "", regex=True)
    empresas_cnpj = empresas[["CNPJ"]].copy()
    empresas_cnpj["cnpj_limpo"] = empresas_cnpj["CNPJ"].astype(str).str.replace(r"\D", "", regex=True)
    mapa_omie = mapa_cnpj.merge(empresas_cnpj.reset_index()[["cliente_id", "cnpj_limpo"]], on="cnpj_limpo", how="inner")
    codigo_para_cliente = dict(zip(id_texto(mapa_omie["codigo_cliente_omie"]), mapa_omie["cliente_id"]))
    contas["cliente_id"] = id_texto(contas["codigo_cliente_fornecedor"]).map(codigo_para_cliente)
    contas["emissao"] = data_br(contas["data_emissao"])
    contas["vencimento"] = data_br(contas["data_vencimento"])
    contas["pagamento"] = data_br(contas["data_pagamento"])
    contas["valor"] = numero(contas["valor_documento"])

    # Cancelamentos. v5: um pedido conta a partir da data em que foi aberto, em QUALQUER etapa.
    # No v4 só a etapa "Finalizado" contava; com isso pedidos ainda em andamento (ex.: cliente 4658, que pediu
    # o cancelamento do contrato em 29/07/2026) viravam "não cancelou" no rótulo. Pedir já é o evento que
    # o desafio quer antecipar.
    cancelamentos = dados["cancelamentos"].copy()
    exigir_colunas(cancelamentos, ARQUIVOS["cancelamentos"], [
        "Cliente (ID da empresa)", "Etapa", "Criado em",
        "[Cancelamento] - Tipo de cancelamento", "[Sugerido] Categoria do motivo"
    ])
    cancelamentos["cliente_id"] = id_texto(cancelamentos["Cliente (ID da empresa)"])
    cancelamentos["data_cancelamento"] = data_iso(cancelamentos["Criado em"])
    cancelamentos["contrato_completo"] = cancelamentos["[Cancelamento] - Tipo de cancelamento"].astype(str).str.casefold().str.startswith("contrato")
    cancelamentos["motivo"] = cancelamentos["[Sugerido] Categoria do motivo"].astype(str).str.strip()
    cancelamentos["sem_sinal"] = cancelamentos["motivo"].isin(MOTIVOS_SEM_SINAL)
    primeira_solicitacao = cancelamentos.groupby("cliente_id")["data_cancelamento"].min()
    # v5: o cliente só sai da base depois de pedir o cancelamento do CONTRATO COMPLETO.
    # No v4 ele saía no primeiro pedido de qualquer tipo; com isso 39 clientes ativos que já tinham
    # cancelado alguns pontos ficavam sem nota (882 previstos x 920 ativos).
    cancelamento_contrato = cancelamentos[cancelamentos["contrato_completo"]].groupby("cliente_id")["data_cancelamento"].min()

    # Zabbix: eventid da recuperação é apontado pelo r_eventid do problema.
    zabbix = dados["zabbix"].copy()
    exigir_colunas(zabbix, ARQUIVOS["zabbix"], [
        "eventid", "clock", "value", "severity", "r_eventid",
        "tag_CODIGO_INTEGRACAO_PONTO_ACESSO"
    ])
    mapa_ponto = pontos[["Etiqueta", "cliente_id"]].copy()
    mapa_ponto["etiqueta"] = mapa_ponto["Etiqueta"].astype(str).str.strip()
    etiqueta_para_cliente = dict(zip(mapa_ponto["etiqueta"], mapa_ponto["cliente_id"]))
    zabbix["cliente_id"] = zabbix["tag_CODIGO_INTEGRACAO_PONTO_ACESSO"].astype(str).str.strip().map(etiqueta_para_cliente)
    zabbix["data_evento"] = pd.to_datetime(zabbix["clock"], unit="s", utc=True, errors="coerce")
    zabbix["eventid_num"] = pd.to_numeric(zabbix["eventid"], errors="coerce")
    zabbix["r_eventid_num"] = pd.to_numeric(zabbix["r_eventid"], errors="coerce").fillna(0).astype("int64")
    zabbix["severity_num"] = numero(zabbix["severity"])
    zabbix["value_num"] = numero(zabbix["value"])
    recuperacoes = zabbix[zabbix["value_num"].eq(0)].set_index("eventid_num")["data_evento"]
    problemas = zabbix[zabbix["value_num"].eq(1)].copy()
    problemas["data_recuperacao"] = problemas["r_eventid_num"].map(recuperacoes)

    return {
        "empresas": empresas,
        "pontos": pontos,
        "chamados": chamados,
        "faturamento": faturamento,
        "contas": contas,
        "primeira_solicitacao": primeira_solicitacao,
        "cancelamento_contrato": cancelamento_contrato,
        "pedidos": cancelamentos[["cliente_id", "data_cancelamento", "contrato_completo", "motivo", "sem_sinal"]],
        "vigencia_fim": vigencia_fim,
        "zabbix": zabbix,
        "problemas": problemas,
    }


def criar_snapshot(data_ref, preparados):
    inicio = data_ref - pd.Timedelta(days=DIAS_OBSERVACAO)
    fim_previsao = data_ref + pd.Timedelta(days=HORIZONTE_DIAS)
    empresas = preparados["empresas"]
    pontos = preparados["pontos"]
    chamados = preparados["chamados"]
    faturamento = preparados["faturamento"]
    contas = preparados["contas"]
    cancelamento_contrato = preparados["cancelamento_contrato"]
    pedidos = preparados["pedidos"]
    zabbix = preparados["zabbix"]
    problemas = preparados["problemas"]

    # Empresas existentes na data de referência.
    elegiveis = empresas[empresas["criado_em"].lt(data_ref)].copy()
    if elegiveis.empty:
        return pd.DataFrame()

    # Não gerar amostras depois que o cliente pediu o cancelamento do contrato completo.
    # (Pedidos de pontos específicos NÃO tiram o cliente da base: viram variável, ver abaixo.)
    cancelou_antes = cancelamento_contrato.reindex(elegiveis.index).lt(data_ref)
    elegiveis = elegiveis.loc[~cancelou_antes.fillna(False)].copy()
    if elegiveis.empty:
        return pd.DataFrame()

    ids = elegiveis.index
    base = pd.DataFrame(index=ids)
    base["cliente_id"] = ids
    base["data_referencia"] = data_ref.tz_convert(FUSO_SNAPSHOTS).strftime("%Y-%m-%d")
    base["dias_desde_cadastro"] = ((data_ref - elegiveis["criado_em"]).dt.total_seconds() / 86400).clip(lower=0)

    # Atributos cadastrais relativamente estáveis (sem status atual do contrato).
    colunas_estaticas = {
        "Segmento da Empresa": "segmento_empresa",
        "Área de atuação Empresa": "area_atuacao",
        "Tipo de contrato": "tipo_contrato",
        "SLA Base": "sla_base",
        "Porte": "porte_empresa",
        "Colaboradores": "faixa_colaboradores",
        "UF": "uf",
        "Município": "municipio",
        "Capacidade Máxima de Pontos": "capacidade_maxima_pontos",
    }
    for origem, destino in colunas_estaticas.items():
        base[destino] = elegiveis[origem]

    # Pontos ativos na data, reconstruídos pelo intervalo contratual.
    pts = pontos[
        pontos["cliente_id"].isin(ids)
        & pontos["ponto_inicio"].lt(data_ref)
        & (pontos["ponto_fim"].isna() | pontos["ponto_fim"].gt(data_ref))
        & (pontos["ponto_fim"].isna() | pontos["ponto_fim"].gt(pontos["ponto_inicio"]))
    ]
    adicionar_serie(base, contar_por_cliente(pts, "pontos_ativos"))
    pts_novos = pts[pts["ponto_inicio"].ge(inicio)]
    adicionar_serie(base, contar_por_cliente(pts_novos, "pontos_iniciados_90d"))
    pts_encerrados = pontos[
        pontos["cliente_id"].isin(ids)
        & pontos["ponto_fim"].ge(inicio)
        & pontos["ponto_fim"].lt(data_ref)
    ]
    adicionar_serie(base, contar_por_cliente(pts_encerrados, "pontos_encerrados_90d"))

    # Chamados abertos nos últimos 90 dias.
    ch = chamados[
        chamados["cliente_id"].isin(ids)
        & chamados["abertura"].ge(inicio)
        & chamados["abertura"].lt(data_ref)
    ].copy()
    adicionar_serie(base, contar_por_cliente(ch, "chamados_90d"))
    abertos = ch[ch["fechamento"].isna() | ch["fechamento"].gt(data_ref)]
    adicionar_serie(base, contar_por_cliente(abertos, "chamados_abertos_90d"))
    fora_sla = ch[
        ch["prazo_sla"].lt(data_ref)
        & (ch["fechamento"].isna() | ch["fechamento"].gt(ch["prazo_sla"]))
    ]
    adicionar_serie(base, contar_por_cliente(fora_sla, "chamados_fora_sla_90d"))
    escalados = ch[ch["[Suporte] Escalonamento"].astype(str).str.strip().str.casefold().ne("suporte")]
    adicionar_serie(base, contar_por_cliente(escalados, "chamados_escalados_90d"))
    adicionar_serie(base, contar_por_cliente(ch[ch["repetido"]], "chamados_repetidos_90d"))  # v5
    # v6: tendência, concentração num ponto, visitas de campo e tempo de fechamento (só o que se sabia na data).
    recente = data_ref - pd.Timedelta(days=DIAS_RECENTES)
    adicionar_serie(base, contar_por_cliente(ch[ch["abertura"].ge(recente)], "chamados_30d"))
    adicionar_serie(base, contar_por_cliente(fora_sla[fora_sla["abertura"].ge(recente)], "chamados_fora_sla_30d"))
    if not ch.empty:
        por_ponto = ch.groupby(["cliente_id", "Pontos (ID do ponto)"]).size()
        adicionar_serie(base, por_ponto.groupby(level=0).max().rename("max_chamados_um_ponto_90d"))
    noi = ch[ch["[Suporte] Escalonamento"].astype(str).str.strip().str.upper().eq("NOI")]
    adicionar_serie(base, contar_por_cliente(noi, "chamados_visita_campo_90d"))
    fechados = ch[ch["fechamento"].notna() & ch["fechamento"].lt(data_ref)].copy()
    if not fechados.empty:
        fechados["horas"] = (fechados["fechamento"] - fechados["abertura"]).dt.total_seconds() / 3600
        adicionar_serie(base, fechados.groupby("cliente_id")["horas"].mean().rename("horas_medias_fechamento_90d"))
    if not ch.empty:
        por_problema = ch.groupby(["cliente_id", "[Suporte] - Problema"]).size().unstack(fill_value=0)
        for categoria in por_problema.columns:
            nome = "chamados_problema_" + nome_coluna_seguro(categoria) + "_90d"
            base[nome] = por_problema[categoria]

    # Faturamento pela competência, nunca pela vigência do contrato.
    fat = faturamento[
        faturamento["cliente_id"].isin(ids)
        & faturamento["competencia"].ge(inicio)
        & faturamento["competencia"].lt(data_ref)
    ]
    adicionar_serie(base, contar_por_cliente(fat, "faturas_90d"))
    adicionar_serie(base, somar_por_cliente(fat, "valor", "valor_faturado_90d"))
    adicionar_serie(base, somar_por_cliente(fat, "pontos_faturados", "pontos_faturados_90d"))

    # Contas emitidas até a data de referência. Não usar status_titulo atual.
    ct = contas[
        contas["cliente_id"].isin(ids)
        & contas["emissao"].lt(data_ref)
    ].copy()
    ct_90 = ct[ct["emissao"].ge(inicio)]
    adicionar_serie(base, contar_por_cliente(ct_90, "contas_emitidas_90d"))
    adicionar_serie(base, somar_por_cliente(ct_90, "valor", "valor_contas_emitidas_90d"))

    em_aberto = ct[ct["pagamento"].isna() | ct["pagamento"].ge(data_ref)]
    atrasadas = em_aberto[em_aberto["vencimento"].lt(data_ref)].copy()
    a_vencer = em_aberto[em_aberto["vencimento"].ge(data_ref)]
    adicionar_serie(base, contar_por_cliente(atrasadas, "contas_atrasadas"))
    adicionar_serie(base, somar_por_cliente(atrasadas, "valor", "valor_em_atraso"))
    adicionar_serie(base, contar_por_cliente(a_vencer, "contas_a_vencer"))
    adicionar_serie(base, somar_por_cliente(em_aberto, "valor", "valor_total_em_aberto"))
    # v5: % dos títulos que venceram nos últimos 90 dias e foram pagos com atraso (ou seguem sem pagamento).
    # Só usa o que se sabia na data: pagamento posterior a data_ref conta como "não pago".
    tolerancia = pd.Timedelta(days=TOLERANCIA_ATRASO_DIAS)
    venc_90 = ct[ct["vencimento"].ge(inicio) & ct["vencimento"].lt(data_ref - tolerancia)].copy()
    if not venc_90.empty:
        pago_ate_ref = venc_90["pagamento"].notna() & venc_90["pagamento"].lt(data_ref)
        venc_90["atrasado"] = (pago_ate_ref & venc_90["pagamento"].gt(venc_90["vencimento"] + tolerancia)) | ~pago_ate_ref
        adicionar_serie(base, venc_90.groupby("cliente_id")["atrasado"].mean().rename("pct_titulos_atrasados_90d"))
    for tol_dias in TOLERANCIAS_EXTRAS:  # v6: sensibilidade da tolerância
        tol = pd.Timedelta(days=tol_dias)
        v = ct[ct["vencimento"].ge(inicio) & ct["vencimento"].lt(data_ref - tol)].copy()
        if not v.empty:
            pago = v["pagamento"].notna() & v["pagamento"].lt(data_ref)
            v["atrasado"] = (pago & v["pagamento"].gt(v["vencimento"] + tol)) | ~pago
            adicionar_serie(base, v.groupby("cliente_id")["atrasado"].mean().rename(f"pct_titulos_atrasados_tol{tol_dias}_90d"))
    if not atrasadas.empty:
        atrasadas["dias_atraso"] = (data_ref - atrasadas["vencimento"]).dt.total_seconds() / 86400
        media_atraso = atrasadas.groupby("cliente_id")["dias_atraso"].mean().rename("dias_atraso_medio")
        adicionar_serie(base, media_atraso)
        adicionar_serie(base, atrasadas.groupby("cliente_id")["dias_atraso"].max().rename("max_dias_atraso"))  # v6
    fat_30 = faturamento[faturamento["cliente_id"].isin(ids) & faturamento["competencia"].ge(data_ref - pd.Timedelta(days=DIAS_RECENTES))
                         & faturamento["competencia"].lt(data_ref)]
    adicionar_serie(base, somar_por_cliente(fat_30, "valor", "valor_faturado_30d"))  # v6

    # Zabbix: eventos e problemas iniciados nos 90 dias anteriores.
    ev = zabbix[
        zabbix["cliente_id"].isin(ids)
        & zabbix["data_evento"].ge(inicio)
        & zabbix["data_evento"].lt(data_ref)
    ]
    adicionar_serie(base, contar_por_cliente(ev, "eventos_zabbix_90d"))
    prob_90 = problemas[
        problemas["cliente_id"].isin(ids)
        & problemas["data_evento"].ge(inicio)
        & problemas["data_evento"].lt(data_ref)
    ].copy()
    adicionar_serie(base, contar_por_cliente(prob_90, "problemas_zabbix_90d"))
    prob_res_90 = prob_90[
        prob_90["data_recuperacao"].notna()
        & prob_90["data_recuperacao"].lt(data_ref)
    ]
    adicionar_serie(base, contar_por_cliente(prob_res_90, "problemas_resolvidos_90d"))
    if not prob_90.empty:
        sev = prob_90.groupby("cliente_id")["severity_num"].mean().rename("severidade_media_zabbix_90d")
        adicionar_serie(base, sev)
        alta = prob_90[prob_90["severity_num"].ge(4)]
        adicionar_serie(base, contar_por_cliente(alta, "problemas_severidade_alta_90d"))
        hosts = prob_90.groupby("cliente_id")["host"].nunique().rename("hosts_afetados_90d")
        adicionar_serie(base, hosts)
        resolvidos_com_tempo = prob_res_90.copy()
        resolvidos_com_tempo["tempo_resolucao_horas"] = (
            resolvidos_com_tempo["data_recuperacao"] - resolvidos_com_tempo["data_evento"]
        ).dt.total_seconds() / 3600
        tempos = resolvidos_com_tempo[resolvidos_com_tempo["tempo_resolucao_horas"].ge(0)]
        if not tempos.empty:
            adicionar_serie(base, tempos.groupby("cliente_id")["tempo_resolucao_horas"].mean().rename("tempo_medio_resolucao_horas_90d"))

    # Problemas ainda ativos no instante do snapshot, inclusive iniciados antes dos 90 dias.
    prob_ativos = problemas[
        problemas["cliente_id"].isin(ids)
        & problemas["data_evento"].lt(data_ref)
        & (problemas["data_recuperacao"].isna() | problemas["data_recuperacao"].ge(data_ref))
    ]
    adicionar_serie(base, contar_por_cliente(prob_ativos, "problemas_nao_resolvidos"))

    # v6: tendência, concentração num ponto e tempo de indisponibilidade (recuperação após data_ref = ainda aberta).
    if not prob_90.empty:
        recente = data_ref - pd.Timedelta(days=DIAS_RECENTES)
        adicionar_serie(base, contar_por_cliente(prob_90[prob_90["data_evento"].ge(recente)], "problemas_zabbix_30d"))
        por_ponto = prob_90.groupby(["cliente_id", "tag_CODIGO_INTEGRACAO_PONTO_ACESSO"]).size()
        adicionar_serie(base, por_ponto.groupby(level=0).max().rename("max_problemas_um_ponto_90d"))
        fim = prob_90["data_recuperacao"].where(prob_90["data_recuperacao"].lt(data_ref), data_ref)
        prob_90["horas"] = (fim - prob_90["data_evento"]).dt.total_seconds() / 3600
        indisp = prob_90[prob_90["name"].astype(str).str.contains("ndisponib")]
        adicionar_serie(base, indisp.groupby("cliente_id")["horas"].sum().rename("horas_indisponivel_90d"))
        adicionar_serie(base, contar_por_cliente(prob_90[prob_90["horas"].gt(1)], "problemas_longos_90d"))

    # v5: contrato e histórico de pedidos (só o passado).
    vig = preparados["vigencia_fim"].reindex(ids)
    base["dias_ate_fim_vigencia"] = (vig - data_ref).dt.total_seconds() / 86400  # negativo = vigência já venceu
    anteriores = pedidos[pedidos["cliente_id"].isin(ids) & pedidos["data_cancelamento"].lt(data_ref)]
    adicionar_serie(base, contar_por_cliente(anteriores, "pedidos_parciais_anteriores"))
    if not anteriores.empty:  # v6
        ultimo = anteriores.groupby("cliente_id")["data_cancelamento"].max()
        base["dias_desde_ultimo_pedido"] = ((data_ref - ultimo).dt.total_seconds() / 86400).reindex(ids)

    # Rótulos v5: pedido de cancelamento (contrato ou pontos, em qualquer etapa) nos 90 dias seguintes.
    #   cancelou_90d_qualquer_motivo: qualquer pedido, inclusive "Encerramento da unidade" (usado só na avaliação)
    #   cancelou_90d: ALVO DO TREINO. Ignora pedidos cujo motivo não deixa sinal nos dados.
    #   O treino descarta as linhas com pedido só por esses motivos (nem positivo, nem negativo).
    futuros = pedidos[pedidos["cliente_id"].isin(ids)
                      & pedidos["data_cancelamento"].ge(data_ref) & pedidos["data_cancelamento"].lt(fim_previsao)]
    base["cancelou_90d_qualquer_motivo"] = base["cliente_id"].isin(futuros["cliente_id"]).astype("int8")
    base["cancelou_90d"] = base["cliente_id"].isin(futuros.loc[~futuros["sem_sinal"], "cliente_id"]).astype("int8")
    primeiro = futuros.sort_values("data_cancelamento").drop_duplicates("cliente_id").set_index("cliente_id")
    base["motivo_pedido_futuro"] = primeiro["motivo"].reindex(ids)  # só para análise; nunca entra no modelo
    base["fim_janela_previsao"] = fim_previsao.tz_convert(FUSO_SNAPSHOTS).strftime("%Y-%m-%d")

    # Colunas de contagem/valor sem ocorrência recebem zero.
    # v6: "dias desde o último pedido" vazio = nunca pediu. Zero significaria "pediu hoje", então usamos 999.
    if "dias_desde_ultimo_pedido" not in base:
        base["dias_desde_ultimo_pedido"] = float("nan")
    base["dias_desde_ultimo_pedido"] = base["dias_desde_ultimo_pedido"].fillna(999.0)
    colunas_numericas = base.select_dtypes(include="number").columns
    base[colunas_numericas] = base[colunas_numericas].fillna(0)
    base = base.reset_index(drop=True)
    return base


def gerar_snapshots():
    dados = ler_planilhas()
    verificacoes = validar_relacionamentos(dados)
    preparados = preparar_dados(dados)

    # Cadência de 30 dias: evita lacunas de um dia que ocorreriam em meses de 31 dias.
    datas = pd.date_range(DATA_INICIAL, DATA_FINAL, freq=f"{CADENCIA_DIAS}D")
    partes = []
    for data in datas:
        # Data de referência à meia-noite local, convertida para UTC.
        referencia = pd.Timestamp(data).tz_localize(FUSO_SNAPSHOTS).tz_convert("UTC")
        amostra = criar_snapshot(referencia, preparados)
        if not amostra.empty:
            partes.append(amostra)

    if not partes:
        raise RuntimeError("Nenhum snapshot foi gerado. Verifique as datas e os dados de entrada.")

    resultado = pd.concat(partes, ignore_index=True)
    resultado = resultado.sort_values(["data_referencia", "cliente_id"]).reset_index(drop=True)
    caminho = SAIDA / ARQUIVO_SAIDA
    resultado.to_csv(caminho, index=False, encoding="utf-8-sig")

    print("\n========== GERAÇÃO CONCLUÍDA ==========")
    print(f"Snapshots a cada {CADENCIA_DIAS} dias: {len(datas)} | horizonte do rótulo: {HORIZONTE_DIAS} dias")
    print(f"Amostras geradas: {len(resultado):,}".replace(",", "."))
    print(f"Clientes distintos: {resultado['cliente_id'].nunique():,}".replace(",", "."))
    print(f"Positivos do alvo (cancelou_90d): {int(resultado['cancelou_90d'].sum()):,}".replace(",", "."))
    print(f"Positivos com qualquer motivo: {int(resultado['cancelou_90d_qualquer_motivo'].sum()):,}".replace(",", "."))
    print("\nDistribuição por snapshot:")
    print(resultado.groupby("data_referencia")[["cancelou_90d", "cancelou_90d_qualquer_motivo"]].agg(["count", "sum"]).to_string())
    print("\nValidação dos relacionamentos:")
    for nome, quantidade in verificacoes.items():
        print(f"- {nome}: {quantidade}")

    # Diagnóstico temporal e do vínculo problema/recuperação do Zabbix.
    ch = preparados["chamados"]
    fat = preparados["faturamento"]
    ct = preparados["contas"]
    pts = preparados["pontos"]
    prob = preparados["problemas"]
    zabbix = preparados["zabbix"]
    print("\nValidação das datas reconstruídas:")
    print(f"- Chamados sem data de abertura válida: {ch['abertura'].isna().sum()}")
    print(f"- Chamados sem prazo SLA válido: {ch['prazo_sla'].isna().sum()}")
    print(f"- Chamados sem data de fechamento: {ch['fechamento'].isna().sum()} (podem estar abertos)")
    print(f"- Faturamentos sem competência válida: {fat['competencia'].isna().sum()}")
    print(f"- Contas sem emissão/vencimento válido: {(ct['emissao'].isna() | ct['vencimento'].isna()).sum()}")
    print(f"- Contas sem data de pagamento: {ct['pagamento'].isna().sum()} (podem estar em aberto)")
    print(f"- Pontos sem início contratual válido: {pts['ponto_inicio'].isna().sum()}")
    print(f"- Problemas Zabbix sem evento de recuperação associado: {prob['data_recuperacao'].isna().sum()}")
    print(f"- Problemas Zabbix com r_eventid = 0: {prob['r_eventid_num'].eq(0).sum()}")
    print("\nObservação: Status do Contrato, Ponto Ativo e status_titulo atuais não entram nas features históricas.")
    print(f"\nArquivo salvo em: {caminho}")
    return resultado


if __name__ == "__main__":
    gerar_snapshots()
