from fastapi import APIRouter

from .. import servico
from ..config import FONTE_DADOS
from ..fontes import obter_fonte
from ..schemas import Meta, Resumo

router = APIRouter(tags=["painel"])
VERSAO_API = "0.2.0"


@router.get("/resumo", response_model=Resumo, summary="Números do painel: níveis, receita em risco, motivos, times")
def resumo():
    return servico.resumo()


@router.get("/meta", response_model=Meta, summary="Data de referência, fonte e versão")
def meta():
    m = obter_fonte().meta()
    return Meta(data_referencia=m["data_referencia"], horizonte_dias=m.get("horizonte_dias", 90),
                importado_em=m.get("importado_em"), fonte_dados=FONTE_DADOS, versao_api=VERSAO_API)
