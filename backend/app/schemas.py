"""Formato das respostas da API. É o contrato com o frontend (também visível em /api/docs)."""
from typing import Literal

from pydantic import BaseModel

Nivel = Literal["baixo", "médio", "alto", "crítico"]
Ordenacao = Literal["score", "receita", "perda_esperada"]


class ClienteResumo(BaseModel):
    """Item da lista de clientes em risco."""
    id: int
    nome: str
    segmento: str | None = None
    area: str | None = None
    municipio: str | None = None
    uf: str | None = None
    empresa_grupo: str | None = None
    pontos_ativos: int = 0
    receita_mensal: float = 0
    score: float                     # 0-100, posição no ranking de risco
    nivel: Nivel
    probabilidade: float             # chance calibrada de pedir cancelamento nos próximos 90 dias
    perda_esperada_anual: float      # probabilidade x receita mensal x 12 (para priorizar por dinheiro)
    motivo: str | None = None        # Qualidade da rede | Atendimento | Financeiro | Contrato | Sem sinal...
    fatores: list[str] = []
    acao_sugerida: str
    time_responsavel: str
    pedido_em_andamento: bool = False


class Cliente(ClienteResumo):
    """Detalhe do cliente (cadastro completo + risco)."""
    cadastrado_por: str | None = None
    tipo_contrato: str | None = None
    sla_base: str | None = None
    prioridade_suporte: int | None = None
    capacidade_pontos: int = 0
    vigencia_fim: str | None = None
    cliente_desde: str | None = None
    status_contrato: str | None = None
    data_referencia: str


class PaginaClientes(BaseModel):
    total: int
    itens: list[ClienteResumo]


class Grupo(BaseModel):
    nome: str
    clientes: int
    receita_mensal: float


class Resumo(BaseModel):
    data_referencia: str
    total_clientes: int
    receita_mensal_total: float
    por_nivel: dict[str, int]
    receita_em_risco: float          # receita mensal somada dos clientes alto + crítico
    perda_esperada_anual: float      # soma de probabilidade x receita x 12 de todos os clientes
    pedidos_em_andamento: int
    por_motivo: list[Grupo]          # só clientes alto + crítico
    por_time: list[Grupo]            # só clientes alto + crítico
    por_segmento: list[Grupo]        # só clientes alto + crítico


class Meta(BaseModel):
    data_referencia: str
    horizonte_dias: int
    importado_em: str | None = None
    fonte_dados: str
    versao_api: str


class PontoMensal(BaseModel):
    mes: str                         # "2026-08"
    quedas: float = 0                # problemas no Zabbix
    quedas_graves: float = 0         # severidade alta ou desastre
    horas_indisponivel: float = 0
    chamados: float = 0
    chamados_fora_sla: float = 0
    chamados_repetidos: float = 0
    faturado: float = 0
    titulos_vencidos: float = 0
    titulos_atrasados: float = 0     # pagos com mais de 5 dias de atraso ou em aberto


class Historico(BaseModel):
    cliente_id: int
    meses: list[PontoMensal]


class Chamado(BaseModel):
    data: str | None
    protocolo: str
    problema: str | None = None
    etapa: str | None = None
    escalonamento: str | None = None
    fechado_em: str | None = None
    fora_sla: bool = False
    repetido: bool = False
    ponto: str | None = None


class Queda(BaseModel):
    inicio: str | None
    fim: str | None = None           # None = sem recuperação até a data de corte
    tipo: str | None = None
    severidade: int
    duracao_min: int | None = None
    ponto: str | None = None


class Titulo(BaseModel):
    vencimento: str | None
    valor: float
    status: str | None = None
    pago_em: str | None = None
    dias_atraso: int = 0


class PedidoCancelamento(BaseModel):
    data: str | None
    tipo: str | None = None
    etapa: str | None = None
    motivo: str | None = None
    valor_mensal_impactado: float | None = None


class Eventos(BaseModel):
    cliente_id: int
    chamados: list[Chamado] = []
    quedas: list[Queda] = []
    titulos: list[Titulo] = []
    pedidos_cancelamento: list[PedidoCancelamento] = []
