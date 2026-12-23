# Blueprint 15 - Dashboard Compras

> Status: **Concluído**  
> Sprint: Sprint 9 - Dashboard Compras  
> Dependência: Sprint 8 (Blueprint 14) concluída  
> Referência funcional: seção `Sprint 9 – Dashboard Compras` do `readme.md`  
> Regra SPDD: nenhuma implementação deste escopo deve começar antes da aprovação explícita deste blueprint.

## 1. Contexto

O README define a Sprint 9 como o painel operacional para controlar o principal gargalo de compras. As fases citadas são:

- Cotação;
- Pool de Compras;
- Wise;
- Compra Efetivada;
- Recebido;
- Entrega.

A base já possui dados úteis para uma primeira versão sem ampliar o schema:

- `tickets.data_abertura`, `tickets.data_fechamento`, `tickets.prazo`;
- `tickets.status_nome`, `tickets.status_aplicado_em`, `tickets.ultima_atualizacao`;
- `tickets.situacao_nome`, `tickets.tecnico_nome`, `tickets.categoria_nome`;
- categoria persistida `Orçamento/Indicação para compra`;
- status observados `Compras - 1 Especificação Técnica` até `Compras - 8 Entrega`;
- status complementar observável `Preparação - Aguarda Entrega de Máquina Nova`.

A página `pages/3_Compras.py` já existe e foi criada em uma sprint anterior. Este blueprint a endurece e completa para o escopo da Sprint 9, em vez de criar uma página duplicada.

A atualização do status por sincronização permite construir histórico incremental a partir desta sprint. O banco não possui, porém, o histórico anterior à ativação dessa coleta. Por isso, o histórico será iniciado pela primeira observação persistida e não fará alegações retroativas sobre fases anteriores.

## 2. Objetivo

Entregar um Dashboard Compras que permita acompanhar volumes abertos, vencimentos, aging, tempo atual por fase e distribuição dos chamados em um fluxo executivo auditável, sem alterar o TomTicket ou inventar metas não aprovadas.

## 3. Escopo proposto

1. Evoluir `pages/3_Compras.py` e mantê-lo no menu lateral como `Compras`.
2. Aplicar filtros de período, técnico, categoria, prioridade, situação e status.
3. Exibir compras em aberto, compras vencidas, aging médio, tempo médio por fase e chamadas sem atualização.
4. Exibir kanban textual por fase atual, funil executivo, aging por faixa e tempo por fase.
5. Mostrar uma tabela detalhada com protocolo, assunto, categoria, responsável, prioridade, situação, status, fase, abertura, prazo, última atualização e fechamento.
6. Centralizar cálculos puros em `services/indicadores.py` e cobrir as regras com testes.
7. Usar apenas dados SQLite já persistidos e dependências existentes.
8. Opcionalmente, registrar histórico incremental de mudanças de status em uma tabela auxiliar aprovada.

## 4. Fora do escopo

- Criar, aprovar, editar ou concluir compras no TomTicket.
- Integrar ERP, fornecedores, Wise, Microsoft 365, e-mail ou mensagens.
- Criar histórico artificial de fases.
- Persistir agregações derivadas ou novas tabelas.
- Prever entregas ou calcular probabilidade de atraso.
- Exportar PDF/Excel.
- Alterar os dashboards anteriores.
- Criar SLA financeiro, meta de compra ou calendário útil sem decisão separada.
- Converter assunto em evidência definitiva de compra sem aprovação.
- Usar texto livre de campo personalizado para construir fases individuais.

## 5. Coorte de compras

A unidade de análise é um `Ticket.ticket_id` distinto.

O conjunto principal será composto por chamados abertos elegíveis ao período:

```text
data_fechamento IS NULL
AND situação não é Finalizado ou Cancelado
AND data_abertura dentro do período selecionado
```

Um chamado será considerado compra apenas por evidência persistida explícita:

- categoria igual a `Orçamento/Indicação para compra`; ou
- status iniciado por `Compras - `; ou
- status exatamente `Preparação - Aguarda Entrega de Máquina Nova`.

Comparação sem distinção de caixa e ignorando espaços nas extremidades.

Chamados fechados poderão aparecer em uma contagem separada do período pelo `data_fechamento`, mas não entrarão nos indicadores de compras em aberto, vencidas ou aging atual.

O assunto não será usado como regra principal nesta sprint. Variantes por assunto continuam fora da coorte até uma aprovação explícita de configuração.

## 6. Fases

| Fase | Evidência | Observação |
|---|---|---|
| Especificação Técnica | `status_nome` inicia `Compras - 1 ` | fase observada no banco |
| Cotação | `status_nome` inicia `Compras - 2 ` | fase citada no README |
| Wise / Solicitação de Compra | `status_nome` inicia `Compras - 3 ` | o README cita `Wise` |
| Pool de Compras | `status_nome` inicia `Compras - 4 ` | fase citada no README |
| Compra Efetivada | `status_nome` inicia `Compras - 5 ` | fase citada no README |
| Recebido | `status_nome` inicia `Compras - 6 ` | fase citada no README |
| Preparação / Instalação | `status_nome` inicia `Compras - 7 ` | fase observada no banco |
| Entrega | `status_nome` inicia `Compras - 8 ` ou status complementar de aguardando entrega | fase citada no README |
| Sem fase definida | sem correspondência aprovada | não é inferida por assunto |

