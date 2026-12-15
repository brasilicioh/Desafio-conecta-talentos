from pathlib import Path
import re
import unicodedata

import pandas as pd

# ============================================================
# 1. CONFIGURAÇÕES
# ============================================================

RAIZ = Path(__file__).resolve().parents[2]
PASTA = RAIZ / "dados" / "brutos" / "datasets_pacote_alunos_v1" / "dados"

ARQUIVOS = {
    "empresas": "bitrix_empresas.xlsx",
    "pontos": "bitrix_pontos.xlsx",
    "chamados": "bitrix_chamados_suporte.xlsx",
    "cancelamentos": "bitrix_cancelamentos.xlsx",
    "faturamento": "bitrix_faturamento.xlsx",
    "omie_clientes": "omie_clientes.xlsx",
    "omie_contas": "omie_contas_receber.xlsx",
    "zabbix": "zabbix_eventos.xlsx",
}

SAIDA = RAIZ / "dados" / "processados" / "base_clientes.csv"


# ============================================================
# 2. FUNÇÕES AUXILIARES
# ============================================================

def normalizar_nome(nome):
    """Padroniza nomes de colunas para facilitar sua identificação."""
    nome = str(nome).strip().lower()

    nome = unicodedata.normalize("NFKD", nome)
    nome = "".join(
        c for c in nome
        if not unicodedata.combining(c)
    )

    nome = re.sub(r"[^a-z0-9]", "", nome)

    return nome


def encontrar_coluna(df, alternativas):
    """Encontra uma coluna usando uma lista de nomes possíveis."""
    colunas = {
        normalizar_nome(coluna): coluna
        for coluna in df.columns
    }

    for nome in alternativas:
        chave = normalizar_nome(nome)

        if chave in colunas:
            return colunas[chave]

    return None


def obter_coluna(df, alternativas, padrao=None):
    """Retorna uma coluna ou uma série com valor padrão."""
    coluna = encontrar_coluna(df, alternativas)

    if coluna is None:
        return pd.Series(padrao, index=df.index)

    return df[coluna]


def numero(serie):
    return pd.to_numeric(serie, errors="coerce")


def texto(serie):
    return serie.fillna("").astype(str).str.strip()


def limpar_cnpj(serie):
    return (
        texto(serie)
        .str.replace(r"\D", "", regex=True)
    )


def converter_data(serie):
    return pd.to_datetime(serie, errors="coerce", dayfirst=True)


def agrupar_soma(df, chave, coluna, nome):
    if df.empty or chave not in df or coluna not in df:
        return pd.DataFrame(columns=[chave, nome])

    return (
        df.groupby(chave)[coluna]
        .sum()
        .reset_index(name=nome)
    )


def agrupar_contagem(df, chave, nome):
    if df.empty or chave not in df:
        return pd.DataFrame(columns=[chave, nome])

    return (
        df.groupby(chave)
        .size()
        .reset_index(name=nome)
    )


def juntar(base, tabela, chave):
    if tabela.empty or chave not in tabela:
        return base

    return base.merge(tabela, on=chave, how="left")


# ============================================================
# 3. LEITURA DAS PLANILHAS
# ============================================================

dados = {}

for nome, arquivo in ARQUIVOS.items():
    caminho = Path(PASTA) / arquivo

    if not caminho.exists():
        raise FileNotFoundError(
            f"Arquivo não encontrado: {arquivo}"
        )

    dados[nome] = pd.read_excel(caminho)

    print(
        f"{arquivo}: "
        f"{len(dados[nome])} registros carregados."
    )


empresas = dados["empresas"].copy()
pontos = dados["pontos"].copy()
chamados = dados["chamados"].copy()
cancelamentos = dados["cancelamentos"].copy()
faturamento = dados["faturamento"].copy()
omie_clientes = dados["omie_clientes"].copy()
omie_contas = dados["omie_contas"].copy()
zabbix = dados["zabbix"].copy()


# ============================================================
# 4. PREPARAÇÃO DAS EMPRESAS
# ============================================================

ID_EMPRESA = ["ID"]
CNPJ_EMPRESA = ["CNPJ"]

empresas["cliente_id"] = obter_coluna(
    empresas, ID_EMPRESA
)

empresas["cnpj_limpo"] = limpar_cnpj(
    obter_coluna(empresas, CNPJ_EMPRESA)
)

base = empresas[[
    "cliente_id",
    "cnpj_limpo"
]].copy()

base["cliente_id"] = texto(base["cliente_id"])

base = base.drop_duplicates("cliente_id")


# ============================================================
# 5. INDICADORES DOS PONTOS
# ============================================================

pontos["cliente_id"] = texto(
    obter_coluna(
        pontos,
        ["Cliente (ID da empresa)"]
    )
)

