# MVP Ticket Manager AI

## Visão Geral

O Ticket Manager AI é uma aplicação web desenvolvida em Streamlit para monitoramento, análise e gestão inteligente de operações de Help Desk utilizando dados do TomTicket.

O objetivo é fornecer uma visão operacional, gerencial e executiva da operação através de dashboards, alertas, insights automáticos e interação conversacional com IA.

---

# Objetivos do Projeto

Desenvolver um assistente gerencial de Service Desk capaz de:

- Monitorar a saúde da operação.
- Acompanhar SLAs.
- Identificar gargalos operacionais.
- Avaliar desempenho da equipe.
- Gerar insights automáticos.
- Produzir recomendações executivas.
- Permitir consultas em linguagem natural.
- Evoluir futuramente para integrações com Microsoft 365.

---

# Arquitetura Geral

```text
                    ┌────────────────────┐
                    │     TomTicket      │
                    │       API          │
                    └─────────┬──────────┘
                              │
                              ▼
                 ┌─────────────────────────┐
                 │   Coletor de Dados      │
                 │      (Python)           │
                 └─────────┬───────────────┘
                           │
                           ▼
                 ┌─────────────────────────┐
                 │     Banco de Dados      │
                 │ PostgreSQL ou SQLite    │
                 └─────────┬───────────────┘
                           │
        ┌──────────────────┼──────────────────┐
        ▼                  ▼                  ▼

┌──────────────┐  ┌────────────────┐  ┌────────────────┐
│ Dashboard    │  │ Insights IA    │  │ Alertas        │
│ Executivo    │  │ Ticket Manager │  │ Operacionais   │
└──────┬───────┘  └────────┬───────┘  └────────┬───────┘
       │                   │                   │
       └───────────┬───────┴───────────┬───────┘
                   ▼                   ▼

            ┌────────────────────────────┐
            │       Streamlit App        │
            └────────────────────────────┘
```

---

# Stack Tecnológica

## Front-end

- Streamlit
- Plotly

## Backend

- Python 3.11+
- FastAPI (opcional em evolução futura)

## Banco de Dados

MVP:

- SQLite

Produção:

- PostgreSQL

## Integrações

- API TomTicket

## Inteligência Artificial

Fase Inicial:

- Motor próprio de regras

Fase Evolutiva:

- Azure OpenAI
- OpenAI GPT

---

# Estrutura de Diretórios

```text
ticket-manager/
│
├── app.py
│
├── pages/
│   ├── 1_Dashboard.py
│   ├── 2_Performance.py
│   ├── 3_Operacao.py
│   ├── 4_Alertas.py
│   └── 5_Assistente_IA.py
│
├── services/
│   ├── tomticket.py
│   ├── indicadores.py
│   ├── alertas.py
│   └── insights.py
│
├── database/
│   ├── models.py
│   └── repository.py
│
├── jobs/
│   └── sync_tomticket.py
│
├── config/
│   └── settings.py
│
└── requirements.txt
```

---

# Modelo de Dados

## Tabela tickets

```sql
CREATE TABLE tickets (
    ticket_id TEXT PRIMARY KEY,
    assunto TEXT,
    status TEXT,
    categoria TEXT,
    prioridade TEXT,
    tecnico TEXT,
    cliente TEXT,
    data_abertura DATETIME,
    data_fechamento DATETIME,
    sla_status TEXT,
    tempo_resolucao REAL,
    avaliacao REAL
);
```

---

# Módulo de Coleta de Dados

Responsável por consumir a API do TomTicket.

## Funções

### Sincronizar chamados

- Buscar tickets novos.
- Atualizar tickets existentes.
- Registrar histórico.
- Consultar os detalhes de chamados criados a partir de `TOMTICKET_DETAIL_START_DATE` (padrão `2026-01-01`).
- Sincronizar campos personalizados e respostas do endpoint de detalhe da API TomTicket.
- Contar respostas como interações, separando cliente/usuário (`C`) de atendente/agente (`A`) e preservando a data/hora, sem armazenar o texto das respostas.
- Classificar os tipos Infra e Sistema pelos campos personalizados configurados no blueprint da Sprint 1.

### Sincronizar técnicos

- Equipes.
- Responsáveis.
- Indicadores individuais.

### Sincronizar categorias

