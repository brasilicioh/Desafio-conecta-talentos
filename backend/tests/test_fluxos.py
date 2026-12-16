import json
import csv
import io

from fastapi.testclient import TestClient

from app.main import app
from app.repositorio_tratativas import RepositorioTratativasMemoria

client = TestClient(app)


def test_modelo_times_mapa_e_csv():
    modelo = client.get("/api/modelo")
    assert modelo.status_code == 200
    data = modelo.json()
    assert data["horizonte_dias"] == 90
    assert [linha["versao"] for linha in data["comparacao"]] == ["v4", "v5", "v6"]
    assert data["importancia_por_familia"] and data["exemplo_backtest"]

    filas = client.get("/api/times", params={"limite_por_time": 2}).json()
    assert filas and all(len(time["fila"]) <= 2 for time in filas)
    assert all(time["clientes"] >= len(time["fila"]) for time in filas)

    mapa = client.get("/api/mapa").json()
    assert mapa["fonte_codigo_ibge"] == "Bitrix24: Código IBGE Município"
    assert mapa["itens"] and all(
        item["clientes_em_risco"] > 0 and item["codigo_ibge"] for item in mapa["itens"]
    )

    filtro = {"nivel": "crítico", "ordenar": "perda_esperada"}
    esperado = client.get("/api/clientes", params=filtro).json()["itens"]
    resposta = client.get("/api/clientes.csv", params=filtro)
    exportados = list(csv.DictReader(io.StringIO(resposta.text.lstrip("\ufeff"))))
    assert resposta.status_code == 200
    assert len(exportados) == len(esperado)
    assert int(exportados[0]["id"]) == esperado[0]["id"]


def test_tratativas_requerem_chave_e_sao_identificadas_como_efemeras(monkeypatch):
    import app.routers.fluxos as fluxos
    import app.seguranca as seguranca

    monkeypatch.setattr(fluxos, "repositorio_tratativas", RepositorioTratativasMemoria())
    monkeypatch.setattr(seguranca, "WRITE_API_KEY", "demo-secret")
    cliente_id = client.get("/api/clientes", params={"limite": 1}).json()["itens"][0]["id"]
    corpo = {
        "acao": "Ligar para o cliente",
        "responsavel": "Comercial",
        "status": "aberta",
        "observacao": "Contato inicial",
    }

    assert client.post(f"/api/clientes/{cliente_id}/tratativas", json=corpo).status_code == 401
    criada = client.post(
        f"/api/clientes/{cliente_id}/tratativas",
        json=corpo,
        headers={"X-API-Key": "demo-secret"},
    )
    assert criada.status_code == 201
    assert criada.json()["persistente"] is False
    assert client.get(f"/api/clientes/{cliente_id}/tratativas").json()["itens"][0]["acao"] == corpo["acao"]
    assert client.get("/api/tratativas", params={"status": "aberta"}).json()["persistente"] is False
    assert client.post(
        f"/api/clientes/{cliente_id}/tarefa-bitrix",
        headers={"X-API-Key": "demo-secret"},
    ).json()["enviado"] is False


def test_rotas_de_escrita_ficam_indisponiveis_sem_chave_configurada(monkeypatch):
    import app.seguranca as seguranca

    monkeypatch.setattr(seguranca, "WRITE_API_KEY", None)
    cliente_id = client.get("/api/clientes", params={"limite": 1}).json()["itens"][0]["id"]
    resposta = client.post(
        f"/api/clientes/{cliente_id}/tratativas",
        json={"acao": "Contato", "responsavel": "Comercial", "status": "aberta"},
        headers={"X-API-Key": "qualquer-valor"},
    )
    assert resposta.status_code == 503


def test_alertas_explicitam_quando_a_previsao_anterior_nao_foi_importada():
    resposta = client.get("/api/alertas")
    assert resposta.status_code == 503
    assert "--previsoes-anteriores" in resposta.json()["detail"]


def test_alertas_identificam_a_subida_de_nivel_e_novos_criticos(monkeypatch):
    import app.servico as servico

    class Fonte:
        def riscos_anteriores(self):
            return [
                {"cliente_id": 1, "nivel": "médio", "motivo": "Atendimento", "score": 40},
                {"cliente_id": 2, "nivel": "alto", "motivo": "Contrato", "score": 75},
            ]

    clientes = (
        {
            "id": 1, "nome": "Cliente 1", "nivel": "alto", "motivo": "Financeiro",
            "score": 80, "time_responsavel": "Comercial",
        },
        {
            "id": 2, "nome": "Cliente 2", "nivel": "crítico", "motivo": "Contrato",
            "score": 95, "time_responsavel": "Suporte",
        },
        {
            "id": 3, "nome": "Cliente 3", "nivel": "crítico", "motivo": "Rede",
            "score": 90, "time_responsavel": "NOC",
        },
    )
    monkeypatch.setattr(servico, "obter_fonte", lambda: Fonte())
    monkeypatch.setattr(servico, "clientes_pontuados", lambda: clientes)
    alteracoes = servico.alertas()
    por_id = {item["cliente_id"]: item["alertas"] for item in alteracoes}
    assert por_id[1] == ["entrou_em_risco", "subiu_de_nivel", "trocou_motivo"]
    assert por_id[2] == ["subiu_de_nivel", "novo_critico"]
    assert por_id[3] == ["entrou_em_risco", "novo_critico"]