pontos["etiqueta"] = texto(
    obter_coluna(pontos, ["Etiqueta"])
)

pontos["ponto_ativo"] = (
    texto(obter_coluna(pontos, ["Ponto Ativo"]))
    .str.lower()
    .isin(["sim", "s", "1", "true"])
)

pontos_por_cliente = pontos.groupby("cliente_id").agg(
    quantidade_pontos=("etiqueta", "size"),
    pontos_ativos=("ponto_ativo", "sum")
).reset_index()

base = juntar(
    base,
    pontos_por_cliente,
    "cliente_id"
)


# ============================================================
# 6. INDICADORES DOS CHAMADOS
# ============================================================

chamados["cliente_id"] = texto(
    obter_coluna(
        chamados,
        ["Cliente (ID da empresa)"]
    )
)

chamados["data_abertura"] = converter_data(
    obter_coluna(
        chamados,
        ["Data Criação do Ticket"]
    )
)

chamados["data_fechamento"] = converter_data(
    obter_coluna(
        chamados,
        ["Data de fechamento"]
    )
)

chamados["prazo_sla"] = converter_data(
    obter_coluna(
        chamados,
        ["[Suporte] - Prazo (SLA)"]
    )
)

chamados["aberto"] = chamados["data_fechamento"].isna()

chamados["sla_descumprido"] = (
    chamados["prazo_sla"].notna()
    & (
        (
            chamados["data_fechamento"].notna()
            & (
                chamados["data_fechamento"]
                > chamados["prazo_sla"]
            )
        )
        | (
            chamados["data_fechamento"].isna()
            & (
                chamados["prazo_sla"]
                < pd.Timestamp.now(tz="America/Sao_Paulo")
            )
        )
    )
)

chamados_por_cliente = chamados.groupby("cliente_id").agg(
    quantidade_chamados=("cliente_id", "size"),
    chamados_abertos=("aberto", "sum"),
    chamados_fora_sla=("sla_descumprido", "sum")
).reset_index()

base = juntar(
    base,
    chamados_por_cliente,
    "cliente_id"
)


# ============================================================
# 7. INDICADORES DO FATURAMENTO
# ============================================================

faturamento["cliente_id"] = texto(
    obter_coluna(
        faturamento,
        ["Cliente (ID da empresa)"]
    )
)

faturamento["valor"] = numero(
    obter_coluna(
        faturamento,
        ["Valor Bruto da Nota"]
    )
)

faturamento_por_cliente = faturamento.groupby(
    "cliente_id"
).agg(
    quantidade_faturas=("valor", "count"),
    valor_total_faturado=("valor", "sum"),
    valor_medio_fatura=("valor", "mean")
).reset_index()

base = juntar(
    base,
    faturamento_por_cliente,
    "cliente_id"
)


# ============================================================
# 8. RELACIONAMENTO COM O OMIE
# ============================================================

omie_clientes["cnpj_limpo"] = limpar_cnpj(
    obter_coluna(
        omie_clientes,
        ["cnpj_cpf"]
    )
)

omie_clientes["codigo_omie"] = texto(
    obter_coluna(
        omie_clientes,
        ["codigo_cliente_omie"]
    )
)

# Relaciona os clientes do Omie com o Bitrix pelo CNPJ.
omie_relacionado = omie_clientes[
    ["cnpj_limpo", "codigo_omie"]
].drop_duplicates("codigo_omie")

omie_relacionado = omie_relacionado.merge(
    base[["cliente_id", "cnpj_limpo"]],
    on="cnpj_limpo",
    how="inner"
)

omie_contas["codigo_omie"] = texto(
    obter_coluna(
        omie_contas,
        ["codigo_cliente_fornecedor"]
    )
)

omie_contas["valor"] = numero(
    obter_coluna(
        omie_contas,
        ["valor_documento"]
    )
)

omie_contas["status"] = (
    texto(obter_coluna(omie_contas, ["status_titulo"]))
    .str.upper()
)

omie_contas["data_vencimento"] = converter_data(
    obter_coluna(
        omie_contas,
        ["data_vencimento"]
    )
)

omie_contas["data_pagamento"] = converter_data(
    obter_coluna(
        omie_contas,
        ["data_pagamento"]
    )
)

# Adiciona o cliente do Bitrix a cada conta do Omie.
contas_relacionadas = omie_contas.merge(
    omie_relacionado[
        ["codigo_omie", "cliente_id"]
    ],
    on="codigo_omie",
    how="inner"
)

contas_relacionadas["atrasada"] = (
    contas_relacionadas["status"] == "ATRASADO"
)

contas_relacionadas["valor_atrasado"] = (
    contas_relacionadas["valor"].where(
        contas_relacionadas["atrasada"],
        0
    )
)