- Catálogo de serviços.
- Categorias.
- Subcategorias.

---

# Dashboard Executivo

## Objetivo

Apresentar a saúde geral da operação.

### KPIs

- Chamados abertos
- Chamados resolvidos
- Backlog
- SLA
- Tempo médio de resolução
- Índice de satisfação

### Gráficos

#### Evolução de Chamados

Tipo:

```text
Linha
```

#### Backlog

Tipo:

```text
Área
```

#### Chamados por Categoria

Tipo:

```text
Barra
```

#### Chamados por Prioridade

Tipo:

```text
Rosca
```

#### SLA por período

Tipo:

```text
Linha
```

---

# Performance da Equipe

## Objetivo

Avaliar produtividade e qualidade.

### Indicadores

- Chamados atendidos
- Chamados resolvidos
- SLA por técnico
- Tempo médio de resolução
- Quantidade de chamados que tiveram interações por dia
- Quantidade de chamados que tiveram interações por dia por tecnico
- Reabertura
- Satisfação

### Ranking

#### Melhor SLA

#### Maior produtividade

#### Menor tempo médio

#### Melhor satisfação

---

# Operação

## Objetivo

Detectar gargalos.

### Indicadores

- Chamados sem atualização
- Chamados críticos
- Chamados atrasados
- Chamados próximos ao SLA

### Visualizações

#### Top Categorias

#### Top Filas

#### Top Problemas

#### Aging de Chamados

---

# Módulo de Alertas

Motor baseado em regras.

## Exemplos

### SLA abaixo da meta

```python
if sla < 95:
    gerar_alerta()
```

### Crescimento excessivo do backlog

```python
if crescimento_backlog > 20:
    gerar_alerta()
```

### Técnico sobrecarregado

```python
if tickets_abertos > media_equipe * 1.5:
    gerar_alerta()
```

---

# Módulo de Insights

Objetivo:

Transformar métricas em recomendações.

## Exemplo

Entrada:

```text
Backlog +25%
SLA 91%
Fila ERP com 42% dos chamados
```

Saída:

```text
A operação apresenta risco moderado.

A fila ERP concentra grande parte dos chamados e provavelmente está impactando o SLA.

Recomenda-se redistribuir a carga de trabalho, revisar os incidentes recorrentes e priorizar tickets críticos.
```

---

# Assistente IA

## Objetivo

Permitir consultas em linguagem natural.

### Exemplos

Pergunta:

```text
Como está a saúde da operação?
```

Pergunta:

```text
Quais técnicos estão sobrecarregados?
```

Pergunta:

```text
O SLA está piorando?
```

Pergunta:

```text
O que devo fazer hoje para melhorar a operação?
```

---

# Atualização dos Dados

Frequência inicial:

```text
30 minutos
```

Fluxo:

```text
TomTicket API
       ↓
Coletor
       ↓
Banco Local
       ↓
Dashboard
```

---

# Roadmap

## Sprint 1

### Integração

- API TomTicket
- SQLite
- Estrutura inicial

## Sprint 2

### Dashboard

- KPIs
- Gráficos
- Ranking

## Sprint 3 – Dashboard Executivo

## Objetivo
Fornecer para coordenação, gerência e diretoria uma visão consolidada da saúde operacional.

## KPIs
- Backlog Total = chamados sem fechamento
- Chamados Fechados = fechamento preenchido
- Taxa de Resolução = resolvidos / atendidos
- Satisfação Média
- Backlog >30 dias
- Backlog >90 dias
- Backlog >180 dias
- Backlog Crítico
- Health Score

## Regras
Excelente:
- Backlog >180 = 0
- Satisfação >= 4,8

Boa:
- Backlog >180 <= 10

Atenção:
- Backlog >90 > 20

Crítica:
- Backlog >180 > 10

## Visualizações
- KPI Cards
- Gauge de Saúde
- Backlog por mês
- Abertos x Fechados
- Heatmap de criticidade

---
# Sprint 4 – Dashboard Aging

## Objetivo
Monitorar envelhecimento do backlog.

## Faixas
- 0 a 7 dias
- 8 a 30 dias
- 31 a 60 dias
- 61 a 90 dias
- 91 a 180 dias
- Acima de 180 dias

## KPIs
- Aging médio
- Aging máximo
- Aging por técnico
- Aging por categoria

