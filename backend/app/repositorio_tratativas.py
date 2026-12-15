"""Repositório efêmero de tratativas; substituível por Redis ou Postgres."""
from threading import Lock
from typing import Protocol


class RepositorioTratativas(Protocol):
    def criar(self, tratativa: dict) -> dict: ...

    def por_cliente(self, cliente_id: int) -> list[dict]: ...

    def listar(self, status: str | None = None) -> list[dict]: ...


class RepositorioTratativasMemoria:
    def __init__(self):
        self._itens: list[dict] = []
        self._lock = Lock()

    def criar(self, tratativa: dict) -> dict:
        with self._lock:
            self._itens.append(tratativa)
        return tratativa

    def por_cliente(self, cliente_id: int) -> list[dict]:
        with self._lock:
            return [item.copy() for item in self._itens if item["cliente_id"] == cliente_id]

    def listar(self, status: str | None = None) -> list[dict]:
        with self._lock:
            itens = self._itens.copy()
        if status:
            itens = [item for item in itens if item["status"] == status]
        return itens


repositorio_tratativas: RepositorioTratativas = RepositorioTratativasMemoria()
