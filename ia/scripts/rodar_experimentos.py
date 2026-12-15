"""Roda as fases de experimentos do v6 e grava os resultados em ia/saidas/experimentos/.

    python ia/scripts/rodar_experimentos.py A      # próximos passos do MODELO.md (variáveis, logística, sensibilidade)
    python ia/scripts/rodar_experimentos.py B      # outros algoritmos (mapa do scikit-learn)
    python ia/scripts/rodar_experimentos.py C      # hiperparâmetros, pesos, alvo
    python ia/scripts/rodar_experimentos.py D      # ensembles e confirmação final

Cada fase acrescenta linhas em resultados.csv (uma por configuração) e comparações com IC em comparacoes.csv.
As notas ficam em cache: rodar de novo só treina o que mudou.
"""
import sys
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))
from scripts import experimentos as E  # noqa: E402
from scripts import modelos_candidatos as M  # noqa: E402

CADASTRO = ["dias_desde_cadastro", "uf", "faixa_colaboradores", "porte_empresa"]
NOVAS_V6 = ["chamados_30d", "chamados_fora_sla_30d", "max_chamados_um_ponto_90d", "chamados_visita_campo_90d",
            "horas_medias_fechamento_90d", "max_dias_atraso", "valor_faturado_30d", "problemas_zabbix_30d",
            "max_problemas_um_ponto_90d", "horas_indisponivel_90d", "problemas_longos_90d", "dias_desde_ultimo_pedido",
            "tendencia_problemas", "tendencia_chamados", "concentracao_problemas", "horas_indisponivel_por_ponto",
            "tendencia_faturamento", "atraso_sobre_faturado", "vigencia_na_janela"]
TOLERANCIAS = ["pct_titulos_atrasados_tol0_90d", "pct_titulos_atrasados_tol15_90d"]


def V5():
    return E.variaveis_v5()


def V6():
    return V5() + NOVAS_V6


def sem(lista, tirar):
    return [v for v in lista if v not in tirar]


def chave():
    from scripts import explicacoes as ex
    return ex.variaveis_chave()


REGISTRO = {}


def registrar(exp):
    notas = E.rodar(exp)
    REGISTRO[exp.nome] = notas
    return notas


def gravar(nomes, fase):
    E.SAIDA.mkdir(parents=True, exist_ok=True)
    linhas = [dict(fase=fase, **E.resumo(n, REGISTRO[n])) for n in nomes]
    df = pd.DataFrame(linhas)
    arq = E.SAIDA / "resultados.csv"
    if arq.exists():
        antigo = pd.read_csv(arq)
        df = pd.concat([antigo[~antigo.config.isin(df.config)], df], ignore_index=True)
    df.to_csv(arq, index=False)
    cols = ["config", "dev_acertos10", "dev_auc", "dev_ap", "dev_top50", "conf_acertos10", "conf_auc", "qq_recall10"]
    print(df[df.config.isin(nomes)][cols].round(3).to_string(index=False))


def comparar(base, outros, cortes=E.DESENVOLVIMENTO, rotulo="dev"):
    linhas = []
    for o in outros:
        b = E.bootstrap(REGISTRO[base], REGISTRO[o], cortes=cortes, n=1000)
        linhas.append(dict(base=base, config=o, amostra=rotulo, **b))
    df = pd.DataFrame(linhas)
    arq = E.SAIDA / "comparacoes.csv"
    if arq.exists():
        antigo = pd.read_csv(arq)
        chave_ = antigo.base + "|" + antigo.config + "|" + antigo.amostra
        df_chave = set(df.base + "|" + df.config + "|" + df.amostra)
        df = pd.concat([antigo[~chave_.isin(df_chave)], df], ignore_index=True)
    df.to_csv(arq, index=False)
    print(df[(df.base == base) & df.config.isin(outros) & (df.amostra == rotulo)].round(3).to_string(index=False))


