import os
from pathlib import Path

DATA_DIR = Path(os.getenv("DATA_DIR", Path(__file__).resolve().parent / "data"))

# De onde vêm os dados: "local" (arquivos em app/data, gerados por scripts/importar_dados.py) ou
# "integracoes" (APIs do Bitrix24, Omie e Zabbix; ainda não implementado, ver PROXIMOS_PASSOS.md).
FONTE_DADOS = os.getenv("FONTE_DADOS", "local")

# CORS: quem pode chamar a API pelo navegador.
#   ALLOWED_ORIGINS: lista exata, separada por vírgula (ex.: https://meu-front.vercel.app)
#   ALLOWED_ORIGIN_REGEX: padrão (ex.: https://.*\.vercel\.app libera produção e previews da Vercel)
# A API só tem leitura de dados fictícios, então liberar por padrão é seguro no protótipo.
ALLOWED_ORIGINS = [o.strip() for o in os.getenv("ALLOWED_ORIGINS", "http://localhost:5173").split(",") if o.strip()]
ALLOWED_ORIGIN_REGEX = os.getenv("ALLOWED_ORIGIN_REGEX") or None

# Credenciais das integrações futuras (não usadas pela fonte "local"). Nunca faça commit dos valores.
BITRIX_WEBHOOK_URL = os.getenv("BITRIX_WEBHOOK_URL")      # https://<portal>.bitrix24.com.br/rest/<user>/<token>/
OMIE_APP_KEY = os.getenv("OMIE_APP_KEY")
OMIE_APP_SECRET = os.getenv("OMIE_APP_SECRET")
ZABBIX_URL = os.getenv("ZABBIX_URL")                      # https://<host>/api_jsonrpc.php
ZABBIX_TOKEN = os.getenv("ZABBIX_TOKEN")
