# Relatório — abordagem alternativa de treinamento (risco de cancelamento)

Gerado automaticamente. Semente: `42`. Conjunto de features: `conservador`.

## 1. Estratégia
- **Modelos**: gradient boosting regularizado (HistGB, LightGBM, XGBoost, CatBoost), ExtraTrees, Balanced Random Forest e EasyEnsemble (subamostragem por árvore/ensemble, sem dados sintéticos) e um ensemble por média de probabilidades calibradas. Baselines (regressão logística e RF) rodam no *mesmo* protocolo para comparação justa.
- **Desbalanceamento**: pesos de classe / `scale_pos_weight` / subamostragem por ensemble. Nenhum oversampling sintético (SMOTE etc.), evitando exemplos temporalmente incoerentes.
- **Atributos**: apenas passado do próprio cliente (deltas contra o snapshot anterior, desvio contra a média histórica, razões por ponto, participação de SLA/escalonamento/atraso) e ranks dentro da mesma data. Nenhum atributo usa o alvo ou o futuro.
- **Hiperparâmetros**: busca aleatória com AP fora-da-amostra *somente* nos dados de treino (CV agrupada interna no protocolo A; janela expansiva com purga no B).
- **Calibração**: Platt ajustada em previsões fora-da-amostra do treino; isotônica reportada como diagnóstico. **Limiares**: escolhidos por F-beta nas previsões fora-da-amostra do treino (taxas de alerta candidatas) e por taxa fixa de 2%.

## 2. Protocolos
- **Agrupado**: 5 dobras externas estratificadas por cliente; asserção explícita de que nenhum cliente aparece em treino e teste.
- **Temporal**: treino de 2024-12-01 a 2025-11-26 (68 positivos); teste de 2025-12-26 a 2026-04-25 (31 positivos); purga de 30 dias.
- Prevalência da base: 0.6203% (99 positivos em 15960 linhas). **AP de um classificador aleatório ≈ prevalência.**

## 3. Resultados — protocolo agrupado (previsões das dobras externas empilhadas)

| modelo | ap | ap_ic95_inf | ap_ic95_sup | ap_sobre_prevalencia | auc | brier_skill | ece | precision@2% | recall@2% | precision@5% | recall@5% | fbeta_alertas | fbeta_precision | fbeta_recall | top10_por_data_precision |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| catboost | 0.0274 | 0.0165 | 0.0546 | 4.4157 | 0.6794 | 0.0054 | 0.0023 | 0.0375 | 0.1212 | 0.0276 | 0.2222 | 233 | 0.0472 | 0.1111 | 0.0611 |
| ensemble_media | 0.0236 | 0.0153 | 0.0435 | 3.8009 | 0.6856 | 0.0061 | 0.0021 | 0.0437 | 0.1414 | 0.0326 | 0.2626 | 303 | 0.0429 | 0.1313 | 0.0722 |
| extra_trees | 0.0225 | 0.0131 | 0.0512 | 3.6321 | 0.6467 | 0.0042 | 0.0016 | 0.0375 | 0.1212 | 0.0263 | 0.2121 | 226 | 0.0487 | 0.1111 | 0.0556 |
| easy_ensemble | 0.0219 | 0.0148 | 0.0384 | 3.5276 | 0.6960 | 0.0056 | 0.0025 | 0.0375 | 0.1212 | 0.0326 | 0.2626 | 279 | 0.0358 | 0.1010 | 0.0500 |
| xgboost | 0.0218 | 0.0139 | 0.0375 | 3.5214 | 0.6750 | 0.0049 | 0.0019 | 0.0469 | 0.1515 | 0.0301 | 0.2424 | 238 | 0.0504 | 0.1212 | 0.0389 |
| lightgbm | 0.0204 | 0.0133 | 0.0413 | 3.2886 | 0.6632 | 0.0047 | 0.0015 | 0.0406 | 0.1313 | 0.0251 | 0.2020 | 281 | 0.0427 | 0.1212 | 0.0500 |
| balanced_rf | 0.0198 | 0.0130 | 0.0379 | 3.1961 | 0.6801 | 0.0049 | 0.0013 | 0.0281 | 0.0909 | 0.0276 | 0.2222 | 604 | 0.0265 | 0.1616 | 0.0444 |
| base_rf | 0.0152 | 0.0099 | 0.0286 | 2.4461 | 0.6342 | 0.0021 | 0.0018 | 0.0281 | 0.0909 | 0.0226 | 0.1818 | 248 | 0.0444 | 0.1111 | 0.0333 |
| hist_gb | 0.0149 | 0.0106 | 0.0242 | 2.3955 | 0.6414 | 0.0020 | 0.0017 | 0.0281 | 0.0909 | 0.0251 | 0.2020 | 299 | 0.0301 | 0.0909 | 0.0278 |
| base_logreg | 0.0143 | 0.0103 | 0.0227 | 2.3130 | 0.6824 | 0.0019 | 0.0022 | 0.0219 | 0.0707 | 0.0213 | 0.1717 | 815 | 0.0221 | 0.1818 | 0.0222 |


