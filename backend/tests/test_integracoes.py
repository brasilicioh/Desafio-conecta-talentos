import json
from pathlib import Path

import httpx

from app.integracoes.bitrix24 import Bitrix24Client, converter_empresas
from app.integracoes.omie import OmieClient, converter_contas
from app.integracoes.zabbix import ZabbixClient, converter_eventos

FIXTURES = Path(__file__).parent / "fixtures"


def fixture(nome):
    return json.loads((FIXTURES / nome).read_text(encoding="utf-8"))


def test_bitrix_paginated_call_and_pure_conversion():
    paginas = [fixture("bitrix_company_page1.json"), fixture("bitrix_company_page2.json")]
    inicios = []

    def responder(request):
        body = json.loads(request.content)
        inicios.append(body["start"])
        return httpx.Response(200, json=paginas[len(inicios) - 1])

    with httpx.Client(transport=httpx.MockTransport(responder)) as http:
        registros = Bitrix24Client("https://portal.example/webhook/", http).listar_empresas()
    convertidos = converter_empresas(registros)
    assert inicios == [0, 1]
    assert convertidos[0]["id"] == 1002
    assert convertidos[0]["municipio"] == "Mossoró"
    com_campo_customizado = converter_empresas(
        [{"ID": "1002", "UF_CRM_IBGE": "2408003"}],
        campo_codigo_ibge="UF_CRM_IBGE",
    )
    assert com_campo_customizado[0]["municipio_codigo_ibge"] == 2408003


def test_omie_paginated_call_and_pure_conversion():
    paginas = [fixture("omie_receivables_page1.json"), fixture("omie_receivables_page2.json")]
    numeros_pagina = []

    def responder(request):
        body = json.loads(request.content)
        numeros_pagina.append(body["param"][0]["pagina"])
        return httpx.Response(200, json=paginas[len(numeros_pagina) - 1])

    with httpx.Client(transport=httpx.MockTransport(responder)) as http:
        registros = OmieClient("app-key", "app-secret", http).listar_contas_receber()
    convertidos = converter_contas(registros, {4560503034: 1002}, data_referencia="2024-12-31")
    assert numeros_pagina == [1, 2]
    assert set(convertidos["1002"]) == {"chamados", "quedas", "titulos", "pedidos_cancelamento"}
    assert convertidos["1002"]["titulos"][0]["dias_atraso"] == 9
    assert convertidos["1002"]["titulos"][1]["dias_atraso"] == 21


def test_zabbix_event_get_and_pure_conversion():
    fixture_json = fixture("zabbix_event_get.json")
    chamadas = []

    def responder(request):
        chamadas.append(json.loads(request.content))
        return httpx.Response(200, json=fixture_json)

    with httpx.Client(transport=httpx.MockTransport(responder)) as http:
        registros = ZabbixClient("https://zabbix.example/api_jsonrpc.php", "token", http).listar_eventos(100, 200)
    convertidos = converter_eventos(registros, {"MEAGA8BS": 1002})
    queda = convertidos["1002"]["quedas"][0]
    assert len(chamadas) == 1
    assert chamadas[0]["method"] == "event.get"
    assert chamadas[0]["params"]["selectHosts"] == ["hostid", "name"]
    assert queda["severidade"] == 4
    assert set(convertidos["1002"]) == {"chamados", "quedas", "titulos", "pedidos_cancelamento"}
    assert queda["duracao_min"] == 10
    assert queda["fim"] is not None


def test_zabbix_divide_janelas_quando_atinge_limite_da_pagina():
    eventos = [
        {"eventid": "1", "clock": "100", "value": "1"},
        {"eventid": "2", "clock": "101", "value": "1"},
        {"eventid": "3", "clock": "102", "value": "1"},
    ]
    janelas = []

    def responder(request):
        params = json.loads(request.content)["params"]
        janelas.append((params["time_from"], params["time_till"]))
        filtrados = [
            evento for evento in eventos
            if params["time_from"] <= int(evento["clock"]) <= params["time_till"]
        ]
        return httpx.Response(200, json={"result": filtrados[:params["limit"]]})

    with httpx.Client(transport=httpx.MockTransport(responder)) as http:
        resultado = ZabbixClient("https://zabbix.example/api_jsonrpc.php", "token", http).listar_eventos(
            100, 103, tamanho_pagina=2
        )
    assert {evento["eventid"] for evento in resultado} == {"1", "2", "3"}
    assert len(janelas) > 1