def fase_A():
    ref = registrar(E.Exp("v5_referencia", V5(), M.gbm_v5))
    exps = [
        E.Exp("A1_v5+novas", V6(), M.gbm_v5, descricao="v5 + 19 variáveis novas (tendência, concentração por ponto...)"),
        E.Exp("A2_v5-cadastro", sem(V5(), CADASTRO), M.gbm_v5, descricao="v5 sem dias_desde_cadastro, uf, colaboradores, porte"),
        E.Exp("A3_v5+novas-cadastro", sem(V6(), CADASTRO), M.gbm_v5),
        E.Exp("A4_v5+tol0", sem(V5(), ["pct_titulos_atrasados_90d"]) + ["pct_titulos_atrasados_tol0_90d"], M.gbm_v5),
        E.Exp("A5_v5+tol15", sem(V5(), ["pct_titulos_atrasados_90d"]) + ["pct_titulos_atrasados_tol15_90d"], M.gbm_v5),
        E.Exp("A6_v5+ponto", V5() + ["max_chamados_um_ponto_90d", "max_problemas_um_ponto_90d", "concentracao_problemas",
                                      "horas_indisponivel_90d", "horas_indisponivel_por_ponto", "problemas_longos_90d"], M.gbm_v5),
        E.Exp("A7_v5+tendencia", V5() + ["chamados_30d", "chamados_fora_sla_30d", "problemas_zabbix_30d", "tendencia_problemas",
                                          "tendencia_chamados", "valor_faturado_30d", "tendencia_faturamento"], M.gbm_v5),
        E.Exp("L1_logistica_chave", chave(), M.logistica, descricao="regressão logística nas 19 variáveis-chave (config F)"),
        E.Exp("L2_logistica_v5", V5(), M.logistica),
        E.Exp("L3_logistica_v6", V6(), M.logistica),
        E.Exp("L4_logistica_v6-cadastro", sem(V6(), CADASTRO), M.logistica),
        E.Exp("L5_logistica_chave+novas", chave() + NOVAS_V6, M.logistica),
    ]
    for e in exps:
        registrar(e)
    # ensembles pós-treino (média de ranks): GBM + logística
    REGISTRO["X1_v5+L1"] = E.combinar([ref, REGISTRO["L1_logistica_chave"]])
    REGISTRO["X2_A3+L4"] = E.combinar([REGISTRO["A3_v5+novas-cadastro"], REGISTRO["L4_logistica_v6-cadastro"]])
    REGISTRO["X3_A1+L3"] = E.combinar([REGISTRO["A1_v5+novas"], REGISTRO["L3_logistica_v6"]])
    nomes = ["v5_referencia"] + [e.nome for e in exps] + ["X1_v5+L1", "X2_A3+L4", "X3_A1+L3"]
    gravar(nomes, "A")
    comparar("v5_referencia", nomes[1:])


def fase_B():
    """Outros algoritmos. Árvores nas variáveis do v5; modelos que dependem de distância ou de linearidade nas
    19 variáveis-chave (com muitas variáveis eles pioram, como a fase A mostrou para a logística)."""
    for n in ["v5_referencia", "L1_logistica_chave"]:
        registrar(E.Exp(n, V5() if n.startswith("v5") else chave(), M.gbm_v5 if n.startswith("v5") else M.logistica))
    exps = [
        E.Exp("B01_hist_gb", V5(), M.ajustar_hgb),
        E.Exp("B02_lightgbm", V5(), M.ajustar_lgbm),
        E.Exp("B03_xgboost", V5(), M.ajustar_xgb),
        E.Exp("B04_catboost", V5(), M.catboost),
        E.Exp("B05_random_forest", V5(), M.floresta),
        E.Exp("B06_extra_trees", V5(), M.extra_trees),
        E.Exp("B07_svm_linear_chave", chave(), M.svm_linear),
        E.Exp("B08_svm_rbf_chave", chave(), M.svm_rbf),
        E.Exp("B09_knn50_chave", chave(), M.com(M.knn, k=50)),
        E.Exp("B10_knn200_chave", chave(), M.com(M.knn, k=200)),
        E.Exp("B11_naive_bayes_chave", chave(), M.naive_bayes),
        E.Exp("B12_mlp_chave", chave(), M.mlp),
        E.Exp("B13_random_forest_chave", chave(), M.floresta),
        E.Exp("B14_catboost_chave", chave(), M.catboost),
    ]
    for e in exps:
        registrar(e)
    nomes = ["v5_referencia", "L1_logistica_chave"] + [e.nome for e in exps]
    gravar(nomes, "B")
    comparar("v5_referencia", nomes[1:])