AP e AUC por dobra (média ± dp):

| modelo | ap_media_dobras | ap_dp_dobras | auc_media_dobras | auc_dp_dobras |
|---|---|---|---|---|
| catboost | 0.0537 | 0.0539 | 0.6817 | 0.0296 |
| balanced_rf | 0.0416 | 0.0421 | 0.6856 | 0.0385 |
| ensemble_media | 0.0372 | 0.0227 | 0.6915 | 0.0149 |
| extra_trees | 0.0351 | 0.0245 | 0.6426 | 0.0359 |
| xgboost | 0.0304 | 0.0123 | 0.6821 | 0.0192 |
| lightgbm | 0.0301 | 0.0143 | 0.6679 | 0.0298 |
| easy_ensemble | 0.0295 | 0.0114 | 0.6978 | 0.0070 |
| base_rf | 0.0292 | 0.0210 | 0.6480 | 0.0330 |
| hist_gb | 0.0226 | 0.0119 | 0.6501 | 0.0356 |
| base_logreg | 0.0169 | 0.0039 | 0.6854 | 0.0133 |


## 4. Resultados — protocolo temporal (teste nas datas mais recentes)

| modelo | ap | ap_ic95_inf | ap_ic95_sup | ap_sobre_prevalencia | auc | brier_skill | ece | precision@2% | recall@2% | precision@5% | recall@5% | fbeta_alertas | fbeta_precision | fbeta_recall | top10_por_data_precision |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| extra_trees | 0.0258 | 0.0100 | 0.0933 | 3.7548 | 0.6761 | 0.0057 | 0.0032 | 0.0440 | 0.1290 | 0.0177 | 0.1290 | 39 | 0.0769 | 0.0968 | 0.0600 |
| xgboost | 0.0241 | 0.0088 | 0.0685 | 3.5151 | 0.6423 | 0.0045 | 0.0030 | 0.0330 | 0.0968 | 0.0221 | 0.1613 | 19 | 0.1053 | 0.0645 | 0.0600 |
| ensemble_media | 0.0221 | 0.0102 | 0.0565 | 3.2204 | 0.6680 | 0.0048 | 0.0023 | 0.0330 | 0.0968 | 0.0265 | 0.1935 | 40 | 0.0500 | 0.0645 | 0.0600 |
| hist_gb | 0.0220 | 0.0091 | 0.0634 | 3.2110 | 0.6276 | 0.0046 | 0.0027 | 0.0330 | 0.0968 | 0.0265 | 0.1935 | 19 | 0.1053 | 0.0645 | 0.0400 |
| balanced_rf | 0.0219 | 0.0092 | 0.0627 | 3.1930 | 0.6564 | -0.0030 | 0.0043 | 0.0330 | 0.0968 | 0.0221 | 0.1613 | 50 | 0.0600 | 0.0968 | 0.0600 |
| catboost | 0.0215 | 0.0095 | 0.0617 | 3.1406 | 0.6327 | 0.0034 | 0.0026 | 0.0440 | 0.1290 | 0.0265 | 0.1935 | 37 | 0.0811 | 0.0968 | 0.0600 |
| easy_ensemble | 0.0200 | 0.0108 | 0.0497 | 2.9148 | 0.6918 | 0.0018 | 0.0027 | 0.0330 | 0.0968 | 0.0310 | 0.2258 | 87 | 0.0230 | 0.0645 | 0.0400 |
| lightgbm | 0.0167 | 0.0084 | 0.0436 | 2.4365 | 0.6334 | -0.0019 | 0.0030 | 0.0220 | 0.0645 | 0.0265 | 0.1935 | 52 | 0.0192 | 0.0323 | 0.0200 |
| base_rf | 0.0161 | 0.0082 | 0.0363 | 2.3506 | 0.6386 | 0.0013 | 0.0039 | 0.0330 | 0.0968 | 0.0177 | 0.1290 | 21 | 0.0000 | 0.0000 | 0.0400 |
| base_logreg | 0.0158 | 0.0077 | 0.0506 | 2.3096 | 0.6680 | 0.0017 | 0.0039 | 0.0110 | 0.0323 | 0.0044 | 0.0323 | 66 | 0.0152 | 0.0323 | 0.0200 |