## Alertas
- Amarelo: >90 dias
- Vermelho: >180 dias

## Visualizações
- Histograma
- Heatmap
- Barras empilhadas
- Ranking de chamados antigos

---
# Sprint 5 – Dashboard SLA

## Objetivo
Controlar cumprimento de SLA.

## Campos necessários
- Data de abertura
- Primeira resposta
- Última interação
- Resolução
- SLA meta

## KPIs
- SLA Atendimento
- SLA Resolução
- SLA por Técnico
- SLA por Categoria
- Violações

## Fórmulas
SLA % = SLA_OK / (SLA_OK + SLA_NOK)

## Metas
- Atendimento >95%
- Resolução >95%

## Visualizações
- Gauge SLA
- Tendência SLA
- Ranking SLA
- SLA por Categoria

---
# Sprint 6 – Dashboard Demandas

## Objetivo
Identificar origem dos chamados por categoria, departamento e solicitante.

## Categorias
- NBS
- E-mail
- Impressoras
- Telefonia
- WiseManager
- Aplicativos
- Novo Funcionário
- Manutenção de Equipamentos

## KPIs
- Volume por categoria
- % representatividade
- Crescimento mensal
- Volume por departamento
- Volume por solicitante

## Visualizações
- Pareto
- Treemap
- Série temporal
- Top 10 categorias
- Top 10 solicitantes

---
# Sprint 7 – Dashboard Gargalos

## Objetivo
Identificar bloqueios.

## Status Críticos
- Stand-by
- Dependência de Terceiros
- Aguarda Cliente
- Compras
- Em andamento

## KPIs
- Índice de Gargalo
- Tempo médio por status
- Tickets sem atualização
- Tickets parados >15 dias

## Visualizações
- Funil operacional
- Tempo por status
- Ranking de gargalos

---

# Sprint 8 – Dashboard RH

## Objetivo
Controlar admissões, desligamentos e movimentações.

## Categorias
- Novo Funcionário
- Movimentação de Funcionário
- Desligamento de Funcionário

## KPIs
- Admissões em aberto
- Desligamentos pendentes
- Equipamentos pendentes
- Acessos pendentes
- SLA de onboarding

## Visualizações
- Funil admissional
- Timeline
- Entradas e saídas por mês

---
# Sprint 9 – Dashboard Compras

## Objetivo
Controlar o principal gargalo operacional.

## Fases
- Cotação
- Pool de Compras
- Wise
- Compra Efetivada
- Recebido
- Entrega

## KPIs
- Compras em aberto
- Tempo médio por fase
- Compras vencidas
- Aging de compras

## Visualizações
- Kanban
- Funil
- Aging
- Tempo por etapa

---
# Home Estratégica

## Health Score

Health Score =
(SLA x 30%) +
(Resolução x 25%) +
(Satisfação x 20%) +
((100 - % Backlog >90 dias) x 25%)

## Classificação
- 90-100 Excelente
- 75-89 Boa
- 60-74 Atenção
- <60 Crítica

---
# Matriz Corporativa de KPIs

| KPI | Meta | Alerta | Crítico |
|------|------|---------|---------|
| Backlog Total | <100 | >150 | >200 |
| Backlog >90 dias | <5% | >10% | >20% |
| SLA | >95% | <95% | <90% |
| Satisfação | >4,5 | <4,3 | <4,0 |
| Resolução | >60% | <50% | <40% |
| Dependência Terceiros | <10% | >15% | >20% |

---

### Inteligência Operacional — evolução futura

- Alertas
- Gargalos
- Insights automáticos

> Sprint 3 é oficialmente **Dashboard Executivo**. Os itens desta seção não fazem parte da Sprint 3 e não devem ser confundidos com os KPIs ou visualizações aprovados no blueprint 08.

## Sprint 4

### IA Conversacional

- Perguntas em linguagem natural
- Recomendações automáticas
- Resumos executivos

---


---

# Resultado Esperado

Ao final do MVP, a solução deverá funcionar como um gerente virtual de Service Desk, capaz de:

- Centralizar dados do TomTicket.
- Monitorar indicadores críticos.
- Detectar riscos operacionais.
- Gerar insights executivos.
- Recomendar ações corretivas.
- Permitir consultas em linguagem natural.
- Evoluir sem retrabalho para um ecossistema completo baseado em IA.
