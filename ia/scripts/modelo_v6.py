"""Modelo v6: ensemble por média de rankings de três modelos complementares.

    Random Forest  (56 variáveis)  ┐
    Extra Trees    (56 variáveis)  ├─ cada um ordena os clientes → média dos rankings → calibração de Platt
    Regressão logística (19 chave) ┘

Por que assim (detalhes e números em ia/MODELO.md, seção "v6"):
  - Com ~74 clientes que pediram cancelamento, métodos de *bagging* (florestas) erram menos que o *boosting*
    do v5: o boosting corrige exemplo a exemplo e acaba "decorando" os poucos positivos; a floresta tira a média de
    centenas de árvores independentes e reduz a variância (scikit-learn User Guide, seção 1.11 Ensembles).
  - Extra Trees sorteia também os pontos de corte: ainda menos variância. A logística enxerga relações lineares
    simples nas 19 variáveis-chave. Erros diferentes → a média dos três é mais estável que cada um.
  - Média de RANKINGS (e não de probabilidades) porque cada modelo tem uma escala diferente; a ordem dos clientes
    é o que importa para a lista de ação. A probabilidade final vem de uma calibração de Platt feita só com
    previsões fora da amostra.
  - Variáveis de cadastro sem relação causal (dias desde o cadastro, UF, faixa de colaboradores, porte) saíram.

Este módulo é usado por treinar_e_gerar_previsoes.py (produção) e por avaliar_backtest.py (teste no passado),
para que o modelo medido seja exatamente o modelo publicado.
"""
import numpy as np
import pandas as pd
from sklearn.ensemble import ExtraTreesClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression

SEMENTE = 42

# 60 variáveis do v5 menos as 4 de cadastro. Lista explícita: novas colunas nos snapshots não entram sem querer.
VARIAVEIS_ARVORES = [
    "segmento_empresa", "area_atuacao", "tipo_contrato", "sla_base", "capacidade_maxima_pontos", "pontos_ativos",
    "pontos_iniciados_90d", "pontos_encerrados_90d", "chamados_90d", "chamados_abertos_90d", "chamados_fora_sla_90d",
    "chamados_escalados_90d", "chamados_repetidos_90d", "chamados_problema_configuracao_90d",
    "chamados_problema_duvida_informacao_90d", "chamados_problema_indisponibilidade_90d",
    "chamados_problema_lentidao_90d", "chamados_problema_oscilacao_90d", "chamados_problema_perda_de_pacotes_90d",
    "faturas_90d", "valor_faturado_90d", "pontos_faturados_90d", "contas_emitidas_90d", "valor_contas_emitidas_90d",
    "contas_atrasadas", "valor_em_atraso", "contas_a_vencer", "valor_total_em_aberto", "pct_titulos_atrasados_90d",
    "dias_atraso_medio", "eventos_zabbix_90d", "problemas_zabbix_90d", "problemas_resolvidos_90d",
    "severidade_media_zabbix_90d", "problemas_severidade_alta_90d", "hosts_afetados_90d",
    "tempo_medio_resolucao_horas_90d", "problemas_nao_resolvidos", "dias_ate_fim_vigencia",
    "pedidos_parciais_anteriores", "taxa_fora_sla", "chamados_por_ponto", "problemas_por_ponto", "ocupacao_contrato",
    "taxa_alta_severidade", "atraso_sobre_aberto", "faturado_por_ponto", "graves_por_ponto", "delta_chamados_90d",
    "delta_chamados_fora_sla_90d", "delta_problemas_zabbix_90d", "delta_problemas_severidade_alta_90d",
    "delta_valor_em_atraso", "delta_contas_atrasadas", "delta_pontos_ativos", "delta_valor_faturado_90d",
]
CATEGORICAS = ["segmento_empresa", "area_atuacao", "tipo_contrato", "sla_base"]
HIPERPARAMETROS = {  # escolhidos na fase C da bancada (centro do platô no período de desenvolvimento)
    "floresta": dict(n_estimators=500, min_samples_leaf=10, max_features="sqrt", class_weight="balanced_subsample"),
    "extra_trees": dict(n_estimators=500, min_samples_leaf=10, max_features="sqrt", class_weight="balanced_subsample"),
    "logistica": dict(C=0.1, class_weight="balanced", max_iter=3000),
}


