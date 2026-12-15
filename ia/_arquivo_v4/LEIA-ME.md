# Arquivo v4 (pode ser apagado)

Cópia congelada do modelo v4, guardada **só para comparar** com o v5 (`ia/scripts/avaliar_backtest.py`).
Nada do pipeline atual depende desta pasta.

| Arquivo | O que é |
|---|---|
| `preparar_snapshots_v4.py`, `treinar_e_gerar_previsoes_v4.py` | Código do v4. Só os caminhos foram ajustados para rodar daqui |
| `snapshots_clientes_v4.csv` | Base de treino do v4 (alvo de 30 dias, só pedidos finalizados) |
| `previsoes_atuais_v4.csv` | Previsões do v4 para 31/08/2026 (882 clientes) |
| `treino_v4/` | Métricas, importâncias e o modelo do v4 (antigo `ia/saidas/treino_v4/`) |

Para rodar o v4 de novo (pela raiz do repositório): `python ia/_arquivo_v4/treinar_e_gerar_previsoes_v4.py`

**Quando apagar:** quando o time não precisar mais mostrar a comparação v4 × v5. Depois de apagar, rode o
backtest com `python ia/scripts/avaliar_backtest.py --sem-v4`. Os resultados da comparação já estão registrados
em `ia/MODELO.md`.
