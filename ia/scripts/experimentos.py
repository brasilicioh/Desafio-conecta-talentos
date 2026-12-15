"""Bancada de experimentos do modelo (v6).

Avalia qualquer combinação de variáveis + alvo + algoritmo com o mesmo "teste no passado" do avaliar_backtest.py:
para cada data de corte C, treina só com snapshots cujo rótulo já era conhecido em C (data + 90 dias <= C),
pontua os clientes da base em C e compara com quem pediu cancelamento em [C, C + 90 dias).

Proteção contra "escolher o modelo olhando a prova":
  DESENVOLVIMENTO = 6 primeiras datas (2025-08-28 a 2026-01-25) -> todas as escolhas são feitas aqui
  CONFIRMACAO     = 4 últimas datas  (2026-02-24 a 2026-05-25) -> só para conferir no final
Comparações entre configurações usam bootstrap por CLIENTE (o mesmo cliente sorteado vale em todas as datas),
o que respeita a correlação entre datas do mesmo cliente.

Uso como biblioteca (ver ia/scripts/rodar_experimentos.py) ou direto:
    python ia/scripts/experimentos.py            # roda a referência v5 e imprime o resumo
As notas de cada configuração ficam em cache (ia/saidas/experimentos/cache/) para combinar modelos sem retreinar.
"""
import hashlib
import json
import sys
import warnings
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))
from scripts import treinar_e_gerar_previsoes as v5  # noqa: E402

warnings.filterwarnings("ignore")
SAIDA = RAIZ / "saidas" / "experimentos"
CACHE = SAIDA / "cache"
CORTES = pd.date_range("2025-08-28", "2026-05-25", freq="30D").strftime("%Y-%m-%d").tolist()
DESENVOLVIMENTO, CONFIRMACAO = CORTES[:6], CORTES[6:]
HORIZONTE = 90
FRAC = 0.10
ID, DATA = "cliente_id", "data_referencia"
VERDADES = ("cancelou_90d", "cancelou_90d_qualquer_motivo")


# ----------------------------------------------------------------------------- DADOS
def engenharia_v6(df):
    """Engenharia do v5 + razões das variáveis novas do v6. Só olha para o passado do próprio cliente."""
    df = v5.engenharia(df)
    div = lambda a, b: a / b.replace(0, np.nan)
    if "problemas_zabbix_30d" in df:
        df["tendencia_problemas"] = div(df.problemas_zabbix_30d * 3, df.problemas_zabbix_90d)   # >1 = acelerando
        df["tendencia_chamados"] = div(df.chamados_30d * 3, df.chamados_90d)
        df["concentracao_problemas"] = div(df.max_problemas_um_ponto_90d, df.problemas_zabbix_90d)
        df["horas_indisponivel_por_ponto"] = div(df.horas_indisponivel_90d, df.pontos_ativos)
        df["tendencia_faturamento"] = div(df.valor_faturado_30d * 3, df.valor_faturado_90d)    # <1 = caindo
        df["atraso_sobre_faturado"] = div(df.valor_em_atraso, df.valor_faturado_90d)
        df["vigencia_na_janela"] = df.dias_ate_fim_vigencia.between(-90, 180).astype(float)
    return df


_BASE = None


def carregar():
    global _BASE
    if _BASE is None:
        df = engenharia_v6(pd.read_csv(RAIZ / "dados" / "processados" / "snapshots_clientes.csv"))
        df[v5.CATS] = df[v5.CATS].astype(object)
        df[ID] = df[ID].astype(str)
        _BASE = df
    return _BASE


def variaveis_v5():
    return json.loads((RAIZ / "saidas" / "treino_v5" / "metricas.json").read_text(encoding="utf-8"))["variaveis"]


def todas_variaveis(df=None):
    df = carregar() if df is None else df
    excluir = v5.EXCLUIR | {"motivo_pedido_futuro"}
    return [c for c in df.columns if c not in excluir]


# ----------------------------------------------------------------------------- CONFIGURAÇÃO
@dataclass
class Exp:
    nome: str
    variaveis: list
    modelo: Callable              # modelo(Xtr, ytr, Xte, cats, pesos) -> notas (maior = mais risco)
    alvo: str = "cancelou_90d"
    filtrar_encerramento: bool = True
    peso_recencia: float | None = None   # meia-vida em dias para dar mais peso a snapshots recentes
    descricao: str = ""
    extras: dict = field(default_factory=dict)

    def chave(self):
        txt = json.dumps([self.nome, sorted(self.variaveis), self.alvo, self.filtrar_encerramento, self.peso_recencia,
                          getattr(self.modelo, "__name__", str(self.modelo)), self.extras], default=str)
        return hashlib.md5(txt.encode()).hexdigest()[:10]


def _dias(a, b):
    return (pd.Timestamp(b) - pd.Timestamp(a)).days


