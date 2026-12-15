import secrets

from fastapi import Header, HTTPException

from .config import WRITE_API_KEY


def exigir_chave_api(x_api_key: str | None = Header(default=None, alias="X-API-Key")):
    if not WRITE_API_KEY:
        raise HTTPException(503, "Rotas de escrita indisponíveis: WRITE_API_KEY não configurada.")
    if x_api_key is None or not secrets.compare_digest(x_api_key, WRITE_API_KEY):
        raise HTTPException(401, "X-API-Key ausente ou inválida.")
