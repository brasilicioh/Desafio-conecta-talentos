# ARQUIVO v4 (cópia congelada para comparação). Só os caminhos foram ajustados para rodar a partir de ia/_arquivo_v4/.
from pathlib import Path
import re
import unicodedata
import pandas as pd

# -----------------------------------------------------------------------------
# CONFIGURAÇÃO
# Coloque este arquivo na mesma pasta das oito planilhas Excel.
# -----------------------------------------------------------------------------
RAIZ = Path(__file__).resolve().parents[1]  # ia/
PASTA = RAIZ / "dados" / "brutos" / "datasets_pacote_alunos_v1" / "dados"
SAIDA = Path(__file__).resolve().parent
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
DATA_FINAL = "2026-04-25"  # último snapshot da cadência de 30 dias com cobertura Omie
DIAS_OBSERVACAO = 90
DIAS_PREVISAO = 30
FUSO_SNAPSHOTS = "America/Sao_Paulo"
ARQUIVO_SAIDA = "snapshots_clientes_v4.csv"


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

    # Cancelamentos: somente etapa Finalizado é considerada evento-alvo.
    cancelamentos = dados["cancelamentos"].copy()
    exigir_colunas(cancelamentos, ARQUIVOS["cancelamentos"], [
        "Cliente (ID da empresa)", "Etapa", "Criado em"
    ])
    cancelamentos["cliente_id"] = id_texto(cancelamentos["Cliente (ID da empresa)"])
    cancelamentos["data_cancelamento"] = data_iso(cancelamentos["Criado em"])
    cancelamentos = cancelamentos[
        cancelamentos["Etapa"].astype(str).str.strip().str.casefold().eq("finalizado")
    ].copy()
    primeira_solicitacao = cancelamentos.groupby("cliente_id")["data_cancelamento"].min()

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
        "zabbix": zabbix,
        "problemas": problemas,
    }


def criar_snapshot(data_ref, preparados):
    inicio = data_ref - pd.Timedelta(days=DIAS_OBSERVACAO)
    fim_previsao = data_ref + pd.Timedelta(days=DIAS_PREVISAO)
    empresas = preparados["empresas"]
    pontos = preparados["pontos"]
    chamados = preparados["chamados"]
    faturamento = preparados["faturamento"]
    contas = preparados["contas"]
    primeira_solicitacao = preparados["primeira_solicitacao"]
    zabbix = preparados["zabbix"]
    problemas = preparados["problemas"]

    # Empresas existentes na data de referência.
    elegiveis = empresas[empresas["criado_em"].lt(data_ref)].copy()
    if elegiveis.empty:
        return pd.DataFrame()

    # Não gerar amostras posteriores à primeira solicitação finalizada.
    cancelou_antes = primeira_solicitacao.reindex(elegiveis.index).lt(data_ref)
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
    if not atrasadas.empty:
        atrasadas["dias_atraso"] = (data_ref - atrasadas["vencimento"]).dt.total_seconds() / 86400
        media_atraso = atrasadas.groupby("cliente_id")["dias_atraso"].mean().rename("dias_atraso_medio")
        adicionar_serie(base, media_atraso)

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

    # Rótulo: primeira solicitação FINALIZADA nos 30 dias seguintes.
    datas = primeira_solicitacao.reindex(ids)
    positivo = datas.ge(data_ref) & datas.lt(fim_previsao)
    base["cancelou_30d"] = positivo.fillna(False).astype("int8")
    base["fim_janela_previsao"] = fim_previsao.tz_convert(FUSO_SNAPSHOTS).strftime("%Y-%m-%d")

    # Colunas de contagem/valor sem ocorrência recebem zero.
    colunas_numericas = base.select_dtypes(include="number").columns
    base[colunas_numericas] = base[colunas_numericas].fillna(0)
    base = base.reset_index(drop=True)
    return base


def gerar_snapshots():
    dados = ler_planilhas()
    verificacoes = validar_relacionamentos(dados)
    preparados = preparar_dados(dados)

    # Cadência de 30 dias: evita lacunas de um dia que ocorreriam em meses de 31 dias.
    datas = pd.date_range(DATA_INICIAL, DATA_FINAL, freq=f"{DIAS_PREVISAO}D")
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
    print(f"Snapshots a cada {DIAS_PREVISAO} dias: {len(datas)}")
    print(f"Amostras geradas: {len(resultado):,}".replace(",", "."))
    print(f"Clientes distintos: {resultado['cliente_id'].nunique():,}".replace(",", "."))
    print(f"Features: {len(resultado.columns) - 4}")
    print(f"Positivos (cancelamento em 30 dias): {int(resultado['cancelou_30d'].sum()):,}".replace(",", "."))
    print(f"Negativos: {int((resultado['cancelou_30d'] == 0).sum()):,}".replace(",", "."))
    print("\nDistribuição por snapshot:")
    print(resultado.groupby("data_referencia")["cancelou_30d"].agg(["count", "sum"]).to_string())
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