Regras:

- status não reconhecido não recebe uma fase de compra por palavras-chave;
- a correspondência usa o prefixo completo do status persistido;
- o status atual é a única fonte da fase atual;
- chamadas fechadas não recebem fase histórica retrospectiva.

## 7. Histórico incremental de fases

A sugestão de persistir cada mudança de fase é tecnicamente viável e pode eliminar a principal lacuna atual de forma controlada.

Proposta mínima:

```text
purchase_status_history (
  ticket_id,
  status_from,
  status_to,
  phase_from,
  phase_to,
  changed_at,
  observed_at,
  source
)
```

Regras:

- criar/atualizar o registro somente quando `status_nome` ou `status_id` mudar;
- preferir `status_aplicado_em` da API como `changed_at` quando disponível;
- usar a data/hora de sincronização como `observed_at` em todos os registros;
- não gerar registros duplicados para o mesmo par chamado/status/data;
- não preencher o passado retrospectivamente;
- para o primeiro sincronismo após a implantação, registrar o status atual como estado inicial conhecido, sem afirmar que foi o momento real da mudança;
- armazenar status bruto e fase normalizada;
- manter a tabela auxiliar separada dos chamados e do dashboard.

Viabilidade:

- impacto moderado: nova model, criação automática via `Base.metadata.create_all`, alteração do upsert e sincronização;
- o projeto já usa SQLite e tabela auxiliar com histórico de contexto;
- a implementação pode ser incremental e coberta por testes;
- ela não recupera automaticamente históricos existentes ou chamadas que deixaram de ser sincronizadas;
- sincronizações parciais podem observar mudanças com atraso, portanto o painel deve indicar `observado em` sem confundir com `mudança real em`.

Recomendação: incluir o histórico incremental nesta sprint somente como base auditável para o Kanban e tempo acumulado futuro. Não mudar retroativamente resultados anteriores à implantação e não declarar histórico completo.

## 8. Data de referência e métricas

A data de referência será `date.today()` no ambiente local. Dias corridos serão usados até haver meta ou calendário aprovado.

```text
age = data de referência - data_abertura
tempo em fase = data de referência - status_aplicado_em
tempo sem atualização = data de referência - ultima_atualizacao
```

Regras comuns:

- comparar partes da data, sem levar horário em conta;
- excluir pares inválidos ou datas futuras da métrica específica;
- não confundir age, prazo, tempo de resolução e tempo de trabalho;
- zero dias é permitido quando abertura ou aplicação ocorreu na referência;
- chamado fechado não entra em métricas atuais.

## 9. KPIs

### 9.1 Compras em aberto

Quantidade de chamados distintos da coorte de compras que estão abertos.

### 9.2 Compras vencidas

Chamado aberto considerado vencido quando:

```text
prazo IS NOT NULL
AND prazo < início da data de referência
```

Chamados sem `prazo` não serão contados como vencidos nem conformes. Serão mostrados como dados insuficientes.

### 9.3 Aging médio

Média de `age` em dias entre os chamados abertos da coorte. Nenhuma faixa de criticidade será criada sem metas aprovadas.

Faixas propostas para visualização, não como semáforo:

- 0-7 dias;
- 8-15 dias;
- 16-30 dias;
- 31-60 dias;
- >60 dias.

### 9.4 Tempo médio por fase

Para cada fase:

```text
tempo em fase = referência - status_aplicado_em
```

Exibir quantidade elegível, média e mediana em dias. Chamados sem `status_aplicado_em`, com data futura ou com fase `Sem fase definida` ficarão fora da média.

Essa métrica descreve o tempo desde a última aplicação conhecida da fase atual; não representa tempo acumulado.

### 9.5 Sem atualização há 7+ dias

Usar `ultima_atualizacao` como evidência conhecida. Um chamado será incluído quando não houver evidência válida em pelo menos 7 dias corridos.

Sem evidência utilizável de atualização, o chamado será mostrado como `Dados insuficientes`, não como sem atualização confirmada.

## 10. Visualizações propostas

### 10.1 Kanban executivo

Exibição em cartões ou colunas por fase atual:

- Especificação Técnica;
- Cotação;
- Wise / Solicitação de Compra;
- Pool de Compras;
- Compra Efetivada;
- Recebido;
- Preparação / Instalação;
- Entrega;
- Sem fase definida.

Como o banco não possui histórico de ordem ou transição, o Kanban representa a distribuição atual, não um fluxo com movimentação persistida.

### 10.2 Funil

Representação das fases citadas no README, sem inventar números intermediários:

1. Cotação;
2. Pool de Compras;
3. Wise;
4. Compra Efetivada;
5. Recebido;
6. Entrega.

