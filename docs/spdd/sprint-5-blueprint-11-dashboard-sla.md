# Blueprint 11 - Dashboard SLA

> Status: **Concluído**  
> Sprint: Sprint 5 - Dashboard SLA  
> Dependência: Sprint 4 (Blueprint 10) concluída  
> Referência funcional: seção `Sprint 5 – Dashboard SLA` do `readme.md`  
> Regra SPDD: nenhuma implementação deste escopo deve começar antes da aprovação explícita deste blueprint.

## 1. Contexto

O README define a Sprint 5 como o painel de controle de cumprimento de SLA, com indicadores de atendimento e resolução, recortes por técnico e categoria, violações e visualizações de gauge, tendência, ranking e categoria.

O banco já possui `data_abertura`, `data_fechamento`, `prazo`, `ultima_atualizacao` e `tempo_resolucao` em `tickets`. A primeira resposta existe como `TicketDetail.first_reply_date`, obtida do detalhe do chamado. Não existe, porém, uma meta de SLA persistida por chamado, categoria, cliente ou contrato. Também não há regra aprovada para dias úteis, feriados, expediente ou pausas.

Assim, os timestamps disponíveis permitem medir tempos transcorridos, mas não permitem declarar um chamado como `SLA_OK` ou `SLA_NOK` sem metas e calendário explicitamente aprovados.

## 2. Objetivo

Criar uma página operacional dedicada para medir e acompanhar o cumprimento de SLA de atendimento e resolução, distinguindo resultados elegíveis, violações e dados insuficientes.

## 3. Escopo proposto

1. Criar `pages/5_SLA.py`, acessível como `Dashboard SLA` no menu lateral.
2. Reutilizar os filtros de período, técnico, categoria, prioridade, situação e status já aprovados.
3. Calcular SLA de atendimento a partir de abertura e primeira resposta.
4. Calcular SLA de resolução a partir de abertura e fechamento.
5. Exibir SLA geral, por técnico e por categoria, violações e itens sem dados suficientes.
6. Exibir gauge, tendência mensal, ranking e visão por categoria.
7. Manter regras puras e testáveis em `services/indicadores.py`.
8. Não alterar schema, sincronização nem dados do TomTicket nesta sprint.

## 4. Fora do escopo

- Inventar metas de SLA, calendário comercial, feriados, jornada, pausas ou exceções contratuais.
- Usar `prazo` como meta de atendimento ou resolução sem aprovação específica.
- Usar `tempo_trabalho`, `tempo_decorrido`, `ultima_atualizacao` ou `status_aplicado_em` como substitutos de primeira resposta/fechamento.
- Histórico de status, tempo em fila ou SLA por etapa.
- Notificações, escalonamento automático ou alteração de chamados.
- Alterar dashboards das Sprints 3 e 4, Performance, Compras ou Gestão de Técnicos.
- Chamadas à API TomTicket na renderização da página ou persistência de percentuais derivados.

## 5. Dados disponíveis e elegibilidade

| Métrica | Início | Fim | População elegível |
|---|---|---|---|
| SLA Atendimento | `Ticket.data_abertura` | `TicketDetail.first_reply_date` | ambos preenchidos e primeira resposta igual ou posterior à abertura |
| SLA Resolução | `Ticket.data_abertura` | `Ticket.data_fechamento` | ambos preenchidos e fechamento igual ou posterior à abertura |

`tempo_resolucao` não será fonte primária: sua unidade e regra de formação não estão descritas como SLA no README. A diferença entre timestamps será a fonte auditável de tempo transcorrido.

Casos com data ausente ou término anterior à abertura são `Dados insuficientes`; não entram no denominador e aparecem em contagem separada. Chamados abertos sem primeira resposta não são automaticamente violação: a regra para avaliação de chamados em curso requer validação.

### Período proposto

- Atendimento: incluir chamados cuja `first_reply_date` esteja no período selecionado.
- Resolução: incluir chamados cuja `data_fechamento` esteja no período selecionado.
- Chamados em curso: incluir abertos no conjunto filtrado apenas se a regra específica da seção 12 for aprovada.

Isso impede atribuir uma resolução de dezembro à tendência de novembro apenas pela data de abertura.

## 6. Metas e calendário — bloqueador de cálculo

O README pede `SLA meta`, mas o modelo atual não possui esse campo nem valores para atendimento e resolução. Antes da implementação, é obrigatório aprovar:

1. meta de atendimento;
2. meta de resolução;
3. unidade em horas ou minutos;
4. horas corridas ou úteis; se úteis, jornada, dias de trabalho, fuso e feriados;
5. escopo das metas: global, por prioridade, categoria, cliente/contrato ou outro.

### Proposta de configuração

Criar `config/sla.py`, sem mudança de schema, contendo metas explícitas por chave aprovada. A precedência proposta é `prioridade + categoria` → `prioridade` → `categoria` → global. Nenhum valor padrão será inserido silenciosamente. Sem meta aplicável, o chamado é `Sem meta` e fica fora dos percentuais.

## 7. Regras de cálculo propostas

