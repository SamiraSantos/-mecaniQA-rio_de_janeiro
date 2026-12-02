# Relatório OAT 4 — MecaniQA

> **Estado em 2026-12-01:** a infraestrutura, os scripts e os dashboards foram preparados. Não há evidência de coleta real completa de 72 horas no repositório. Portanto, métricas, gráficos e resultados finais permanecem **PENDENTE DE EXECUÇÃO** até a execução contínua do ambiente e coleta no Prometheus.

## Contexto e arquitetura

A API Django instrumentada expõe contadores Prometheus de sucesso, erro e total geral. Prometheus consulta `/metrics` a cada 5 segundos; Grafana usa Prometheus como datasource. A análise consulta `query_range` e agrega valores horários, prepara uma série cronológica e avalia baselines e Random Forest.

Serviços locais: API `http://localhost:8000`, health `http://localhost:8000/health/`, endpoint `http://localhost:8000/api/manutencoes/`, métricas `http://localhost:8000/metrics`, Prometheus `http://localhost:9090`, Grafana `http://localhost:3000`.

## Evidência do scraping e dashboards

No Prometheus, abra **Status → Targets** e confirme `mecaniqa-django-api` com estado `UP`; consulte também `up{job="mecaniqa-django-api"}`. Os dashboards provisionados são “OAT 4 — Requisições com sucesso” e “OAT 4 — Requisições com erro”, com totais por hora e taxas por minuto. O painel de erro separa `error_class` (4xx/5xx).

## Coleta e qualidade

`analysis/collect_prometheus.py` usa a API HTTP `query_range`, passo padrão de 1 hora e janela padrão das últimas 72 horas. A cobertura é medida entre o primeiro e o último timestamp; abaixo de 72h o script emite aviso. A série bruta é escrita em `data/raw/serie_temporal_3dias.csv`. `prepare_data.py` ordena timestamps, remove duplicatas e interrompe se houver valores ausentes, sem interpolar contagens observadas. O resumo JSON registra observações, cobertura, duplicidades, lacunas e ausências.

**Período, observações e qualidade:** PENDENTE DE EXECUÇÃO após coleta real.

## Baselines, features e avaliação

Os sete baselines são lags de 1, 3, 12 e 24 horas e médias móveis de 3, 12 e 24 horas, usando somente observações anteriores; histórico insuficiente permanece NaN. Features de calendário (hora, dia da semana, fim de semana, período do dia e seno/cosseno) capturam ciclos temporais. Lags, médias e desvios móveis deslocados e diferença anterior representam memória, nível, variabilidade e mudança sem usar o instante previsto.

O modelo tradicional é `RandomForestRegressor`, treinado separadamente para sucesso e erro. A divisão é temporal: primeiros 80% para treino e trecho final para avaliação, com imputação mediana ajustada dentro do pipeline e previsões limitadas a zero. MAE é a média do erro absoluto; MSE é a média do erro quadrático e penaliza mais erros grandes. As partições cumulativas consideram as primeiras 18, 36, 54 e até 72 observações horárias. Para o Random Forest, somente previsões fora da amostra entram nas métricas; partições anteriores ao início do trecho de teste podem ter zero observações válidas.

| Partição | Janela cumulativa |
|---|---:|
| p1_18h | 18 horas |
| p2_36h | 36 horas |
| p3_54h | 54 horas |
| p4_72h | 72 horas |

Features são calculadas em dados ordenados antes de qualquer previsão. MAE e MSE têm melhor modelo escolhidos separadamente por alvo e partição.

## Resultados

**PENDENTE DE EXECUÇÃO.** Após coleta, consultar `data/results/metricas_modelos.csv` e `data/results/melhores_modelos.csv`; não inserir números estimados ou sintéticos como resultado observado.

## Limitações e reprodução

Uma coleta de 72 horas depende da disponibilidade contínua dos containers, scraping e tráfego durante todo o período. O contador em memória da API reinicia junto com o processo; séries reiniciadas e lacunas devem ser inspecionadas antes de interpretar resultados. O intervalo horário limita a quantidade de observações de treino. O gerador de tráfego gera carga simulada; isso não substitui uma coleta real do sistema monitorado.

Comandos, dependências, dashboards e execução do pipeline estão documentados no README. A coleta existente não é sobrescrita pelo pipeline; para nova coleta, escolha explicitamente outro caminho ou arquive o CSV atual.

## Evidências para apresentação

- Containers em execução e respostas dos endpoints de health e métricas.
- Target `mecaniqa-django-api` UP no Prometheus e consulta `up{job="mecaniqa-django-api"}`.
- Ambos os dashboards Grafana com séries visíveis e período selecionado.
- CSV bruto, período da coleta e resumo de qualidade.
- Gráficos em `artifacts/figures/`, tabela de métricas, melhores modelos e relatório de execução.
- Registro do comando usado e limitações observadas.
