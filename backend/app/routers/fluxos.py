import csv
import io
from datetime import datetime, timedelta, timezone
from typing import Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from starlette.responses import Response

from .. import servico
from ..repositorio_tratativas import repositorio_tratativas
from ..seguranca import exigir_chave_api

router = APIRouter(tags=["fluxos"])
StatusTratativa = Literal["aberta", "em andamento", "concluída"]


class NovaTratativa(BaseModel):
    acao: str = Field(min_length=1)
    responsavel: str = Field(min_length=1)
    status: StatusTratativa
    observacao: str = ""


@router.get("/modelo", summary="Métricas, comparação e exemplo do backtest")
def modelo():
    try:
        return servico.modelo()
    except FileNotFoundError as exc:
        raise HTTPException(503, "Dados do modelo ainda não foram importados.") from exc


@router.get("/times", summary="Fila priorizada por time responsável")
def times(limite_por_time: int = Query(5, ge=1, le=100)):
    return servico.filas_por_time(limite_por_time)


@router.get("/alertas", summary="Clientes com mudanças de risco entre previsões")
def alertas():
    itens = servico.alertas()
    if itens is None:
        raise HTTPException(503, "Previsão anterior ausente; importe um arquivo com --previsoes-anteriores.")
    return {"total": len(itens), "itens": itens}


@router.get("/mapa", summary="Clientes em risco agregados por município")
def mapa():
    return {"fonte_codigo_ibge": "Bitrix24: Código IBGE Município", "itens": servico.mapa()}


@router.get("/tratativas", summary="Lista tratativas registradas")
def listar_tratativas(status: StatusTratativa | None = None):
    return {"persistente": repositorio_tratativas.persistente, "itens": repositorio_tratativas.listar(status)}


@router.get("/clientes/{cliente_id}/tratativas", summary="Tratativas de um cliente")
def tratativas_cliente(cliente_id: int):
    if servico.buscar(cliente_id) is None:
        raise HTTPException(404, "Cliente não encontrado ou sem nota de risco.")
    return {"persistente": repositorio_tratativas.persistente, "itens": repositorio_tratativas.por_cliente(cliente_id)}


@router.post("/clientes/{cliente_id}/tratativas", dependencies=[Depends(exigir_chave_api)], status_code=201)
def criar_tratativa(cliente_id: int, dados: NovaTratativa):
    cliente = servico.buscar(cliente_id)
    if cliente is None:
        raise HTTPException(404, "Cliente não encontrado ou sem nota de risco.")
    tratativa = {
        "id": str(uuid4()),
        "cliente_id": cliente_id,
        **dados.model_dump(),
        "criada_em": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    repositorio_tratativas.criar(tratativa)
    return {"persistente": repositorio_tratativas.persistente, "tratativa": tratativa}


@router.put("/tratativas/{tratativa_id}", dependencies=[Depends(exigir_chave_api)], summary="Edita uma tratativa")
def editar_tratativa(tratativa_id: str, dados: NovaTratativa):
    tratativa = repositorio_tratativas.atualizar(tratativa_id, {
        **dados.model_dump(),
        "atualizada_em": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    })
    if tratativa is None:
        raise HTTPException(404, "Tratativa não encontrada.")
    return {"persistente": repositorio_tratativas.persistente, "tratativa": tratativa}


@router.delete("/tratativas/{tratativa_id}", dependencies=[Depends(exigir_chave_api)], status_code=204,
               summary="Apaga uma tratativa")
def apagar_tratativa(tratativa_id: str):
    if not repositorio_tratativas.remover(tratativa_id):
        raise HTTPException(404, "Tratativa não encontrada.")
    return Response(status_code=204)


@router.get("/clientes.csv", summary="Exporta clientes com os mesmos filtros da lista")
def exportar_clientes(
    nivel: list[servico.Nivel] | None = Query(None),
    segmento: str | None = None,
    motivo: str | None = None,
    time: str | None = None,
    busca: str | None = None,
    ordenar: servico.Ordenacao = "score",
):
    itens = servico.filtrar(nivel, segmento, motivo, time, busca, ordenar)
    arquivo = io.StringIO(newline="")
    campos = [
        "id", "nome", "segmento", "area", "municipio", "uf", "receita_mensal", "score", "nivel",
        "probabilidade", "perda_esperada_anual", "motivo", "acao_sugerida", "time_responsavel",
    ]
    writer = csv.DictWriter(arquivo, fieldnames=campos, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(itens)
    return Response(
        content="\ufeff" + arquivo.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="clientes.csv"'},
    )


@router.post("/clientes/{cliente_id}/tarefa-bitrix", dependencies=[Depends(exigir_chave_api)])
def tarefa_bitrix(cliente_id: int):
    cliente = servico.buscar(cliente_id)
    if cliente is None:
        raise HTTPException(404, "Cliente não encontrado ou sem nota de risco.")
    prazo = datetime.now(timezone.utc) + timedelta(hours=48)
    payload = {
        "fields": {
            "TITLE": cliente["acao_sugerida"],
            "DESCRIPTION": f"Cliente {cliente['nome']} (ID {cliente_id}). Tarefa simulada; não enviada.",
            "RESPONSIBLE_ID": cliente["time_responsavel"],
            "DEADLINE": prazo.isoformat(timespec="seconds"),
        }
    }
    return {
        "simulado": True,
        "enviado": False,
        "metodo": "tasks.task.add",
        "observacao": "RESPONSIBLE_ID precisa ser mapeado para um ID de usuário Bitrix antes do envio.",
        "payload": payload,
    }
