"""Fonte "local": lê os JSON de app/data (gerados por scripts/importar_dados.py).

Os arquivos são lidos uma vez por processo (na Vercel, uma vez por cold start, ~0,2 s).
"""
import json
from functools import cached_property

from ..config import DATA_DIR


def _ler(nome):
    return json.loads((DATA_DIR / nome).read_text(encoding="utf-8"))


class FonteLocal:
    @cached_property
    def _risco(self):
        return _ler("risco.json")

    @cached_property
    def _clientes(self):
        return {c["id"]: c for c in _ler("clientes.json")}

    @cached_property
    def _historico(self):
        return _ler("historico.json")

    @cached_property
    def _eventos(self):
        return _ler("eventos.json")

    @cached_property
    def _risco_anterior(self):
        caminho = DATA_DIR / "risco_anterior.json"
        return json.loads(caminho.read_text(encoding="utf-8")) if caminho.exists() else None

    def meta(self):
        return self._risco["meta"]

    def riscos(self):
        return self._risco["clientes"]

    def clientes(self):
        return self._clientes

    def historico(self, cliente_id):
        series = self._historico["clientes"].get(str(cliente_id))
        return None if series is None else (self._historico["meses"], series)

    def eventos(self, cliente_id):
        return self._eventos.get(str(cliente_id))

    def riscos_anteriores(self):
        return None if self._risco_anterior is None else self._risco_anterior["clientes"]
