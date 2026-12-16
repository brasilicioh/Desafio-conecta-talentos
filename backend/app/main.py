from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse

from .config import ALLOWED_ORIGIN_REGEX, ALLOWED_ORIGINS
from .routers import clientes, fluxos, painel
from .routers.painel import VERSAO_API

app = FastAPI(
    title="Central Inteligente de Experiência do Cliente",
    description="Risco de cancelamento por cliente (Grupo Interjato). Dados fictícios. "
                "Previsões geradas pelo projeto ia/; dados operacionais do Bitrix24, Omie e Zabbix.",
    version=VERSAO_API,
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
)
app.add_middleware(CORSMiddleware, allow_origins=ALLOWED_ORIGINS, allow_origin_regex=ALLOWED_ORIGIN_REGEX,
                   allow_methods=["GET", "POST", "PUT", "DELETE"], allow_headers=["*"])


@app.get("/", include_in_schema=False)
def raiz():
    """Abrir a URL da API no navegador leva direto à documentação."""
    return RedirectResponse("/api/docs")


@app.get("/api/health", tags=["infra"])
def health():
    return {"status": "ok"}


app.include_router(painel.router, prefix="/api")
app.include_router(fluxos.router, prefix="/api")
app.include_router(clientes.router, prefix="/api")