contas_por_cliente = contas_relacionadas.groupby(
    "cliente_id"
).agg(
    quantidade_contas=("codigo_omie", "size"),
    contas_atrasadas=("atrasada", "sum"),
    valor_em_atraso=("valor_atrasado", "sum")
).reset_index()

base = juntar(
    base,
    contas_por_cliente,
    "cliente_id"
)


# ============================================================
# 9. INDICADORES DO ZABBIX
# ============================================================

zabbix["etiqueta"] = texto(
    obter_coluna(
        zabbix,
        ["tag_CODIGO_INTEGRACAO_PONTO_ACESSO"]
    )
)

zabbix["valor_evento"] = numero(
    obter_coluna(zabbix, ["value"])
)

zabbix["severidade"] = numero(
    obter_coluna(zabbix, ["severity"])
)

zabbix["reconhecido"] = numero(
    obter_coluna(zabbix, ["acknowledged"])
)

zabbix["evento_id"] = texto(
    obter_coluna(zabbix, ["eventid"])
)

zabbix["resolucao_id"] = texto(
    obter_coluna(zabbix, ["r_eventid"])
)

# Converte o timestamp Unix para data.
zabbix["data_evento"] = pd.to_datetime(
    numero(obter_coluna(zabbix, ["clock"])),
    unit="s",
    utc=True,
    errors="coerce"
)

# Relaciona cada evento ao ponto correspondente.
zabbix = zabbix.merge(
    pontos[["etiqueta", "cliente_id"]],
    on="etiqueta",
    how="inner"
)

zabbix["problema"] = (
    zabbix["valor_evento"] == 1
)

zabbix["problema_nao_resolvido"] = (
    zabbix["problema"]
    & (
        zabbix["resolucao_id"].isin(["", "0", "nan"])
    )
)

zabbix_por_cliente = zabbix.groupby(
    "cliente_id"
).agg(
    quantidade_eventos=("evento_id", "count"),
    quantidade_problemas=("problema", "sum"),
    problemas_nao_resolvidos=(
        "problema_nao_resolvido",
        "sum"
    ),
    severidade_media=("severidade", "mean"),
    severidade_maxima=("severidade", "max")
).reset_index()

base = juntar(
    base,
    zabbix_por_cliente,
    "cliente_id"
)


# ============================================================
# 10. HISTÓRICO DE CANCELAMENTOS
# ============================================================

cancelamentos["cliente_id"] = texto(
    obter_coluna(
        cancelamentos,
        ["Cliente (ID da empresa)"]
    )
)

cancelamentos["etapa"] = (
    texto(obter_coluna(cancelamentos, ["Etapa"]))
    .str.lower()
)

# Considera apenas solicitações efetivamente finalizadas.
cancelamentos_finalizados = cancelamentos[
    cancelamentos["etapa"].str.contains(
        "finalizado",
        na=False
    )
].copy()

cancelamentos_por_cliente = (
    cancelamentos_finalizados.groupby("cliente_id")
    .size()
    .reset_index(name="quantidade_cancelamentos")
)

base = juntar(
    base,
    cancelamentos_por_cliente,
    "cliente_id"
)

base["quantidade_cancelamentos"] = (
    base["quantidade_cancelamentos"].fillna(0)
)

base["cancelou"] = (
    base["quantidade_cancelamentos"] > 0
).astype(int)


# ============================================================
# 11. TRATAMENTO FINAL
# ============================================================

# Preenche indicadores sem registros com zero.
colunas_numericas = [
    "quantidade_pontos",
    "pontos_ativos",
    "quantidade_chamados",
    "chamados_abertos",
    "chamados_fora_sla",
    "quantidade_faturas",
    "valor_total_faturado",
    "valor_medio_fatura",
    "quantidade_contas",
    "contas_atrasadas",
    "valor_em_atraso",
    "quantidade_eventos",
    "quantidade_problemas",
    "problemas_nao_resolvidos",
    "severidade_media",
    "severidade_maxima",
    "quantidade_cancelamentos"
]

for coluna in colunas_numericas:
    if coluna in base:
        base[coluna] = base[coluna].fillna(0)

# Remove clientes sem identificador.
base = base[
    base["cliente_id"].notna()
    & (base["cliente_id"] != "")
]

base = base.drop_duplicates("cliente_id")

base.to_csv(
    SAIDA,
    index=False,
    encoding="utf-8-sig"
)


# ============================================================
# 12. DIAGNÓSTICO
# ============================================================

print("\n========== RESULTADO ==========")

print(f"Clientes na base: {len(base)}")

print(
    "Clientes com cancelamento:",
    int(base["cancelou"].sum())
)

print(
    "Clientes sem cancelamento:",
    int((base["cancelou"] == 0).sum())
)

