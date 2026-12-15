from fastapi import APIRouter, HTTPException, Query

from .. import servico
from ..schemas import Cliente, Eventos, Historico, Nivel, Ordenacao, PaginaClientes

router = APIRouter(prefix="/clientes", tags=["clientes"])


@router.get("", response_model=PaginaClientes, summary="Lista clientes pontuados, com filtros")
def listar(
    nivel: list[Nivel] | None = Query(None, description="Filtra por nível (pode repetir: ?nivel=crítico&nivel=alto)"),
    segmento: str | None = Query(None, description="B2B ou B2G"),
    motivo: str | None = Query(None, description="Qualidade da rede, Atendimento, Financeiro, Contrato..."),
    time: str | None = Query(None, description="Time responsável pela ação sugerida"),
    busca: str | None = Query(None, description="Trecho do nome ou do município"),
    ordenar: Ordenacao = "score",
    limite: int = Query(50, ge=1, le=1000),
    offset: int = Query(0, ge=0),
):
    itens = servico.filtrar(nivel, segmento, motivo, time, busca, ordenar)
    return PaginaClientes(total=len(itens), itens=itens[offset:offset + limite])


@router.get("/{cliente_id}", response_model=Cliente, summary="Detalhe do cliente: cadastro + risco")
def detalhe(cliente_id: int):
    c = servico.buscar(cliente_id)
    if not c:
        raise HTTPException(404, "Cliente não encontrado ou sem nota de risco")
    return c


@router.get("/{cliente_id}/historico", response_model=Historico, summary="Séries mensais (24 meses) para gráficos")
def historico(cliente_id: int):
    h = servico.historico(cliente_id)
    if h is None:
        raise HTTPException(404, "Cliente sem histórico")
    return Historico(cliente_id=cliente_id, meses=h)


@router.get("/{cliente_id}/eventos", response_model=Eventos, summary="Eventos recentes: chamados, quedas, títulos, pedidos")
def eventos(cliente_id: int):
    e = servico.eventos(cliente_id)
    if e is None:
        raise HTTPException(404, "Cliente sem eventos")
    return Eventos(cliente_id=cliente_id, **e)