def fase_C():
    """Hiperparâmetros das florestas e da logística, conjuntos de variáveis, pesos por recência e alvo.
    Escolhas feitas SÓ no desenvolvimento; a confirmação aparece na tabela apenas para conferência."""
    registrar(E.Exp("v5_referencia", V5(), M.gbm_v5))
    exps = []
    for folha in (5, 10, 20, 40, 80):
        for mf in ("sqrt", 0.3, 0.5):
            exps.append(E.Exp(f"C_rf_f{folha}_m{mf}", V5(), M.com(M.floresta, folha=folha, max_features=mf)))
    for folha in (5, 10, 20, 40):
        for mf in ("sqrt", 0.5):
            exps.append(E.Exp(f"C_et_f{folha}_m{mf}", V5(), M.com(M.extra_trees, folha=folha, max_features=mf)))
    for C in (0.01, 0.03, 0.1, 0.3, 1.0):
        exps.append(E.Exp(f"C_log_C{C}", chave(), M.com(M.logistica, C=C)))
    exps.append(E.Exp("C_log_l1_C0.1", chave(), M.com(M.logistica, C=0.1, penalidade="l1")))
    for e in exps:
        registrar(e)
    nomes = ["v5_referencia"] + [e.nome for e in exps]
    gravar(nomes, "C")


def fase_C2():
    """Com os melhores hiperparâmetros da fase C: conjuntos de variáveis, peso por recência e alvo."""
    rf = M.com(M.floresta, folha=RF_FOLHA, max_features=RF_MF)
    registrar(E.Exp("v5_referencia", V5(), M.gbm_v5))
    exps = [
        E.Exp("C2_rf_v5", V5(), rf),
        E.Exp("C2_rf_v6", V6(), rf),
        E.Exp("C2_rf_v5-cadastro", sem(V5(), CADASTRO), rf),
        E.Exp("C2_rf_v6-cadastro", sem(V6(), CADASTRO), rf),
        E.Exp("C2_rf_v6+tol", V6() + TOLERANCIAS, rf),
        E.Exp("C2_rf_v5_recencia365", V5(), rf, peso_recencia=365),
        E.Exp("C2_rf_v5_recencia180", V5(), rf, peso_recencia=180),
        E.Exp("C2_rf_v5_alvo_qualquer", V5(), rf, alvo="cancelou_90d_qualquer_motivo", filtrar_encerramento=False),
    ]
    for e in exps:
        registrar(e)
    nomes = ["v5_referencia"] + [e.nome for e in exps]
    gravar(nomes, "C2")
    comparar("v5_referencia", nomes[1:])


def membros_D():
    """Modelos-base dos ensembles (todos já avaliados nas fases anteriores; vêm do cache)."""
    vars_rf = VARS_FLORESTA()
    return {
        "G": registrar(E.Exp("v5_referencia", V5(), M.gbm_v5)),
        "RF": registrar(E.Exp("D_rf", vars_rf, M.com(M.floresta, folha=RF_FOLHA, max_features=RF_MF))),
        "ET": registrar(E.Exp("D_et", vars_rf, M.com(M.extra_trees, folha=10, max_features="sqrt"))),
        "LR": registrar(E.Exp("C_log_C0.1", chave(), M.com(M.logistica, C=0.1))),
        "NB": registrar(E.Exp("B11_naive_bayes_chave", chave(), M.naive_bayes)),
    }


COMBOS_D = ["RF", "ET", "RF+ET", "RF+LR", "ET+LR", "RF+ET+LR", "RF+G", "RF+G+LR", "RF+ET+G", "RF+ET+G+LR", "RF+ET+LR+NB", "G+LR"]


def fase_D():
    m = membros_D()
    nomes = []
    for combo in COMBOS_D:
        partes = combo.split("+")
        nome = "D_" + combo
        REGISTRO[nome] = m[partes[0]] if len(partes) == 1 else E.combinar([m[p] for p in partes])
        nomes.append(nome)
    gravar(["v5_referencia"] + nomes, "D")
    comparar("v5_referencia", nomes, E.DESENVOLVIMENTO, "dev")
    comparar("v5_referencia", nomes, E.CONFIRMACAO, "conf")
    comparar("v5_referencia", nomes, E.CORTES, "tudo")


def VARS_FLORESTA():
    return sem(V5(), CADASTRO)   # fase C2: tirar cadastro empatou em acertos e melhorou AUC, sem piorar a confirmação


RF_FOLHA, RF_MF = 10, "sqrt"   # escolhido na fase C (centro do platô no desenvolvimento)


if __name__ == "__main__":
    fases = sys.argv[1:] or ["A"]
    for f in fases:
        globals()[f"fase_{f}"]()
