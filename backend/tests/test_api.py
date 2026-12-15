from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_e_meta():
    assert client.get("/api/health").json() == {"status": "ok"}
    m = client.get("/api/meta").json()
    assert m["fonte_dados"] == "local" and m["horizonte_dias"] == 90


def test_resumo():
    r = client.get("/api/resumo").json()
    assert r["total_clientes"] == sum(r["por_nivel"].values()) > 0
    assert sum(g["clientes"] for g in r["por_motivo"]) == r["por_nivel"]["alto"] + r["por_nivel"]["crítico"]


def test_lista_filtros_e_ordem():
    lista = client.get("/api/clientes", params={"nivel": ["crítico", "alto"], "limite": 500}).json()
    assert lista["total"] == len(lista["itens"]) and all(c["nivel"] in ("crítico", "alto") for c in lista["itens"])
    scores = [c["score"] for c in lista["itens"]]
    assert scores == sorted(scores, reverse=True)
    por_perda = client.get("/api/clientes", params={"ordenar": "perda_esperada", "limite": 5}).json()["itens"]
    assert por_perda[0]["perda_esperada_anual"] >= por_perda[-1]["perda_esperada_anual"]
    motivo = lista["itens"][0]["motivo"]
    assert all(c["motivo"] == motivo for c in client.get("/api/clientes", params={"motivo": motivo}).json()["itens"])


def test_detalhe_historico_eventos():
    cid = client.get("/api/clientes", params={"limite": 1}).json()["itens"][0]["id"]
    d = client.get(f"/api/clientes/{cid}").json()
    assert d["id"] == cid and d["acao_sugerida"] and d["time_responsavel"]
    h = client.get(f"/api/clientes/{cid}/historico").json()
    assert len(h["meses"]) == 24 and "quedas" in h["meses"][0]
    e = client.get(f"/api/clientes/{cid}/eventos").json()
    assert set(e) >= {"chamados", "quedas", "titulos", "pedidos_cancelamento"}


def test_404():
    assert client.get("/api/clientes/999999").status_code == 404
    assert client.get("/api/clientes/999999/historico").status_code == 404


def test_cors_por_regex(monkeypatch):
    import importlib
    import app.config as cfg
    import app.main as main
    monkeypatch.setenv("ALLOWED_ORIGIN_REGEX", r"https://.*\.vercel\.app")
    importlib.reload(cfg)
    importlib.reload(main)
    c = TestClient(main.app)
    r = c.get("/api/health", headers={"Origin": "https://meu-front-abc123.vercel.app"})
    assert r.headers.get("access-control-allow-origin") == "https://meu-front-abc123.vercel.app"
    r = c.get("/api/health", headers={"Origin": "https://site-qualquer.com"})
    assert "access-control-allow-origin" not in r.headers
    r = c.options(
        "/api/clientes/1002/tratativas",
        headers={
            "Origin": "https://meu-front-abc123.vercel.app",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type,x-api-key",
        },
    )
    assert r.status_code == 200 and "POST" in r.headers["access-control-allow-methods"]
    monkeypatch.delenv("ALLOWED_ORIGIN_REGEX")
    importlib.reload(cfg)
    importlib.reload(main)


def test_raiz_redireciona_para_docs():
    r = client.get("/", follow_redirects=False)
    assert r.status_code in (302, 307) and r.headers["location"] == "/api/docs"
