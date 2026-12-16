"""Fonte "integracoes": dados direto do Bitrix24, Omie e Zabbix. AINDA NÃO IMPLEMENTADA.

Este arquivo mostra como a integração se encaixa (critério de sucesso do desafio). Os clientes HTTP paginados
já existem em app/integracoes/ (testados com fixtures em tests/); falta ligá-los a esta fonte. Os endpoints abaixo são os das APIs públicas desses sistemas;
confira na documentação oficial antes de implementar.

Bitrix24 (REST via webhook de entrada, BITRIX_WEBHOOK_URL; paginação de 50 em 50 com o parâmetro `start`)
  - crm.company.list ............... empresas (cadastro)
  - crm.item.list (entityTypeId) ... SPAs: Pontos Ativos, Faturamento, Solicitações > Cancelamento
  - crm.deal.list (CATEGORY_ID) .... pipeline Suporte Técnico (chamados)
Omie (POST JSON com app_key/app_secret; paginação por `pagina`/`registros_por_pagina`)
  - /api/v1/geral/clientes/ ............. call "ListarClientes" (liga com o Bitrix24 pelo CNPJ)
  - /api/v1/financas/contareceber/ ...... call "ListarContasReceber"
Zabbix (JSON-RPC em ZABBIX_URL, token de API)
  - event.get (value=1, selectTags, time_from) ... problemas; a recuperação vem por r_eventid
  - a tag CODIGO_INTEGRACAO_PONTO_ACESSO liga o evento ao ponto (Etiqueta no Bitrix24)
Risco: o modelo (projeto ia/) roda fora da API (job agendado) e grava as previsões num banco ou bucket;
esta fonte lê de lá.

Recomendação: não chamar os três sistemas a cada requisição. Um job periódico (Vercel Cron, GitHub
Actions ou similar) sincroniza tudo num banco (ex.: Postgres) e a API lê do banco.
"""


class FonteIntegracoes:
    def __init__(self):
        raise NotImplementedError("Fonte 'integracoes' ainda não implementada. Use FONTE_DADOS=local.")