IC95% de AP por bootstrap em blocos de cliente. Com poucos positivos os intervalos são largos: diferenças pequenas entre modelos **não** são evidência de superioridade.


## 5. Comparação com os modelos anteriores (valores do enunciado)

| protocolo | modelo | ap | auc |
|---|---|---|---|
| agrupado | regressão logística (anterior) | 0.01798 | 0.64060 |
| agrupado | random forest (anterior) | 0.01709 | 0.58179 |
| temporal | regressão logística (anterior) | 0.04417 | 0.64449 |
| temporal | random forest (anterior) | 0.02326 | 0.68190 |


> Os números anteriores vêm de outros particionamentos; a comparação rigorosa é com as linhas `base_logreg` e `base_rf` acima, treinadas nos mesmos splits.

## 6. Calibração (Brier/ECE; menor é melhor)

### Agrupado

| modelo | brier_platt | brier_isotonica | ece_platt | ece_isotonica | brier_bruto | ece_bruto |
|---|---|---|---|---|---|---|
| hist_gb | 0.0062 | 0.0068 | 0.0017 | 0.0023 | 0.0077 | 0.0107 |
| extra_trees | 0.0061 | 0.0062 | 0.0016 | 0.0010 | 0.0543 | 0.1654 |
| lightgbm | 0.0061 | 0.0063 | 0.0015 | 0.0009 | 0.0093 | 0.0236 |
| xgboost | 0.0061 | 0.0064 | 0.0019 | 0.0017 | 0.0136 | 0.0602 |
| catboost | 0.0061 | 0.0062 | 0.0023 | 0.0013 | 0.0063 | 0.0071 |
| balanced_rf | 0.0061 | 0.0068 | 0.0013 | 0.0028 | 0.1686 | 0.3839 |
| easy_ensemble | 0.0061 | 0.0062 | 0.0025 | 0.0014 | 0.2367 | 0.4785 |
| base_logreg | 0.0062 | 0.0061 | 0.0022 | 0.0010 | 0.1812 | 0.3337 |
| base_rf | 0.0062 | 0.0063 | 0.0018 | 0.0014 | 0.0069 | 0.0161 |
| ensemble_media | 0.0061 | 0.0062 | 0.0021 | 0.0015 |  |  |


### Temporal