def rodar(exp: Exp, cortes=CORTES, usar_cache=True, verbose=True):
    """Devolve {corte: Series(notas, index=cliente_id)}."""
    CACHE.mkdir(parents=True, exist_ok=True)
    arq = CACHE / f"{exp.nome}__{exp.chave()}.joblib"
    if usar_cache and arq.exists():
        salvo = joblib.load(arq)
        if all(c in salvo for c in cortes):
            return {c: salvo[c] for c in cortes}
    df = carregar()
    cats = [c for c in v5.CATS if c in exp.variaveis]
    notas = {}
    for corte in cortes:
        tr = df[df[DATA].map(lambda d: _dias(d, corte) >= HORIZONTE)]
        if exp.filtrar_encerramento:
            tr = v5.tabela_treino(tr)
        te = df[df[DATA] == corte]
        pesos = None
        if exp.peso_recencia:
            idade = tr[DATA].map(lambda d: _dias(d, corte)).to_numpy()
            pesos = 0.5 ** (idade / exp.peso_recencia)
        s = exp.modelo(tr[exp.variaveis], tr[exp.alvo].to_numpy(), te[exp.variaveis], cats, pesos)
        notas[corte] = pd.Series(np.asarray(s, dtype=float), index=te[ID].to_numpy())
    joblib.dump(notas, arq)
    if verbose:
        print(f"  [{exp.nome}] ok")
    return notas


# ----------------------------------------------------------------------------- MÉTRICAS
def verdade(corte, coluna="cancelou_90d"):
    df = carregar()
    te = df[df[DATA] == corte]
    return pd.Series(te[coluna].to_numpy(), index=te[ID].to_numpy())


def _metricas_corte(s, y):
    s = s.reindex(y.index).fillna(s.min() - 1).to_numpy()
    yv = y.to_numpy()
    k = int(len(yv) * FRAC)
    ordem = np.argsort(-s, kind="stable")
    return dict(positivos=int(yv.sum()), auc=roc_auc_score(yv, s), ap=average_precision_score(yv, s),
                acertos_top10=int(yv[ordem[:k]].sum()), acertos_top50=int(yv[ordem[:50]].sum()))


def avaliar(notas, cortes=CORTES, coluna="cancelou_90d"):
    linhas = [dict(corte=c, **_metricas_corte(notas[c], verdade(c, coluna))) for c in cortes]
    t = pd.DataFrame(linhas)
    return dict(auc=t.auc.mean(), ap=t.ap.mean(), acertos_top10=int(t.acertos_top10.sum()), positivos=int(t.positivos.sum()),
                recall_top10=t.acertos_top10.sum() / t.positivos.sum(), acertos_top50=int(t.acertos_top50.sum()))


def resumo(nome, notas):
    lin = {"config": nome}
    for rot, cortes in (("dev", DESENVOLVIMENTO), ("conf", CONFIRMACAO), ("tudo", CORTES)):
        m = avaliar(notas, cortes)
        lin.update({f"{rot}_recall10": m["recall_top10"], f"{rot}_acertos10": m["acertos_top10"],
                    f"{rot}_auc": m["auc"], f"{rot}_ap": m["ap"], f"{rot}_top50": m["acertos_top50"]})
    q = avaliar(notas, CORTES, "cancelou_90d_qualquer_motivo")
    lin.update({"qq_recall10": q["recall_top10"], "qq_auc": q["auc"]})
    return lin


def bootstrap(notas_a, notas_b, cortes=DESENVOLVIMENTO, n=2000, coluna="cancelou_90d", semente=0):
    """Diferença de acertos no top 10% (b - a), com IC95% por bootstrap de clientes. Também devolve P(b > a)."""
    rng = np.random.default_rng(semente)
    df = carregar()
    clientes = np.array(sorted(df[df[DATA].isin(cortes)][ID].unique()))
    pos = {c: i for i, c in enumerate(clientes)}
    dados = []
    for c in cortes:
        y = verdade(c, coluna)
        a = notas_a[c].reindex(y.index).fillna(-1e9).to_numpy()
        b = notas_b[c].reindex(y.index).fillna(-1e9).to_numpy()
        dados.append((np.array([pos[i] for i in y.index]), y.to_numpy(), a, b))
    difs = np.empty(n)
    for it in range(n):
        cont = np.bincount(rng.integers(0, len(clientes), len(clientes)), minlength=len(clientes))
        total = 0
        for idx, y, a, b in dados:
            w = cont[idx]
            m = w > 0
            rep = np.repeat(np.arange(m.sum()), w[m])
            yy, aa, bb = y[m][rep], a[m][rep], b[m][rep]
            k = int(len(yy) * FRAC)
            total += yy[np.argsort(-bb, kind="stable")[:k]].sum() - yy[np.argsort(-aa, kind="stable")[:k]].sum()
        difs[it] = total
    base = sum(_metricas_corte(notas_b[c], verdade(c, coluna))["acertos_top10"] - _metricas_corte(notas_a[c], verdade(c, coluna))["acertos_top10"] for c in cortes)
    return dict(diferenca=int(base), ic_inf=float(np.percentile(difs, 2.5)), ic_sup=float(np.percentile(difs, 97.5)),
                p_melhor=float((difs > 0).mean()), p_pior=float((difs < 0).mean()))


def combinar(lista_notas, pesos=None, metodo="rank"):
    """Ensemble pós-treino: média de ranks (padrão) ou de notas padronizadas, corte a corte."""
    pesos = pesos or [1] * len(lista_notas)
    saida = {}
    for c in lista_notas[0]:
        partes = []
        for notas, w in zip(lista_notas, pesos):
            s = notas[c]
            partes.append(w * (s.rank(pct=True) if metodo == "rank" else (s - s.mean()) / (s.std() or 1)))
        saida[c] = sum(partes) / sum(pesos)
    return saida


if __name__ == "__main__":
    from scripts.modelos_candidatos import gbm_v5
    ref = Exp("v5_referencia", variaveis_v5(), gbm_v5)
    n = rodar(ref)
    print(pd.DataFrame([resumo(ref.nome, n)]).T)
