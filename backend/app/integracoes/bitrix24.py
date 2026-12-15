from collections.abc import Mapping

import httpx

from ..config import BITRIX_WEBHOOK_URL
from . import ErroIntegracao


class Bitrix24Client:
    def __init__(
        self,
        webhook_url: str | None = None,
        client: httpx.Client | None = None,
        campos_empresa: list[str] | None = None,
    ):
        self.webhook_url = (webhook_url or BITRIX_WEBHOOK_URL or "").rstrip("/") + "/"
        if not self.webhook_url or self.webhook_url == "/":
            raise ValueError("Configure BITRIX_WEBHOOK_URL.")
        self._client = client or httpx.Client(timeout=20)
        self.campos_empresa = [
            "ID", "TITLE", "COMPANY_TYPE", "ADDRESS_CITY", "ADDRESS_REGION", *(campos_empresa or [])
        ]

    def _post(self, method: str, params: dict) -> dict:
        try:
            response = self._client.post(f"{self.webhook_url}{method}.json", json=params)
            response.raise_for_status()
            payload = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise ErroIntegracao(f"Falha na chamada Bitrix24 {method}.") from exc
        if not isinstance(payload, dict) or payload.get("error"):
            message = payload.get("error_description", payload.get("error", "resposta inválida")) if isinstance(payload, dict) else "resposta inválida"
            raise ErroIntegracao(f"Bitrix24 {method}: {message}")
        return payload

    def listar_empresas(self) -> list[dict]:
        empresas = []
        inicio = 0
        while True:
            payload = self._post("crm.company.list", {
                "start": inicio,
                "select": self.campos_empresa,
            })
            resultado = payload.get("result")
            if not isinstance(resultado, list):
                raise ErroIntegracao("Bitrix24 crm.company.list não retornou uma lista em result.")
            empresas.extend(resultado)
            proximo = payload.get("next")
            if proximo is None:
                break
            proximo = int(proximo)
            if proximo <= inicio:
                raise ErroIntegracao("Bitrix24 retornou cursor de paginação inválido.")
            inicio = proximo
        return empresas


def converter_empresas(
    resposta: list[dict] | Mapping,
    campo_codigo_ibge: str = "Código IBGE Município",
) -> list[dict]:
    """Converte empresas Bitrix para o formato interno de app/data/clientes.json."""
    registros = resposta.get("result", []) if isinstance(resposta, Mapping) else resposta
    saida = []
    for empresa in registros:
        codigo_ibge = empresa.get(
            campo_codigo_ibge,
            empresa.get("Código IBGE Município", empresa.get("municipio_codigo_ibge")),
        )
        saida.append({
            "id": int(empresa.get("ID", empresa.get("id"))),
            "nome": empresa.get("TITLE", empresa.get("Nome da empresa", empresa.get("nome", ""))),
            "segmento": empresa.get("COMPANY_TYPE", empresa.get("Segmento da Empresa")),
            "area": empresa.get("Área de atuação Empresa", empresa.get("area")),
            "municipio": empresa.get("ADDRESS_CITY", empresa.get("Município", empresa.get("municipio"))),
            "uf": empresa.get("ADDRESS_REGION", empresa.get("UF", empresa.get("uf"))),
            "municipio_codigo_ibge": int(codigo_ibge) if codigo_ibge not in (None, "") else None,
            "empresa_grupo": empresa.get("Empresa do Contrato", empresa.get("empresa_grupo")),
            "cadastrado_por": None,
            "tipo_contrato": empresa.get("Tipo de contrato", empresa.get("tipo_contrato")),
            "sla_base": empresa.get("SLA Base", empresa.get("sla_base")),
            "prioridade_suporte": empresa.get("Ordem de Priorização (Suporte)", empresa.get("prioridade_suporte")),
            "status_contrato": empresa.get("Status do Contrato", empresa.get("status_contrato")),
            "pontos_ativos": int(empresa.get("pontos_ativos", 0)),
            "capacidade_pontos": int(empresa.get("Capacidade Máxima de Pontos", empresa.get("capacidade_pontos", 0)) or 0),
            "receita_mensal": float(empresa.get("receita_mensal", 0) or 0),
            "vigencia_fim": empresa.get("vigencia_fim"),
            "cliente_desde": empresa.get("DATE_CREATE", empresa.get("Criado em", empresa.get("cliente_desde"))),
        })
    return saida