| modelo | brier_platt | brier_isotonica | ece_platt | ece_isotonica | brier_bruto | ece_bruto |
|---|---|---|---|---|---|---|
| hist_gb | 0.0068 | 0.0068 | 0.0027 | 0.0032 | 0.1401 | 0.3388 |
| extra_trees | 0.0068 | 0.0068 | 0.0032 | 0.0021 | 0.1830 | 0.4125 |
| lightgbm | 0.0068 | 0.0088 | 0.0030 | 0.0050 | 0.0068 | 0.0032 |
| xgboost | 0.0068 | 0.0068 | 0.0030 | 0.0027 | 0.0139 | 0.0585 |
| catboost | 0.0068 | 0.0069 | 0.0026 | 0.0028 | 0.0073 | 0.0143 |
| balanced_rf | 0.0068 | 0.0080 | 0.0043 | 0.0061 | 0.1752 | 0.3922 |
| easy_ensemble | 0.0068 | 0.0070 | 0.0027 | 0.0024 | 0.2394 | 0.4807 |
| base_logreg | 0.0068 | 0.0068 | 0.0039 | 0.0035 | 0.1430 | 0.2717 |
| base_rf | 0.0068 | 0.0068 | 0.0039 | 0.0042 | 0.0076 | 0.0166 |
| ensemble_media | 0.0068 | 0.0070 | 0.0023 | 0.0034 |  |  |


Scores brutos de modelos com pesos de classe/subamostragem **não** são probabilidades; use a coluna Platt. Com ~100 positivos a isotônica tende a sobreajustar.

## 7. Análise de limiares (taxa de alerta → precisão/recall)

### Temporal — melhor modelo por AP

| taxa_alerta | alertas | tp | precision | recall | lift | prob_limiar |
|---|---|---|---|---|---|---|
| 0.0050 | 23.0000 | 1.0000 | 0.0435 | 0.0323 | 6.3394 | 0.0357 |
| 0.0100 | 46.0000 | 3.0000 | 0.0652 | 0.0968 | 9.5091 | 0.0267 |
| 0.0200 | 91.0000 | 4.0000 | 0.0440 | 0.1290 | 6.4091 | 0.0219 |
| 0.0300 | 136.0000 | 4.0000 | 0.0294 | 0.1290 | 4.2884 | 0.0192 |
| 0.0500 | 226.0000 | 4.0000 | 0.0177 | 0.1290 | 2.5806 | 0.0165 |
| 0.0750 | 339.0000 | 7.0000 | 0.0206 | 0.2258 | 3.0108 | 0.0148 |
| 0.1000 | 452.0000 | 10.0000 | 0.0221 | 0.3226 | 3.2258 | 0.0134 |
| 0.1500 | 678.0000 | 13.0000 | 0.0192 | 0.4194 | 2.7957 | 0.0114 |
| 0.2000 | 904.0000 | 16.0000 | 0.0177 | 0.5161 | 2.5806 | 0.0100 |


Tabelas completas por modelo em `analise_limiares_*.csv`.

## 8. Importância das variáveis

Permutação (queda de AP no teste temporal), modelo `balanced_rf` — escolhido pelo AP de treino:

| modelo | variavel | queda_ap_media | queda_ap_dp |
|---|---|---|---|
| balanced_rf | chamados_fora_sla_90d | 0.0034 | 0.0050 |
| balanced_rf | pontos_ativos | 0.0013 | 0.0005 |
| balanced_rf | share_chamados_escalados | 0.0010 | 0.0006 |
| balanced_rf | dias_desde_cadastro | 0.0009 | 0.0007 |
| balanced_rf | valor_faturado_90d | 0.0007 | 0.0003 |
| balanced_rf | pontos_faturados_90d | 0.0005 | 0.0006 |
| balanced_rf | valor_faturado_90d__vs_hist | 0.0004 | 0.0005 |
| balanced_rf | problemas_zabbix_90d__vs_hist | 0.0004 | 0.0017 |
| balanced_rf | chamados_fora_sla_90d__delta | 0.0004 | 0.0002 |
| balanced_rf | severidade_media_zabbix_90d | 0.0004 | 0.0007 |
| balanced_rf | valor_em_atraso__rank_data | 0.0003 | 0.0004 |
| balanced_rf | valor_total_em_aberto | 0.0003 | 0.0002 |
| balanced_rf | hosts_afetados_90d | 0.0003 | 0.0007 |
| balanced_rf | chamados_problema_configuracao_90d | 0.0002 | 0.0003 |
| balanced_rf | dias_atraso_medio | 0.0002 | 0.0004 |