def test_busca_por_id_e_fila_por_receita():
    r = client.get("/api/clientes", params={"busca": "1282", "nivel": ["crítico", "alto", "médio", "baixo"]}).json()
    assert [c["id"] for c in r["itens"]] == [1282]
    for time in client.get("/api/times", params={"limite_por_time": 100}).json():
        receitas = [c["receita_mensal"] for c in time["fila"]]
        assert receitas == sorted(receitas, reverse=True)


def test_repositorio_redis_rest():
    import httpx
    from app.repositorio_tratativas import RepositorioTratativasRedis

    lista = []

    def responder(request):
        assert request.headers["Authorization"] == "Bearer segredo"
        cmd = json.loads(request.content)
        if cmd[0] == "RPUSH":
            lista.append(cmd[2])
            return httpx.Response(200, json={"result": len(lista)})
        if cmd[0] == "LRANGE":
            return httpx.Response(200, json={"result": list(lista)})
        if cmd[0] == "LSET":
            lista[cmd[2]] = cmd[3]
            return httpx.Response(200, json={"result": "OK"})
        if cmd[0] == "LREM":
            if cmd[3] in lista:
                lista.remove(cmd[3])
                return httpx.Response(200, json={"result": 1})
            return httpx.Response(200, json={"result": 0})
        return httpx.Response(400, json={"error": "comando"})

    repo = RepositorioTratativasRedis("https://exemplo.upstash.io/", "segredo",
                                     cliente=httpx.Client(transport=httpx.MockTransport(responder)))
    repo.criar({"id": "a", "cliente_id": 1282, "status": "aberta", "acao": "Ligar"})
    repo.criar({"id": "b", "cliente_id": 4706, "status": "concluída", "acao": "Visita"})
    assert repo.persistente is True
    assert [t["id"] for t in repo.por_cliente(1282)] == ["a"]
    assert [t["id"] for t in repo.listar("concluída")] == ["b"]
    assert repo.atualizar("a", {"status": "concluída"})["status"] == "concluída"
    assert [t["id"] for t in repo.listar("concluída")] == ["a", "b"]
    assert repo.remover("b") is True and repo.remover("b") is False
    assert repo.atualizar("zzz", {"status": "aberta"}) is None
    assert [t["id"] for t in repo.listar()] == ["a"]


def test_editar_e_apagar_tratativa(monkeypatch):
    import app.routers.fluxos as fluxos
    import app.seguranca as seguranca

    monkeypatch.setattr(fluxos, "repositorio_tratativas", RepositorioTratativasMemoria())
    monkeypatch.setattr(seguranca, "WRITE_API_KEY", "demo-secret")
    chave = {"X-API-Key": "demo-secret"}
    corpo = {"acao": "Ligar", "responsavel": "Suporte", "status": "aberta", "observacao": ""}
    tid = client.post("/api/clientes/1282/tratativas", json=corpo, headers=chave).json()["tratativa"]["id"]

    assert client.put(f"/api/tratativas/{tid}", json={**corpo, "status": "concluída"}).status_code == 401
    editada = client.put(f"/api/tratativas/{tid}", json={**corpo, "status": "concluída"}, headers=chave)
    assert editada.status_code == 200 and editada.json()["tratativa"]["status"] == "concluída"
    assert editada.json()["tratativa"]["cliente_id"] == 1282 and "atualizada_em" in editada.json()["tratativa"]
    assert client.delete(f"/api/tratativas/{tid}").status_code == 401
    assert client.delete(f"/api/tratativas/{tid}", headers=chave).status_code == 204
    assert client.delete(f"/api/tratativas/{tid}", headers=chave).status_code == 404
    assert client.put(f"/api/tratativas/{tid}", json=corpo, headers=chave).status_code == 404
    assert client.get("/api/clientes/1282/tratativas").json()["itens"] == []


def test_cors_libera_put_e_delete(monkeypatch):
    r = client.options("/api/tratativas/x", headers={
        "Origin": "http://localhost:5173", "Access-Control-Request-Method": "DELETE",
        "Access-Control-Request-Headers": "x-api-key"})
    assert r.status_code == 200 and "DELETE" in r.headers.get("access-control-allow-methods", "")