O funil mostrará os volumes atuais por fase, mas não será usado para afirmar conversão histórica entre etapas.

### 10.3 Aging

Gráfico de barras ou histograma pelas faixas da seção 8.3. Chamados com abertura ausente ou inválida ficam fora do gráfico e são reportados como dados insuficientes.

### 10.4 Tempo por etapa

Barras com tempo médio por fase atual e tabela adjacente com quantidade, mediana e máximo. Fases sem evidência não recebem barra.

## 11. Layout e experiência

Em desktop:

1. título, descrição da coorte e filtros laterais;
2. cinco cards: compras em aberto, vencidas, aging médio, tempo médio por fase e sem atualização;
3. kanban executivo;
4. funil e aging lado a lado;
5. tempo por fase;
6. tabela detalhada recolhida.

Em viewport estreito, os componentes empilham verticalmente sem scroll horizontal artificial.

Valores sem evidência serão apresentados como `Indisponível`, `Sem fase definida`, `Sem prazo` ou `Dados insuficientes`, conforme a métrica.

## 12. Arquitetura proposta

```text
pages/3_Compras.py
services/indicadores.py
config/compras.py
database/models.py              # opcional: tabela auxiliar de histórico
jobs/sync_tomticket.py          # opcional: observação incremental de status
tests/test_indicadores.py
 tests/test_purchases_dashboard.py
```

Funções puras propostas ou equivalentes:

- `is_purchase_ticket`;
- `purchase_phase`;
- `purchase_distribution`;
- `purchase_cohort`;
- `purchase_summary`;
- `purchase_aging_distribution`;
- `purchase_phase_timing`;
- `purchase_ticket_details`.

Os nomes podem ser ajustados no plano de implementação sem alterar o escopo aprovado.

## 13. Testes e critérios de aceitação

Devem ser cobertos:

1. correspondência exata da categoria de compras;
2. correspondência dos prefixos e status complementares aprovados;
3. exclusão de chamados fechados das pendências atuais;
4. exclusão de situações `Finalizado` e `Cancelado` da coorte aberta;
5. coorte por data de abertura e fechamentos por data de fechamento;
6. classificação das oito fases sem inferência por assunto;
7. vencimento correto apenas com prazo anterior à referência e chamado aberto;
8. data futura ou ausência de prazo não vira vencida;
9. age em dias corridos com pares válidos e dados insuficientes separados;
10. tempo em fase baseado em `status_aplicado_em`, sem afirmar histórico acumulado;
11. sem atualização contabilizada por chamada distinta;
12. manutenção dos dashboards anteriores sem regressão;
13. dados vazios mostram estados informativos e não números artificiais;
14. nenhuma meta de SLA ou calendário útil é criado sem aprovação;
15. histórico incremental não duplica mudanças e não cria retroação fictícia;
16. tempo acumulado só aparece após existir base histórica observada.

## 14. Decisões pendentes para aprovação

Análise das quatro decisões adicionais solicitadas:

- **Histórico incremental:** recomendado implementar nesta sprint. O ganho é real, mas o histórico só começa na implantação; não é possível reconstruir fases passadas com os dados atuais.
- **Assunto como evidência:** não recomendado nesta sprint. Assuntos ambíguos podem aumentar falsos positivos. Se necessário, definir uma lista explícita de palavras-chave e testes aprovados; não usar correspondência livre automática.
- **Dias úteis:** não recomendado sem calendário aprovado. Dias úteis exigem definição de horário comercial, feriados e jornadas. Mantém-se dias corridos nesta versão.
- **SLA de compras:** não recomendado definir agora sem metas aprovadas. É necessário aprovar limite por fase ou global, unidade, prazo e calendário antes de desenhar semáforo/gauge.

Antes da implementação, as seguintes decisões precisam ser aprovadas:

1. evoluir `pages/3_Compras.py` em vez de criar uma página `9_Compras.py`;
2. usar evidência explícita por categoria/status e não inferir compras pelo assunto;
3. manter a categoria `Orçamento/Indicação para compra` como coorte de compras;
4. incluir os status de Especificação Técnica e Preparação / Instalação além das seis fases citadas no README;
5. considerar vencimento apenas por `prazo` anterior à data de referência;
6. usar dias corridos nesta primeira versão, sem calendário útil ou feriados;
7. não declarar SLA de compras nesta sprint até aprovação de meta, unidade e calendário;
8. usar `status_aplicado_em` como tempo atual da fase até existir histórico incremental suficiente;
9. registrar histórico incremental em tabela auxiliar, sem reconstruir o passado;
10. não declarar tempo acumulado histórico enquanto a tabela não tiver eventos observados suficientes;
11. layout das visualizações da seção 10;
12. manter o assunto apenas como coluna da tabela detalhada, sem classificação automática.

## 15. Aprovação

Este blueprint foi aprovado explicitamente para implementação e concluído em 22/12/2026. Foram entregues a classificação por categoria/status, a persistência incremental de mudanças de status, dias corridos nesta primeira versão e a ausência de SLA de compras neste ciclo. Assunto não foi usado como evidência automática nesta sprint.