SHAP (|valor| médio), modelo `xgboost`:

| modelo | variavel | shap_abs_medio |
|---|---|---|
| xgboost | chamados_fora_sla_90d | 0.2977 |
| xgboost | chamados_90d__rank_data | 0.1631 |
| xgboost | problemas_zabbix_90d__vs_hist | 0.1460 |
| xgboost | tempo_medio_resolucao_horas_90d | 0.1240 |
| xgboost | dias_desde_cadastro | 0.1226 |
| xgboost | valor_faturado_por_ponto | 0.1181 |
| xgboost | dias_atraso_medio | 0.1148 |
| xgboost | share_chamados_fora_sla | 0.1131 |
| xgboost | chamados_90d__vs_hist | 0.1005 |
| xgboost | valor_faturado_90d__vs_hist | 0.0960 |
| xgboost | pontos_iniciados_90d | 0.0948 |
| xgboost | problemas_zabbix_por_ponto | 0.0894 |
| xgboost | share_chamados_escalados | 0.0887 |
| xgboost | chamados_por_ponto | 0.0785 |
| xgboost | valor_em_atraso__rank_data | 0.0755 |


## 9. Melhores hiperparâmetros (protocolo temporal)

| modelo | ap_oof_treino | params |
|---|---|---|
| balanced_rf | 0.0744 | {"max_depth": 10, "max_features": "sqrt", "min_samples_leaf": 9, "n_estimators": 200} |
| xgboost | 0.0580 | {"n_estimators": 200, "max_depth": 3, "learning_rate": 0.03, "subsample": 0.8, "colsample_bytree": 0.7, "min_child_weight": 5, "reg_lambda": 10.0, "reg_alpha": 0.1, "scale_pos_weight": 20} |
| lightgbm | 0.0522 | {"colsample_bytree": 0.864803089169032, "learning_rate": 0.043406770118894, "min_child_samples": 64, "n_estimators": 326, "num_leaves": 8, "reg_alpha": 3.929469242189592, "reg_lambda": 19.552079208505816, "scale_pos_weight": 1, "subsample": 0.8245108790277985} |
| extra_trees | 0.0472 | {"class_weight": "balanced", "max_depth": 6, "max_features": "log2", "min_samples_leaf": 23, "n_estimators": 300} |
| hist_gb | 0.0413 | {"class_weight": "balanced", "l2_regularization": 3.4056981719938784, "learning_rate": 0.010983469104801176, "max_depth": 3, "max_iter": 267, "max_leaf_nodes": 15, "min_samples_leaf": 181} |
| easy_ensemble | 0.0334 | {"n_estimators": 40} |
| catboost | 0.0332 | {"depth": 5, "iterations": 577, "l2_leaf_reg": 5.388108577817233, "learning_rate": 0.010892095664617728, "scale_pos_weight": 5} |
| base_rf | 0.0213 | {} |
| base_logreg | 0.0174 | {"C": 1.0} |


## 10. Limitações
- Poucos positivos: métricas ruidosas; considere repetir com outras sementes (`--seed`).
- Snapshots do mesmo cliente são dependentes; por isso bootstrap por cliente e CV agrupada.
- Uma janela de 90 dias repetida a cada 30 dias gera sobreposição entre snapshots consecutivos.
- Atributos cadastrais *atuais* podem conter informação posterior (use `--conjunto-features conservador`, o padrão, para evitar; `completo` serve de ablação).
- Importância ≠ causalidade; recomendações de retenção exigem validação própria.

## 11. Reprodutibilidade
Python 3.13.0, scikit-learn 1.9.0, pandas 2.3.3, numpy 2.1.2. Parâmetros em `config_execucao.json`.
