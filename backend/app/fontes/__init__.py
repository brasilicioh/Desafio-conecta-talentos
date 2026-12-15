"""Fontes de dados da API.

As rotas só conversam com `obter_fonte()`, que devolve um objeto com a interface `FonteDados` (base.py).
Trocar a origem dos dados (arquivos locais -> APIs reais) não muda nenhuma rota.
"""
from functools import lru_cache

from ..config import FONTE_DADOS
from .base import FonteDados


@lru_cache
def obter_fonte() -> FonteDados:
    if FONTE_DADOS == "local":
        from .local import FonteLocal
        return FonteLocal()
    if FONTE_DADOS == "integracoes":
        from .integracoes import FonteIntegracoes
        return FonteIntegracoes()
    raise ValueError(f"FONTE_DADOS desconhecida: {FONTE_DADOS!r} (use 'local' ou 'integracoes')")
