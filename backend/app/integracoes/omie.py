from collections.abc import Mapping
from datetime import date, datetime

import httpx

from ..config import OMIE_APP_KEY, OMIE_APP_SECRET
from . import ErroIntegracao

OMIE_CONTAS_RECEBER_URL = "https://app.omie.com.br/api/v1/financas/contareceber/"


class OmieClient:
    def __init__(
        self,
        app_key: str | None = None,
        app_secret: str | None = None,
        client: httpx.Client | None = None,
    ):
        self.app_key = app_key or OMIE_APP_KEY
        self.app_secret = app_secret or OMIE_APP_SECRET
        if not self.app_key or not self.app_secret:
            raise ValueError("Configure OMIE_APP_KEY e OMIE_APP_SECRET.")
        self._client = client or httpx.Client(timeout=20)

    def listar_contas_receber(self, tamanho_pagina: int = 500) -> list[dict]:
        contas = []
        pagina = 1
        while True:
            try:
                response = self._client.post(OMIE_CONTAS_RECEBER_URL, json={
                    "call": "ListarContasReceber",
                    "app_key": self.app_key,
                    "app_secret": self.app_secret,
                    "param": [{"pagina": pagina, "registros_por_pagina": tamanho_pagina}],
                })
                response.raise_for_status()
                payload = response.json()
            except (httpx.HTTPError, ValueError) as exc:
                raise ErroIntegracao("Falha na chamada Omie ListarContasReceber.") from exc
            if not isinstance(payload, dict) or payload.get("faultstring") or payload.get("error"):
                message = payload.get("faultstring", payload.get("error", "resposta inválida")) if isinstance(payload, dict) else "resposta inválida"
                raise ErroIntegracao(f"Omie ListarContasReceber: {message}")
            itens = payload.get("conta_receber_cadastro")
            if not isinstance(itens, list):
                raise ErroIntegracao("Omie não retornou a lista conta_receber_cadastro.")
            contas.extend(itens)
            total = int(payload.get("total_de_paginas", pagina))
            if pagina >= total:
                break
            pagina += 1
        return contas


def converter_contas(
    resposta: list[dict] | Mapping,
    cliente_por_codigo: Mapping[int | str, int],
    data_referencia: str | None = None,
) -> dict[str, dict[str, list[dict]]]:
    """Converte títulos Omie para o formato de eventos internos, agrupados pelo ID Bitrix."""
    registros = resposta.get("conta_receber_cadastro", []) if isinstance(resposta, Mapping) else resposta
    referencia = date.fromisoformat(data_referencia) if data_referencia else None
    saida: dict[str, dict[str, list[dict]]] = {}
    for conta in registros:
        codigo = conta.get("codigo_cliente_fornecedor")
        cliente_id = cliente_por_codigo.get(codigo)
        if cliente_id is None and codigo is not None:
            cliente_id = cliente_por_codigo.get(str(codigo))
        if cliente_id is None:
            continue
        vencimento = conta.get("data_vencimento")
        pago_em = conta.get("data_pagamento") or None
        dias_atraso = 0
        fim = pago_em or (referencia.isoformat() if referencia else None)
        if vencimento and fim:
            dias_atraso = max((_parse_data(fim) - _parse_data(vencimento)).days, 0)
        item = {
            "vencimento": _data_iso(vencimento),
            "valor": float(conta.get("valor_documento", 0)),
            "status": conta.get("status_titulo"),
            "pago_em": _data_iso(pago_em),
            "dias_atraso": dias_atraso,
        }
        saida.setdefault(str(cliente_id), {
            "chamados": [],
            "quedas": [],
            "titulos": [],
            "pedidos_cancelamento": [],
        })["titulos"].append(item)
    return saida


def _data_iso(valor: str | None) -> str | None:
    if not valor or valor in ("0000-00-00", "00/00/0000"):
        return None
    return _parse_data(valor).isoformat()


def _parse_data(valor: str) -> date:
    if "-" in valor:
        return date.fromisoformat(valor)
    return datetime.strptime(valor, "%d/%m/%Y").date()