```text
tempo_atendimento = primeira_resposta - data_abertura
tempo_resolucao = data_fechamento - data_abertura

SLA_OK  = tempo_medido <= meta_aplicável
SLA_NOK = tempo_medido > meta_aplicável
SLA %   = SLA_OK / (SLA_OK + SLA_NOK) * 100
```

- igualdade com a meta é `SLA_OK`;
- `Sem meta` e `Dados insuficientes` não entram em `SLA_OK + SLA_NOK`;
- denominador zero exibe `Indisponível`, nunca `0%` ou `100%`;
- metas visuais do README: Atendimento `>95%` e Resolução `>95%`;
- proposta visual: verde acima de 95%, amarelo de 90% a 95% inclusive, vermelho abaixo de 90%.

## 8. KPIs

### SLA Atendimento e SLA Resolução

Cada percentual deve exibir também `OK / avaliados`, tornando o denominador auditável. Atendimento e resolução têm populações e denominadores independentes.

### SLA por Técnico

Agrupar pelo técnico atual do ticket, com o aviso de que ele não é necessariamente quem respondeu ou resolveu, pois essa autoria histórica não está disponível. Ausências ficam em `Sem técnico`.

### SLA por Categoria

Agrupar por `categoria_nome`, usando `Sem categoria` para ausências, e apresentar atendimento e resolução separadamente.

### Violações

Exibir quatro totais distintos:

- violações de atendimento;
- violações de resolução;
- sem meta aplicável;
- dados insuficientes.

Falta de dados ou meta não será reportada como violação.

## 9. Visualizações propostas

### Gauge SLA

Dois gauges independentes, Atendimento e Resolução, com percentual, `OK / avaliados`, linha de meta visual e estado `Indisponível`. Não haverá média única que misture os dois SLAs.

### Tendência SLA

Série mensal com duas linhas. Atendimento usa o mês da primeira resposta e resolução o mês do fechamento. Meses sem denominador ficam nulos, não `0%`.

### Ranking SLA

Tabela por técnico com SLA de atendimento/resolução, respectivos denominadores, violações e itens sem meta. Ordenação proposta: menor SLA de resolução, menor SLA de atendimento e maior número de violações. Técnicos sem avaliações aparecem ao final como `Indisponível`.

### SLA por Categoria

Barras agrupadas por categoria para atendimento e resolução. Tooltip deve mostrar denominador; não haverá barra artificial onde não existir avaliação.

## 10. Layout e detalhamento

Em desktop:

1. título, data de referência e filtros;
2. gauges de Atendimento e Resolução;
3. cards de violações, sem meta e dados insuficientes;
4. tendência mensal;
5. ranking por técnico e barras por categoria;
6. tabela de detalhamento, se aprovada.

Em viewport estreito, os componentes empilham sem sobreposição ou scroll horizontal. Cores não serão a única indicação de estado: cards, gauges e tooltips terão rótulo textual.

Tabela proposta por chamado: protocolo, técnico, categoria, abertura, primeira resposta, fechamento, tempo medido, meta, resultado e motivo de indisponibilidade.

## 11. Arquitetura, testes e aceitação

Arquivos previstos:

```text
config/sla.py
pages/5_SLA.py
services/indicadores.py
tests/test_indicadores.py
tests/test_sla_dashboard.py
```

Testes unitários previstos:

- igualdade entre tempo e meta resulta em `SLA_OK`; duração maior resulta em `SLA_NOK`;
- meta ausente, timestamps ausentes e ordem temporal inválida ficam fora do denominador;
- percentual usa exatamente `OK / (OK + NOK)` e trata denominador zero;
- séries mensais usam primeira resposta para atendimento e fechamento para resolução;
- filtros, técnicos e categorias aplicam-se uniformemente;
- recortes preservam `Sem técnico` e `Sem categoria`;
- chamados abertos seguem a regra aprovada, sem violação presumida;
- gráficos, ranking e estados vazios não lançam exceção.

Critérios de aceitação:

- metas, calendário e timestamps-fonte são explícitos e configuráveis;
- ausência de dado ou meta não vira conformidade nem violação;
- atendimento e resolução possuem denominadores separados e auditáveis;
- as quatro visualizações do README estão disponíveis;
- a página não escreve no banco nem infere histórico ou autoria inexistente.

## 12. Decisões validadas

1. Meta global de Atendimento: 4 horas.
2. Meta global de Resolução: 72 horas.
3. Contagem em horas corridas.
4. Chamados abertos sem primeira resposta ou fechamento: `Em curso`, fora do denominador e sem violação automática.
5. `first_reply_date` e `data_fechamento` são as fontes aprovadas; as coortes usam, respectivamente, primeira resposta e fechamento.
6. O ranking usa o técnico atual, com a limitação descrita na seção 8.
7. Metas ficam em `config/sla.py`, sem mudança de schema; nesta versão são globais.
8. `prazo` não é usado como meta de SLA.
9. A tabela de detalhamento integra a primeira versão.
10. Mantém-se meta visual estrita `>95%`, com faixas verde acima de 95%, amarela de 90% a 95% e vermelha abaixo de 90%.

## 13. Aprovação

Blueprint aprovado. As decisões da seção 12 foram validadas e a implementação da Sprint 5 foi concluída.
