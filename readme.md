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

## Sprint 3

### Inteligência Operacional

- Alertas
- Gargalos
- Insights automáticos

## Sprint 4

### IA Conversacional

- Perguntas em linguagem natural
- Recomendações automáticas
- Resumos executivos

---

# Evoluções Futuras

## Integrações

- Microsoft Teams
- Outlook
- SharePoint
- Microsoft Fabric

## Recursos

- Alertas via Teams
- Relatórios automáticos
- Resumo diário por e-mail
- Análises preditivas
- Forecast de SLA
- Detecção automática de incidentes recorrentes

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