print(
    "Clientes relacionados ao Omie:",
    len(contas_relacionadas["cliente_id"].unique())
)

print(
    "Eventos do Zabbix relacionados:",
    len(zabbix)
)

print("\nArquivo gerado:")
print(SAIDA)

print("\nPrimeiras linhas:")
print(base.head())

def validacao():
    print("\n========== VALIDAÇÃO ==========")

    print("Total de clientes:", len(base))

    print("\nValores ausentes:")
    print(base.isna().sum())

    print("\nDistribuição de cancelamentos:")
    print(base["cancelou"].value_counts())

    print("\nEstatísticas dos indicadores:")
    print(base.describe().round(2).to_string())

    print("\nClientes sem dados do Omie:")
    print((base["quantidade_contas"] == 0).sum())

    print("\nClientes sem eventos do Zabbix:")
    print((base["quantidade_eventos"] == 0).sum())
    
def diagnostico_zabbix():
    print("\n========== DIAGNÓSTICO ZABBIX ==========")

    print("\nDistribuição dos valores dos eventos:")
    print(zabbix["value"].value_counts(dropna=False))

    print("\nEventos com identificador de recuperação:")
    print(zabbix["r_eventid"].notna().value_counts())

    print("\nEventos sem etiqueta:")
    print(
        zabbix["tag_CODIGO_INTEGRACAO_PONTO_ACESSO"]
        .isna().sum()
    )

    print("\nEtiquetas duplicadas nos pontos:")
    print(pontos["Etiqueta"].duplicated().sum())

    print("\nEtiquetas vazias nos pontos:")
    print(pontos["Etiqueta"].isna().sum())


    print("\n========== DIAGNÓSTICO CANCELAMENTOS ==========")

    print("Registros de cancelamento:", len(cancelamentos))
    print("Clientes distintos:")
    print(cancelamentos["Cliente (ID da empresa)"].nunique())


    print("\n========== DIAGNÓSTICO EMPRESAS ==========")

    print("Empresas originais:", len(empresas))
    print("IDs distintos:")
    print(empresas["cliente_id"].nunique())
    
def comparar_por_cancelamento(base):
    print("\n========== COMPARAÇÃO POR CANCELAMENTO ==========")

    indicadores = [
        "quantidade_pontos",
        "pontos_ativos",
        "quantidade_chamados",
        "chamados_abertos",
        "chamados_fora_sla",
        "valor_total_faturado",
        "contas_atrasadas",
        "valor_em_atraso",
        "quantidade_eventos",
        "quantidade_problemas",
        "problemas_nao_resolvidos",
        "severidade_media",
        "severidade_maxima"
    ]

    resultado = (
        base.groupby("cancelou")[indicadores]
        .mean()
        .round(2)
        .T
    )

    print(resultado.to_string())

    return resultado

def analisar_correlacoes(base):
    print("\n========== CORRELAÇÃO COM CANCELAMENTO ==========")

    correlacoes = (
        base.corr(numeric_only=True)["cancelou"]
        .drop("cancelou")
        .sort_values(key=abs, ascending=False)
    )

    print(correlacoes.round(3).to_string())

    return correlacoes

