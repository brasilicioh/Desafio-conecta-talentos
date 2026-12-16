"""Onde as tratativas ficam guardadas.

- Com um Redis configurado (variáveis do Upstash/Vercel KV, ver README), as tratativas ficam num banco de verdade:
  sobrevivem a recargas e são as mesmas para todos os navegadores.
- Sem Redis, ficam na memória do processo. Na Vercel isso é frágil: cada instância da função tem a sua memória e
  ela é descartada depois de um tempo parado. Serve para testes e para rodar local.
"""
import json
import os
from threading import Lock
from typing import Protocol

import httpx


class RepositorioTratativas(Protocol):
    persistente: bool

    def criar(self, tratativa: dict) -> dict: ...

    def por_cliente(self, cliente_id: int) -> list[dict]: ...

    def listar(self, status: str | None = None) -> list[dict]: ...


class RepositorioTratativasMemoria:
    persistente = False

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


class RepositorioTratativasRedis:
    """Redis pela API REST do Upstash (a mesma da integração "Upstash for Redis"/Vercel KV). Uma lista JSON por chave."""

    persistente = True
    CHAVE = "canudo:tratativas"

    def __init__(self, url: str, token: str, cliente: httpx.Client | None = None):
        self._url = url.rstrip("/")
        self._cliente = cliente or httpx.Client(timeout=5.0)
        self._headers = {"Authorization": f"Bearer {token}"}

    def _comando(self, *args):
        resposta = self._cliente.post(self._url, headers=self._headers, json=list(args))
        resposta.raise_for_status()
        return resposta.json()["result"]

    def criar(self, tratativa: dict) -> dict:
        self._comando("RPUSH", self.CHAVE, json.dumps(tratativa, ensure_ascii=False))
        return tratativa

    def listar(self, status: str | None = None) -> list[dict]:
        itens = [json.loads(item) for item in (self._comando("LRANGE", self.CHAVE, 0, -1) or [])]
        if status:
            itens = [item for item in itens if item["status"] == status]
        return itens

    def por_cliente(self, cliente_id: int) -> list[dict]:
        return [item for item in self.listar() if item["cliente_id"] == cliente_id]


def criar_repositorio() -> RepositorioTratativas:
    url = os.getenv("KV_REST_API_URL") or os.getenv("UPSTASH_REDIS_REST_URL")
    token = os.getenv("KV_REST_API_TOKEN") or os.getenv("UPSTASH_REDIS_REST_TOKEN")
    if url and token:
        return RepositorioTratativasRedis(url, token)
    return RepositorioTratativasMemoria()


repositorio_tratativas: RepositorioTratativas = criar_repositorio()
