"""Interface que toda fonte de dados precisa cumprir.

Os dicionários seguem o formato de app/data/*.json (descrito em backend/README.md, seção "Dados").
"""
from typing import Protocol


class FonteDados(Protocol):
    def meta(self) -> dict:
        """Data de referência, horizonte do modelo e quando os dados foram importados."""

    def riscos(self) -> list[dict]:
        """Uma entrada por cliente pontuado pelo modelo (projeto ia/)."""

    def clientes(self) -> dict[int, dict]:
        """Cadastro por id (Bitrix24 CRM + pontos + faturamento)."""

    def historico(self, cliente_id: int) -> tuple[list[str], dict[str, list[float]]] | None:
        """(meses, {série: valores por mês}) ou None se o cliente não existir."""

    def eventos(self, cliente_id: int) -> dict | None:
        """Chamados, quedas, títulos e pedidos de cancelamento recentes do cliente."""

    def riscos_anteriores(self) -> dict | None:
        """Previsões de uma data de referência anterior, ou None se não foram importadas."""