def executar_analises(base):
    import pandas as pd
    import numpy as np

    print("\n" + "=" * 65)
    print("ANÁLISE COMPLETA DA BASE DE CLIENTES")
    print("=" * 65)

    # Indicadores que não devem ser usados como preditores
    # quantidade_cancelamentos revela diretamente o resultado.
    indicadores_vazamento = [
        "quantidade_cancelamentos"
    ]

    indicadores = [
        coluna for coluna in base.select_dtypes(include="number").columns
        if coluna not in ["cancelou"] + indicadores_vazamento
    ]

    # ---------------------------------------------------------
    # 1. ESTRUTURA E QUALIDADE
    # ---------------------------------------------------------

    print("\n[1] ESTRUTURA E QUALIDADE")

    print("Total de registros:", len(base))
    print("Clientes duplicados:", base["cliente_id"].duplicated().sum())
    print("Valores ausentes:", base.isna().sum().sum())

    print("\nColunas constantes:")
    constantes = [
        coluna for coluna in base.columns
        if base[coluna].nunique(dropna=False) <= 1
    ]
    print(constantes if constantes else "Nenhuma")

    print("\nDistribuição do alvo:")
    print(base["cancelou"].value_counts().sort_index())

    print("\nProporção de cancelamentos:")
    print(
        (base["cancelou"].value_counts(normalize=True) * 100)
        .round(2).to_string()
    )

    # ---------------------------------------------------------
    # 2. COMPARAÇÃO ENTRE CLIENTES
    # ---------------------------------------------------------

    print("\n[2] COMPARAÇÃO ENTRE CLIENTES")

    comparacao = base.groupby("cancelou")[indicadores].agg(
        ["mean", "median", "std"]
    ).round(2)

    print(comparacao.to_string())

    # ---------------------------------------------------------
    # 3. DIFERENÇA PERCENTUAL ENTRE OS GRUPOS
    # ---------------------------------------------------------

    print("\n[3] DIFERENÇAS PERCENTUAIS")

    medias = base.groupby("cancelou")[indicadores].mean()

    diferencas = pd.DataFrame(index=indicadores)

    diferencas["media_sem_cancelamento"] = medias.loc[0]
    diferencas["media_com_cancelamento"] = medias.loc[1]

    diferencas["diferenca_percentual"] = (
        (medias.loc[1] - medias.loc[0])
        / medias.loc[0].replace(0, np.nan)
        * 100
    )

    diferencas = diferencas.sort_values(
        "diferenca_percentual",
        key=lambda coluna: coluna.abs(),
        ascending=False
    ).round(2)

    print(diferencas.to_string())

    # ---------------------------------------------------------
    # 4. CORRELAÇÃO COM CANCELAMENTO
    # ---------------------------------------------------------

    print("\n[4] CORRELAÇÃO COM CANCELAMENTO")

    correlacoes = (
        base[indicadores + ["cancelou"]]
        .corr(numeric_only=True)["cancelou"]
        .drop("cancelou")
        .sort_values(key=abs, ascending=False)
    )

    print(correlacoes.round(3).to_string())

    # ---------------------------------------------------------
    # 5. CORRELAÇÃO ENTRE OS INDICADORES
    # ---------------------------------------------------------

    print("\n[5] INDICADORES MUITO CORRELACIONADOS")

    matriz = base[indicadores].corr().abs()

    pares = []

    for i in range(len(indicadores)):
        for j in range(i + 1, len(indicadores)):
            valor = matriz.iloc[i, j]

            if pd.notna(valor) and valor >= 0.90:
                pares.append({
                    "indicador_1": indicadores[i],
                    "indicador_2": indicadores[j],
                    "correlacao": round(valor, 3)
                })

    if pares:
        print(pd.DataFrame(pares).to_string(index=False))
    else:
        print("Nenhum par acima de 0.90.")

    # ---------------------------------------------------------
    # 6. INDICADORES COM VALORES ZERADOS
    # ---------------------------------------------------------

    print("\n[6] PROPORÇÃO DE VALORES ZERADOS")

    zeros = (
        (base[indicadores] == 0)
        .mean()
        .mul(100)
        .sort_values(ascending=False)
        .round(2)
    )

    print(zeros.to_string())

    # ---------------------------------------------------------
    # 7. VALORES EXTREMOS
    # ---------------------------------------------------------

    print("\n[7] VALORES EXTREMOS (MÉTODO IQR)")

    extremos = []

    for coluna in indicadores:
        q1 = base[coluna].quantile(0.25)
        q3 = base[coluna].quantile(0.75)
        iqr = q3 - q1

        if iqr == 0:
            quantidade = 0
        else:
            inferior = q1 - 1.5 * iqr
            superior = q3 + 1.5 * iqr

            quantidade = (
                (base[coluna] < inferior)
                | (base[coluna] > superior)
            ).sum()

        extremos.append({
            "indicador": coluna,
            "valores_extremos": quantidade
        })

    print(
        pd.DataFrame(extremos)
        .sort_values("valores_extremos", ascending=False)
        .to_string(index=False)
    )

    # ---------------------------------------------------------
    # 8. INDICADORES COM MAIOR DIFERENÇA ENTRE OS GRUPOS
    # ---------------------------------------------------------

    print("\n[8] RESUMO DOS INDICADORES MAIS DIFERENTES")

    resumo = diferencas.dropna(
        subset=["diferenca_percentual"]
    ).head(10)

    print(resumo.to_string())

    # ---------------------------------------------------------
    # 9. POSSÍVEIS VAZAMENTOS DE INFORMAÇÃO
    # ---------------------------------------------------------

    print("\n[9] POSSÍVEIS VAZAMENTOS DE INFORMAÇÃO")

    print("Indicadores excluídos da análise preditiva:")
    print(indicadores_vazamento)

    print(
        "\nATENÇÃO: os indicadores atuais ainda podem conter "
        "informações posteriores ao cancelamento."
    )

    return {
        "comparacao": comparacao,
        "diferencas": diferencas,
        "correlacoes": correlacoes,
        "matriz_correlacao": matriz,
        "valores_zerados": zeros,
        "valores_extremos": pd.DataFrame(extremos),
        "pares_correlacionados": pd.DataFrame(pares)
    }