def variaveis_linear():
    from scripts import explicacoes as ex
    return ex.variaveis_chave()


class Arvores:
    """Random Forest ou Extra Trees com categóricas codificadas como inteiros (mapa aprendido no treino)."""

    def __init__(self, tipo):
        self.tipo = tipo

    def _codificar(self, X):
        X = X[self.variaveis].copy()
        for c in self.cats:
            X[c] = pd.Categorical(X[c].astype(str), categories=self.mapa[c]).codes
        return X.astype("float64").replace([np.inf, -np.inf], np.nan).fillna(-1)

    def fit(self, X, y):
        self.variaveis = list(X.columns)
        self.cats = [c for c in CATEGORICAS if c in self.variaveis]
        self.mapa = {c: sorted(X[c].astype(str).unique()) for c in self.cats}
        cls = RandomForestClassifier if self.tipo == "floresta" else ExtraTreesClassifier
        self.modelo = cls(random_state=SEMENTE, n_jobs=-1, **HIPERPARAMETROS[self.tipo]).fit(self._codificar(X), y)
        return self

    def predict_proba(self, X):
        return self.modelo.predict_proba(self._codificar(X))[:, 1]

    def importancias(self):
        return pd.Series(self.modelo.feature_importances_, index=self.variaveis)


class Logistica:
    """Regressão logística com log com sinal, mediana nos ausentes, padronização (±5 dp) e one-hot."""

    def _transformar(self, X):
        Z = X[self.num].astype("float64").replace([np.inf, -np.inf], np.nan)
        Z = (np.sign(Z) * np.log1p(np.abs(Z))).fillna(self.med)
        Z = ((Z - self.mu) / self.dp).clip(-5, 5)
        for c in self.cats:
            for v in self.niveis[c]:
                Z[f"{c}={v}"] = (X[c].astype(str) == v).astype(float)
        return Z.fillna(0).to_numpy()

    def fit(self, X, y):
        self.cats = [c for c in CATEGORICAS if c in X.columns]
        self.num = [c for c in X.columns if c not in self.cats]
        Z = X[self.num].astype("float64").replace([np.inf, -np.inf], np.nan)
        Z = np.sign(Z) * np.log1p(np.abs(Z))
        self.med = Z.median()
        Z = Z.fillna(self.med)
        self.mu, self.dp = Z.mean(), Z.std().replace(0, 1).fillna(1)
        self.niveis = {c: sorted(X[c].astype(str).unique()) for c in self.cats}
        self.modelo = LogisticRegression(**HIPERPARAMETROS["logistica"]).fit(self._transformar(X), y)
        return self

    def predict_proba(self, X):
        return self.modelo.predict_proba(self._transformar(X))[:, 1]


class EnsembleV6:
    """Treina os três membros e combina por média de rankings dentro de cada data (corte transversal)."""

    def fit(self, df, alvo="cancelou_90d"):
        y = df[alvo].to_numpy()
        va, vl = VARIAVEIS_ARVORES, variaveis_linear()
        self.membros = {
            "floresta": (Arvores("floresta").fit(df[va], y), va),
            "extra_trees": (Arvores("extra_trees").fit(df[va], y), va),
            "logistica": (Logistica().fit(df[vl], y), vl),
        }
        return self

    def notas_membros(self, df):
        return pd.DataFrame({n: m.predict_proba(df[v]) for n, (m, v) in self.membros.items()}, index=df.index)

    def nota(self, df, grupo=None):
        """Média dos rankings percentuais (0-1) de cada membro. `grupo`: coluna que separa datas diferentes."""
        n = self.notas_membros(df)
        if grupo is None:
            return n.rank(pct=True).mean(axis=1).to_numpy()
        return n.groupby(df[grupo].to_numpy()).rank(pct=True).mean(axis=1).to_numpy()

    def importancias(self):
        """Importância média das duas florestas (redução de impureza), normalizada para somar 1."""
        imp = (self.membros["floresta"][0].importancias() + self.membros["extra_trees"][0].importancias()) / 2
        return imp / imp.sum()
