# Blueprint 02 — Detalhes, campos personalizados e interações

> Status: **Aprovado para implementação**  
> Sprint: Sprint 1 — integração TomTicket e persistência SQLite  
> Dependência: blueprint aprovado da Sprint 1  
> Regra SPDD: nenhuma implementação deste escopo deve começar antes da aprovação explícita deste blueprint.

## 1. Contexto

O endpoint de listagem `GET /v2.0/ticket/list` não documenta os valores dos campos personalizados de cada chamado nem as respostas individuais. Esses dados são necessários para classificar chamados como Infra ou Sistemas e medir a atividade de atendimento.

A documentação oficial descreve um endpoint de detalhes por chamado que fornece esses dados:

```text
GET https://api.tomticket.com/v2.0/ticket/detail?ticket_id={ticket_id}
```

O `ticket_id` deve ser tratado como texto: os identificadores observados podem ser hashes alfanuméricos.

## 2. Evidências da documentação oficial

Referências consultadas:

- [API TomTicket](https://tomticket.tomticket.com/kb/api)
- [Consultar Chamados](https://tomticket.tomticket.com/kb/chamados-api/consultar-chamados)
- [Consultar Chamado — Individualmente](https://tomticket.tomticket.com/kb/chamados-api/consultar-chamado-individualmente)
- [Consultar Campos Personalizados — Chamados](https://tomticket.tomticket.com/kb/campos-personalizados-api/consultar-campos-personalizados-chamados)
- [Introdução à API e limite de consultas](https://tomticket.tomticket.com/kb/introducao)

### Listagem de chamados

- Rota: `GET /v2.0/ticket/list`.
- A listagem é paginada, com até 50 chamados por página.
- O filtro `last_update_ge` permite sincronização incremental em janelas de até 90 dias.
- A documentação da resposta da listagem não descreve `custom_fields`, `replies` ou a lista histórica `status`.

### Detalhe individual do chamado

- Rota: `GET /v2.0/ticket/detail`.
- Parâmetro obrigatório: `ticket_id` (string).
- Parâmetros opcionais:
  - `show_stopwatch=1`: inclui horários cronometrados.
  - `show_staggered_tickets=1`: inclui chamados escalonados.
  - `show_tags=1`: inclui tags vinculadas.

O detalhe documenta, entre outros:

- `custom_fields.open`, `custom_fields.closed` e `custom_fields.evaluation`. Cada item contém `id`, `label` e `value`.
- `replies`: respostas de clientes e atendentes, com `id`, `sender_type` (`C` cliente, `A` atendente), mensagem, remetente, data, intervalo de trabalho e anexos.
- `status`: histórico com identificador e descrição do status, data de aplicação, mensagem e dados de início/fim, incluindo atendente e data.
- `first_reply_date`, que informa a data da primeira resposta, mas não substitui a lista de respostas para contagem de interações.
- `parent_ticket_id` e, quando solicitado, `staggered`, para relação com chamados escalonados.
- `stopwatch`, quando solicitado.

### Catálogo de campos personalizados

O endpoint `GET /v2.0/custom_field/ticket/list` lista as definições dos campos (identificador, rótulo, tipo, opções e contextos de uso). Ele complementa o detalhe, mas não fornece os valores preenchidos em cada chamado.

## 3. Objetivo

Complementar a sincronização da Sprint 1 para coletar e persistir:

1. Valores de campos personalizados para classificar chamados.
2. Respostas de clientes/usuários e atendentes/agentes, identificando o remetente e a data/hora de cada interação.
3. Relações de escalonamento, quando presentes.
4. Somente os campos normalizados necessários; não armazenar o payload bruto do detalhe.

## 4. Escopo proposto

1. Buscar a lista paginada de chamados.
2. Para cada chamado recebido pela listagem cuja criação seja igual ou posterior à data mínima configurada, consultar `ticket/detail` usando seu `ticket_id`.
3. Solicitar somente `show_staggered_tickets=1`; não solicitar tags nem cronometragens.
4. Sincronizar o catálogo de campos personalizados de chamados.
5. Normalizar e persistir valores personalizados, metadados mínimos das respostas e relações de chamados escalonados.
6. Atualizar os dados detalhados do chamado a cada sincronização em que ele volte a ser retornado pela listagem e esteja dentro da data mínima.
7. Respeitar o limite documentado da API: no máximo 3 requisições por segundo, considerando todos os endpoints.
8. Registrar falhas por chamado e impedir que uma execução incompleta seja reportada como sucesso integral.

## 5. Fora do escopo

- Implementar dashboard, classificação analítica final, indicadores ou visualizações.
- Criar métricas para mudanças de status nesta etapa.
- Baixar ou arquivar o conteúdo binário de anexos.
- Persistir o payload bruto do detalhe, conteúdo das respostas ou anexos.
- Criar respostas ou comentários na API.
- Recuperar eventos de auditoria que não estejam documentados na resposta de detalhe.
- Consultar detalhes de todos os chamados continuamente quando não houver indicação de atualização.

## 6. Arquitetura e fluxo propostos

```text
ticket/list (paginado)
        |
        +--> se criação >= data mínima --> ticket/detail
                                            |
                                 +----------+----------+
                                 |                     |
                         campos personalizados     replies
                                 |                     |
                                 +----------+----------+
                                            |
                                  persistência SQLAlchemy
```

### Carga inicial

1. Obter as páginas de `ticket/list`.
2. Consultar o detalhe dos chamados cuja `creation_date` seja igual ou posterior a `TOMTICKET_DETAIL_START_DATE`.
3. Persistir os dados resumidos e detalhados normalizados em transação por chamado.
4. Registrar sucesso/falha por execução e contadores de detalhes consultados.

### Carga incremental

1. Consultar `ticket/list` com `last_update_ge`, respeitando a janela máxima de 90 dias.
2. Consultar o detalhe somente dos chamados retornados por essa consulta cuja `creation_date` seja igual ou posterior à data mínima configurada.
3. Substituir a fotografia dos campos personalizados e das respostas do respectivo chamado pelos dados mais recentes.
4. Atualizar a referência incremental somente se todos os detalhes exigidos para aquela execução tiverem sido obtidos e persistidos.

Uma falha de detalhe não deve apagar a fotografia anteriormente armazenada daquele chamado. O blueprint propõe marcar a execução como incompleta/falha e permitir nova tentativa na próxima execução.

## 7. Modelo de dados proposto

As tabelas atuais de tickets, técnicos, categorias e `sync_runs` permanecem. Acrescentar:

### `custom_field_definitions`

- `field_id`: texto, identificador da API.
- `label`: texto.
- `type`: inteiro ou texto normalizado.
- `options_json`: texto JSON opcional.
- `operation_json`: texto JSON opcional com etapas em que o campo se aplica.
- `atualizado_em`: datetime.

### `ticket_custom_field_values`

- `ticket_id`: texto, chave estrangeira para `tickets`.
- `field_id`: texto.
- `contexto`: texto restrito a `open`, `closed` ou `evaluation`.
- `label`: texto conforme retorno do detalhe.
- `value`: texto, preservado sem conversão destrutiva.
- `atualizado_em`: datetime.
- Chave única proposta: `(ticket_id, field_id, contexto)`.

Os três contextos são mantidos separadamente porque um mesmo campo pode aparecer em etapas diferentes do ciclo de vida do chamado. A regra de classificação usa os IDs confirmados na seção 8 e o valor `Sim`.

### `ticket_replies`

- `reply_id`: texto, identificador único da resposta na API.
- `ticket_id`: texto, chave estrangeira para `tickets`.
- `sender_type`: texto (`C` ou `A`).
- `date`: datetime.
- Não armazenar o texto da resposta, nome do remetente nem anexos.

### `ticket_details`

- `ticket_id`: texto, chave primária e chave estrangeira para `tickets`.
- `first_reply_date`: datetime opcional.
- `parent_ticket_id`: texto opcional.
- Relações escalonadas: tabela associativa com `ticket_id`, `staggered_ticket_id`, `protocol` e `subject`, se retornados.
- `consultado_em`: datetime.

Não persistir a lista de status, tags ou cronometragens nesta etapa. O estado atual e a situação principal continuam disponíveis na listagem geral.

### Configuração

Adicionar a variável de ambiente:

- `TOMTICKET_DETAIL_START_DATE`: data ISO `YYYY-MM-DD`; padrão inicial `2026-01-01`.

Chamados criados antes dessa data continuam sincronizados pela listagem, mas não terão consulta ao endpoint de detalhe.

## 8. Regras de atualização e contagem

- Respostas existentes serão atualizadas/inseridas pela chave remota `reply_id`; persistir somente `reply_id`, `ticket_id`, `sender_type` e `date`.
- `sender_type=C` será identificado como cliente/usuário e `sender_type=A` como atendente/agente.
- Cada item de `replies` conta como uma interação. A data/hora armazenada será a `date` retornada pela API.
- Mudanças de status não terão métrica separada nesta etapa.
- `first_reply_date` será armazenada como data da primeira resposta; não será usada para calcular a quantidade de interações.
- Chamados escalonados serão relacionados por seus identificadores e não serão contados como respostas/interações.
- Os campos personalizados serão avaliados pelos IDs confirmados abaixo. Os indicadores Infra e Sistema são independentes; ambos podem ser verdadeiros.

### Regras de classificação confirmadas

- Tipo Infra: `id=57b34346b2d53ddde5cce3517e302655`, `label=Tipo Infra`, valor `Sim`.
- Tipo Sistema: `id=a2f82c81cd0878f01f40878754641372`, `label=Tipo Sistema`, valor `Sim`.
- Procurar os campos nos contextos `open`, `closed` e `evaluation`; não inferir uma classificação quando o valor não for `Sim`.

## 9. Robustez e limites da API

- O token continuará sendo enviado no cabeçalho `Authorization: Bearer <token>` conforme decisão confirmada para o ambiente.
- A taxa de chamadas será limitada globalmente a 3 requisições por segundo, incluindo listagem, detalhe e catálogo.
- O detalhe exige um chamado por request; o custo da carga será uma chamada adicional para cada chamado elegível, além das chamadas paginadas.
- Timeout, erros HTTP, payload inválido e resposta de negócio com `error=true` deverão resultar em erro explícito e execução não integral.
- A sincronização de cada detalhe e suas tabelas relacionadas deverá ser atômica.
- Nenhum segredo, conteúdo de token ou dado sensível deve aparecer nos logs.
- Não armazenar conteúdo das mensagens, payload bruto de detalhe ou anexos. O payload bruto da listagem geral permanece conforme o blueprint original da Sprint 1.

## 10. Testes e critérios de aceitação

### Testes

- Requisição de detalhe recebe `ticket_id` alfanumérico e `show_staggered_tickets=1`, sem enviar `show_stopwatch` ou `show_tags`.
- Chamados anteriores à data mínima configurada não geram chamadas ao endpoint de detalhe.
- Normalização de valores de campos em `open`, `closed` e `evaluation`.
- Normalização de respostas em interações com tipo de remetente e data/hora.
- Normalização de dados de chamados escalonados.
- Upsert idempotente de interações e substituição transacional dos campos personalizados.
- Campo personalizado ou interação removida na origem não permanece como dado atual após sincronização bem-sucedida.
- Falha de um detalhe preserva dados existentes daquele ticket e impede status de sucesso integral.
- Limite de até 3 chamadas API por segundo é respeitado.
- Sincronização incremental consulta detalhes apenas para tickets retornados pela listagem incremental e criados a partir da data mínima configurada.

### Critérios de aceitação

- Chamados anteriores à data mínima configurada são excluídos da consulta detalhada, sem deixar de ser sincronizados pela listagem.
- Os valores personalizados ficam disponíveis localmente por ticket, ID de campo e contexto, e permitem marcar Infra e Sistema pelos IDs/valor confirmados.
- Interações ficam persistidas por ticket, com data/hora e tipo de remetente; a contagem pode ser separada entre usuário/cliente e agente/atendente.
- O payload bruto de detalhe e o conteúdo das respostas não são persistidos.
- A sincronização respeita rate limit, registra falhas e não apaga snapshot válido em caso de falha de detalhe.

## 11. Decisões registradas nesta revisão

1. Cada resposta será uma interação, armazenando data/hora e tipo de remetente para identificar usuário/cliente (`C`) ou agente/atendente (`A`).
2. Mudanças de status não terão métrica separada neste momento.
3. Infra: ID `57b34346b2d53ddde5cce3517e302655`, label `Tipo Infra`, valor `Sim`.
4. Sistema: ID `a2f82c81cd0878f01f40878754641372`, label `Tipo Sistema`, valor `Sim`.
5. Consultar detalhe para todos os chamados da listagem criados a partir da data mínima configurada, inicialmente `2026-01-01`.
6. A data mínima será configurável por `TOMTICKET_DETAIL_START_DATE` no `.env`.
7. Solicitar `show_staggered_tickets=1`; não solicitar `show_stopwatch` nem `show_tags`.
8. Não persistir payload bruto do detalhe nem conteúdo de mensagens; manter o payload bruto da listagem geral conforme o blueprint original.

As decisões acima foram informadas pelo responsável e incorporadas nesta versão aprovada.

## 12. Aprovação

Este blueprint atualizado foi aprovado explicitamente para implementação.

A aprovação explícita foi registrada. Alterações adicionais neste escopo deverão seguir um novo ciclo de revisão SPDD.