def analisar_periodos(empresas, pontos, chamados, faturamento, cancelamentos, contas, zabbix):

    import pandas as pd

    print("\n========== PERÍODOS DOS DADOS ==========")

    tabelas = {
        "Pontos": (pontos, ["Data de criação"]),
        "Chamados": (chamados, ["Data de criação", "Data de fechamento"]),
        "Faturamento": (faturamento, ["Competência", "Vencimento"]),
        "Cancelamentos": (
            cancelamentos,
            ["Criado em", "Data efetiva da desativação"]
        ),
        "Contas a receber": (
            contas,
            ["Data de emissão", "Data de vencimento", "Data de pagamento"]
        )
    }

    for nome, (df, colunas) in tabelas.items():
        print(f"\n--- {nome} ---")

        for coluna in colunas:
            if coluna not in df.columns:
                print(f"{coluna}: coluna não encontrada")
                continue

            datas = pd.to_datetime(
                df[coluna],
                errors="coerce",
                dayfirst=True
            ).dropna()

            if len(datas) == 0:
                print(f"{coluna}: sem datas válidas")
                continue

            print(
                f"{coluna}: "
                f"{datas.min()} até {datas.max()}"
            )

    print("\n--- Zabbix ---")

    timestamps = pd.to_numeric(
        zabbix["clock"],
        errors="coerce"
    ).dropna()

    if len(timestamps):
        datas_zabbix = pd.to_datetime(
            timestamps,
            unit="s",
            utc=True
        )

        print("Eventos:", datas_zabbix.min(), "até", datas_zabbix.max())

    print("\n========== FIM DA ANÁLISE ==========")

