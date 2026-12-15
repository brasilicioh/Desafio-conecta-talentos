from collections.abc import Mapping
from datetime import datetime, timezone

import httpx

from ..config import ZABBIX_TOKEN, ZABBIX_URL
from . import ErroIntegracao


class ZabbixClient:
    def __init__(
        self,
        url: str | None = None,
        token: str | None = None,
        client: httpx.Client | None = None,
    ):
        self.url = url or ZABBIX_URL
        self.token = token or ZABBIX_TOKEN
        if not self.url or not self.token:
            raise ValueError("Configure ZABBIX_URL e ZABBIX_TOKEN.")
        self._client = client or httpx.Client(timeout=30)

    def listar_eventos(self, inicio: int, fim: int, tamanho_pagina: int = 1000) -> list[dict]:
        """Paginação por janelas de tempo; event.get não oferece cursor/offset."""
        resultado: dict[str, dict] = {}
        self._buscar_janela(inicio, fim, tamanho_pagina, resultado)
        return list(resultado.values())

    def _buscar_janela(self, inicio: int, fim: int, limite: int, resultado: dict[str, dict]):
        try:
            resposta = self._client.post(
                self.url,
                headers={"Authorization": f"Bearer {self.token}"},
                json={
                    "jsonrpc": "2.0",
                    "method": "event.get",
                    "params": {
                        "output": [
                            "eventid", "source", "object", "objectid", "clock", "value",
                            "acknowledged", "ns", "name", "severity", "r_eventid",
                        ],
                        "selectTags": "extend",
                        "selectHosts": ["hostid", "name"],
                        "time_from": inicio,
                        "time_till": fim,
                        "sortfield": ["clock", "eventid"],
                        "sortorder": "ASC",
                        "limit": limite,
                    },
                    "id": 1,
                },
            )
            resposta.raise_for_status()
            payload = resposta.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise ErroIntegracao("Falha na chamada Zabbix event.get.") from exc
        if not isinstance(payload, dict) or payload.get("error"):
            detalhe = payload.get("error", "resposta inválida") if isinstance(payload, dict) else "resposta inválida"
            raise ErroIntegracao(f"Zabbix event.get: {detalhe}")
        eventos = payload.get("result")
        if not isinstance(eventos, list):
            raise ErroIntegracao("Zabbix event.get não retornou uma lista em result.")
        if len(eventos) < limite:
            resultado.update((str(evento["eventid"]), evento) for evento in eventos)
            return
        if inicio >= fim:
            raise ErroIntegracao("Zabbix excedeu o limite de eventos no menor intervalo paginável.")
        meio = (inicio + fim) // 2
        self._buscar_janela(inicio, meio, limite, resultado)
        self._buscar_janela(meio + 1, fim, limite, resultado)


def converter_eventos(
    resposta: list[dict] | Mapping,
    cliente_por_etiqueta: Mapping[str, int],
) -> dict[str, dict[str, list[dict]]]:
    """Converte eventos Zabbix em quedas agrupadas pelo cliente Bitrix."""
    eventos = resposta.get("result", []) if isinstance(resposta, Mapping) else resposta
    saida: dict[str, dict[str, list[dict]]] = {}
    recuperacoes = {
        str(evento["eventid"]): int(evento["clock"])
        for evento in eventos if str(evento.get("value")) == "0"
    }
    for evento in eventos:
        if str(evento.get("value")) != "1":
            continue
        tags = evento.get("tags", [])
        etiqueta = evento.get("tag_CODIGO_INTEGRACAO_PONTO_ACESSO")
        if etiqueta is None:
            etiqueta = next(
                (tag.get("value") for tag in tags if tag.get("tag") == "CODIGO_INTEGRACAO_PONTO_ACESSO"),
                None,
            )
        cliente_id = cliente_por_etiqueta.get(str(etiqueta)) if etiqueta is not None else None
        if cliente_id is None:
            continue
        inicio = int(evento["clock"])
        fim = recuperacoes.get(str(evento.get("r_eventid")))
        hosts = evento.get("hosts") or []
        nome_host = hosts[0].get("name") if hosts else None
        saida.setdefault(str(cliente_id), {
            "chamados": [],
            "quedas": [],
            "titulos": [],
            "pedidos_cancelamento": [],
        })["quedas"].append({
            "inicio": datetime.fromtimestamp(inicio, timezone.utc).isoformat(timespec="seconds"),
            "fim": datetime.fromtimestamp(fim, timezone.utc).isoformat(timespec="seconds") if fim else None,
            "tipo": evento.get("name"),
            "severidade": int(evento.get("severity", 0)),
            "duracao_min": round((fim - inicio) / 60) if fim else None,
            "ponto": evento.get("host_name", nome_host or evento.get("host")),
        })
    return saida