def auditoria_completa(empresas, pontos, chamados, faturamento,
                       cancelamentos, omie_clientes, omie_contas,
                       zabbix):

    import pandas as pd
    import numpy as np
    import re
    import unicodedata

    print("\n" + "=" * 75)
    print("AUDITORIA COMPLETA DAS PLANILHAS")
    print("=" * 75)

    tabelas = {
        "Bitrix - Empresas": empresas,
        "Bitrix - Pontos": pontos,
        "Bitrix - Chamados": chamados,
        "Bitrix - Faturamento": faturamento,
        "Bitrix - Cancelamentos": cancelamentos,
        "Omie - Clientes": omie_clientes,
        "Omie - Contas": omie_contas,
        "Zabbix - Eventos": zabbix
    }

    def normalizar(texto):
        texto = unicodedata.normalize("NFKD", str(texto))
        texto = "".join(
            c for c in texto if not unicodedata.combining(c)
        )
        return re.sub(r"[^a-z0-9]", "", texto.lower())

    def encontrar_coluna(df, candidatos):
        colunas = {
            normalizar(coluna): coluna
            for coluna in df.columns
        }

        for candidato in candidatos:
            chave = normalizar(candidato)

            if chave in colunas:
                return colunas[chave]

        for chave, original in colunas.items():
            if any(normalizar(c) in chave for c in candidatos):
                return original

        return None

    # ---------------------------------------------------------
    # 1. ESTRUTURA GERAL
    # ---------------------------------------------------------

    print("\n[1] ESTRUTURA DAS PLANILHAS")

    for nome, df in tabelas.items():
        print(f"\n--- {nome} ---")
        print("Registros:", len(df))
        print("Colunas:", len(df.columns))
        print("Duplicatas completas:", df.duplicated().sum())
        print("Valores ausentes:", df.isna().sum().sum())

        print("Colunas disponíveis:")

        for coluna in df.columns:
            print(f"  - {coluna}")

    # ---------------------------------------------------------
    # 2. IDENTIFICAÇÃO DE COLUNAS TEMPORAIS
    # ---------------------------------------------------------

    print("\n[2] ANÁLISE DE DATAS E PERÍODOS")

    palavras_data = [
        "data", "date", "dt", "clock", "timestamp",
        "criado", "criacao", "abertura", "fechamento",
        "emissao", "vencimento", "pagamento",
        "competencia", "desativacao", "cancelamento",
        "inicio", "fim", "vigencia"
    ]

    periodos = {}

    for nome, df in tabelas.items():
        print(f"\n--- {nome} ---")

        encontradas = []

        for coluna in df.columns:
            chave = normalizar(coluna)

            parece_data = (
                any(p in chave for p in palavras_data)
                or pd.api.types.is_datetime64_any_dtype(df[coluna])
            )

            if not parece_data:
                continue

            serie = df[coluna]

            if "clock" in chave or "timestamp" in chave:
                numerica = pd.to_numeric(serie, errors="coerce")
                datas = pd.to_datetime(
                    numerica,
                    unit="s",
                    errors="coerce",
                    utc=True
                )
            else:
                datas = pd.to_datetime(
                    serie,
                    errors="coerce",
                    format="mixed",
                    utc=True
                )

            validas = datas.dropna()

            if len(validas) == 0:
                print(f"{coluna}: nenhuma data válida")
                continue

            info = {
                "tabela": nome,
                "coluna": coluna,
                "inicio": validas.min(),
                "fim": validas.max(),
                "validas": len(validas),
                "invalidas": len(serie) - len(validas)
            }

            periodos[f"{nome}.{coluna}"] = info
            encontradas.append(info)

            print(
                f"{coluna}: {info['inicio']} até {info['fim']}"
            )
            print(
                f"  Datas válidas: {info['validas']} | "
                f"Inválidas: {info['invalidas']}"
            )

        if not encontradas:
            print("Nenhuma coluna temporal identificada.")

    # ---------------------------------------------------------
    # 3. IDENTIFICAÇÃO DAS CHAVES
    # ---------------------------------------------------------

    print("\n[3] POSSÍVEIS CHAVES DE RELACIONAMENTO")

    candidatos_chaves = [
        "cliente_id",
        "cliente",
        "id_empresa",
        "cnpj",
        "cnpj_cpf",
        "codigo_cliente_omie",
        "codigo_cliente_fornecedor",
        "etiqueta",
        "tag_CODIGO_INTEGRACAO_PONTO_ACESSO",
        "pontos"
    ]

    chaves = {}

    for nome, df in tabelas.items():
        print(f"\n--- {nome} ---")

        encontradas = []

        for coluna in df.columns:
            chave = normalizar(coluna)

            if not any(normalizar(c) in chave for c in candidatos_chaves):
                continue

            serie = df[coluna]

            encontradas.append(coluna)

            print(f"\nColuna: {coluna}")
            print("  Vazios:", serie.isna().sum())
            print("  Valores distintos:", serie.nunique(dropna=True))
            print("  Duplicados:", serie.duplicated().sum())

            exemplos = serie.dropna().astype(str).head(3).tolist()
            print("  Exemplos:", exemplos)

        chaves[nome] = encontradas

        if not encontradas:
            print("Nenhuma chave identificada automaticamente.")

    # ---------------------------------------------------------
    # 4. RELACIONAMENTOS PRINCIPAIS
    # ---------------------------------------------------------

    print("\n[4] VALIDAÇÃO DOS RELACIONAMENTOS")

    def limpar_cnpj(serie):
        return (
            serie.astype("string")
            .str.replace(r"\.0$", "", regex=True)
            .str.replace(r"\D", "", regex=True)
        )

    def verificar_relacao(nome, origem, coluna_origem,
                          destino, coluna_destino,
                          normalizador=None):

        print(f"\n{nome}")

        if coluna_origem not in origem.columns:
            print("  Coluna de origem não encontrada.")
            return

        if coluna_destino not in destino.columns:
            print("  Coluna de destino não encontrada.")
            return

        a = origem[coluna_origem].dropna()
        b = destino[coluna_destino].dropna()

        if normalizador:
            a = normalizador(a)
            b = normalizador(b)
        else:
            a = a.astype("string").str.strip()
            b = b.astype("string").str.strip()

        conjunto = set(b.dropna())

        encontrados = a.isin(conjunto).sum()

        print("  Registros na origem:", len(a))
        print("  Correspondências:", encontrados)
        print("  Sem correspondência:", len(a) - encontrados)
        print(
            "  Cobertura:",
            round(encontrados / len(a) * 100, 2) if len(a) else 0,
            "%"
        )

    empresa_id = encontrar_coluna(
        empresas, ["cliente_id", "id_empresa", "id"]
    )
    ponto_cliente = encontrar_coluna(
        pontos, ["cliente_id", "cliente", "id_empresa"]
    )
    chamado_cliente = encontrar_coluna(
        chamados, ["cliente_id", "cliente", "id_empresa"]
    )
    faturamento_cliente = encontrar_coluna(
        faturamento, ["cliente_id", "cliente", "id_empresa"]
    )
    cancelamento_cliente = encontrar_coluna(
        cancelamentos, ["cliente_id", "cliente", "id_empresa"]
    )

    cnpj_empresa = encontrar_coluna(empresas, ["cnpj"])
    cnpj_omie = encontrar_coluna(
        omie_clientes, ["cnpj_cpf", "cnpj"]
    )

    etiqueta_ponto = encontrar_coluna(pontos, ["etiqueta"])
    etiqueta_zabbix = encontrar_coluna(
        zabbix, ["tag_CODIGO_INTEGRACAO_PONTO_ACESSO"]
    )

    codigo_omie = encontrar_coluna(
        omie_clientes, ["codigo_cliente_omie"]
    )
    codigo_conta = encontrar_coluna(
        omie_contas, ["codigo_cliente_fornecedor"]
    )

    if empresa_id and ponto_cliente:
        verificar_relacao(
            "Empresas -> Pontos",
            pontos, ponto_cliente,
            empresas, empresa_id
        )

    if empresa_id and chamado_cliente:
        verificar_relacao(
            "Empresas -> Chamados",
            chamados, chamado_cliente,
            empresas, empresa_id
        )

    if empresa_id and faturamento_cliente:
        verificar_relacao(
            "Empresas -> Faturamento",
            faturamento, faturamento_cliente,
            empresas, empresa_id
        )

    if empresa_id and cancelamento_cliente:
        verificar_relacao(
            "Empresas -> Cancelamentos",
            cancelamentos, cancelamento_cliente,
            empresas, empresa_id
        )

    if cnpj_empresa and cnpj_omie:
        verificar_relacao(
            "Empresas -> Omie Clientes (CNPJ)",
            empresas, cnpj_empresa,
            omie_clientes, cnpj_omie,
            limpar_cnpj
        )

    if codigo_omie and codigo_conta:
        verificar_relacao(
            "Omie Clientes -> Contas a receber",
            omie_contas, codigo_conta,
            omie_clientes, codigo_omie
        )

    if etiqueta_ponto and etiqueta_zabbix:
        verificar_relacao(
            "Pontos -> Zabbix",
            zabbix, etiqueta_zabbix,
            pontos, etiqueta_ponto
        )

    # ---------------------------------------------------------
    # 5. CANCELAMENTOS
    # ---------------------------------------------------------

    print("\n[5] ANÁLISE DOS CANCELAMENTOS")

    print("Total de registros:", len(cancelamentos))

    if cancelamento_cliente:
        print(
            "Clientes distintos:",
            cancelamentos[cancelamento_cliente].nunique()
        )

        print(
            "Clientes com múltiplos registros:",
            (
                cancelamentos[cancelamento_cliente]
                .value_counts() > 1
            ).sum()
        )

    etapa = encontrar_coluna(
        cancelamentos, ["etapa", "status"]
    )

    if etapa:
        print("\nDistribuição das etapas:")
        print(
            cancelamentos[etapa]
            .value_counts(dropna=False)
            .to_string()
        )

    motivo = encontrar_coluna(
        cancelamentos, ["motivo", "razao"]
    )

    if motivo:
        print("\nPrincipais motivos:")
        print(
            cancelamentos[motivo]
            .value_counts(dropna=False)
            .head(20)
            .to_string()
        )

    # ---------------------------------------------------------
    # 6. ZABBIX
    # ---------------------------------------------------------

    print("\n[6] ANÁLISE DOS EVENTOS ZABBIX")

    valor = encontrar_coluna(zabbix, ["value"])
    recuperacao = encontrar_coluna(zabbix, ["r_eventid"])
    host = encontrar_coluna(zabbix, ["host"])
    severidade = encontrar_coluna(zabbix, ["severity"])

    if valor:
        print("\nDistribuição de value:")
        print(zabbix[valor].value_counts(dropna=False).to_string())

    if recuperacao:
        serie = pd.to_numeric(
            zabbix[recuperacao],
            errors="coerce"
        )

        print("\nr_eventid:")
        print("Vazios:", zabbix[recuperacao].isna().sum())
        print("Zero:", (serie == 0).sum())
        print("Positivos:", (serie > 0).sum())

    if host:
        print("\nHosts distintos:", zabbix[host].nunique())

    if severidade:
        print("\nDistribuição de severidade:")
        print(
            zabbix[severidade]
            .value_counts(dropna=False)
            .sort_index()
            .to_string()
        )

    # ---------------------------------------------------------
    # 7. RESUMO FINAL
    # ---------------------------------------------------------

    print("\n" + "=" * 75)
    print("RESUMO FINAL DA AUDITORIA")
    print("=" * 75)

    print("Planilhas analisadas:", len(tabelas))
    print("Colunas temporais identificadas:", len(periodos))

    print("\nDatas mais antigas e recentes:")

    if periodos:
        datas_inicio = [
            item["inicio"] for item in periodos.values()
        ]
        datas_fim = [
            item["fim"] for item in periodos.values()
        ]

        print("Início geral:", min(datas_inicio))
        print("Fim geral:", max(datas_fim))

    print("\nAuditoria concluída.")

    return {
        "periodos": pd.DataFrame(periodos.values()),
        "chaves": chaves,
        "colunas": {
            nome: list(df.columns)
            for nome, df in tabelas.items()
        }
    }

auditoria = auditoria_completa(
    empresas,
    pontos,
    chamados,
    faturamento,
    cancelamentos,
    omie_clientes,
    omie_contas,
    zabbix
)