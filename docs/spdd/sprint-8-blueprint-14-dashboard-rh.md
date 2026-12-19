# Blueprint 14 - Dashboard RH

> Status: **Concluído**  
> Sprint: Sprint 8 - Dashboard RH  
> Dependência: Sprint 7 (Blueprint 13) concluída  
> Referência funcional: seção `Sprint 8 – Dashboard RH` do `readme.md`  
> Regra SPDD: nenhuma implementação deste escopo deve começar antes da aprovação explícita deste blueprint.

## 1. Contexto

O README define a Sprint 8 como o painel para controlar admissões, desligamentos e movimentações de funcionários. As categorias funcionais citadas são:

- Novo Funcionário;
- Movimentação de Funcionário;
- Desligamento de Funcionário.

O banco contém `ticket_id`, `data_abertura`, `data_fechamento`, `ultima_atualizacao`, `situacao_nome`, `status_nome`, técnico, categoria, departamento e solicitante. A base atual também contém campos personalizados relacionados a RH, incluindo:

- `Data Admissão`;
- `Criação de E-mail`;
- `Acessos Novo Funcionário`;
- `Equipamento-Software`;
- `Nome Completo`;
- `Matricula`.

Não existe uma estrutura explícita de processo RH que separe etapas Admission, Equipamento, Acessos, Entrega e Conclusão. Não há, por padrão, uma meta de SLA de onboarding nem calendário aprovado.

## 2. Objetivo

Disponibilizar um Dashboard RH para acompanhar chamados de entrada, movimentação e saída de funcionários, com volumes abertos, pendências de equipamento e acessos apoiadas em dados persistidos e uma leitura temporal dos processos RH.

## 3. Escopo proposto

1. Criar `pages/8_RH.py`, acessível no menu lateral como `Dashboard RH`.
2. Aplicar filtros de período, técnico, categoria, prioridade, situação e status.
3. Exibir admissões em aberto, desligamentos pendentes, equipamentos pendentes, acessos pendentes e tempo/SLA de onboarding.
4. Exibir funil admissional, timeline de processos e entradas/saídas por mês.
5. Usar categoria persistida e campos personalizados existentes como evidência auditável.
6. Implementar agregações puras em `services/indicadores.py` e cobri-las com testes.
7. Não alterar o schema, sincronização, chamados ou dados persistidos.

## 4. Fora do escopo

- Criar, editar ou concluir chamados RH automaticamente.
- Inferir admissões, equipamentos ou acessos pelo assunto ou palavras-chave sem regra aprovada.
- Inventar metas, feriados, jornada ou calendário de onboarding.
- Declarar chamado de onboarding como conforme/não conforme sem meta de SLA aprovada.
- Deducir `Equipamentos pendentes` apenas pelo contexto de compra se o campo não estiver disponível no chamado.
- Deducir itens individuais de acesso a partir de texto livre quando não houver valor de `Acessos Novo Funcionário` ou campo equivalente aprovado.
- Alterar os dashboards anteriores ou a classificação do Executivo.
- Persistir agregações derivadas ou novas tabelas.
- Criar integrações com RH, AD, e-mail, compras ou Microsoft 365.

## 5. Coorte temporal

A unidade de análise é um `Ticket.ticket_id` distinto.

O painel terá dois conjuntos relacionados:

1. **Coorte principal:** chamados abertos cuja `data_abertura` pertence ao período selecionado;
2. **Movimentações encerradas:** chamados com `data_fechamento` no período, usados na timeline e nas saídas/entradas mensais.

A classificação de chamado aberto seguirá a regra já usada nas páginas operacionais:

```text
data_fechamento IS NULL
AND situacao_nome não é Finalizado ou Cancelado
```

Chamados fechados continuam sendo elegíveis em leituras mensais relacionadas ao fechamento, mas não entram em KPIs de pendência.

## 6. Categorias RH

Proposta inicial sem correspondência aproximada:

- exatamente `Novo Funcionário` → Admissão;
- exatamente `Movimentação de Funcionário` → Movimentação;
- exatamente `Desligamento de Funcionário` → Desligamento.

Comparação sem distinção de caixa e ignorando espaços nas extremidades.

As variantes reais presentes na base, como `Novo Colaborador` e `Novo Colaborador (Elo Editora)`, não serão incorporadas automaticamente. Elas permanecerão fora da coorte RH até decisão explícita de aliases.

`Sem categoria` não representará categoria RH e não entrará nos KPIs.

## 7. KPIs

### 7.1 Admissões em aberto

Chamados abertos na coorte classificados como `Novo Funcionário`.

### 7.2 Desligamentos pendentes

Chamados abertos na coorte classificados como `Desligamento de Funcionário`.

### 7.3 Equipamentos pendentes

Chamados abertos classificados como admissão ou movimentação que possuem evidência explícita em `Equipamento-Software`.

Proposta operacional:

- campo ausente ou vazio → não evidencia equipamento pendente;
- campo não vazio → demonstra solicitação/requisição registrada;
- enquanto o chamado estiver aberto, o equipamento será contado como pendente;
- ao fechar o chamado, não será contado como pendente atual.

O painel contará chamados com equipamento pendente, não quantidades individuais de notebooks, celulares ou outros itens.

### 7.4 Acessos pendentes

Chamados abertos classificados como admissão que possuem `Acessos Novo Funcionário` não vazio.

O valor persistido será tratado como lista textual observada. O painel poderá mostrar o nome do campo e a quantidade de chamados que o possuem, mas não dividirá sistemas automaticamente por vírgulas sem uma lista explícita aprovada.

### 7.5 SLA de onboarding

Enquanto não houver meta aprovada, a sprint exibirá a métrica descritiva de tempo de onboarding:

```text
tempo aberto = referência - data_abertura
```

Para chamados fechados na seleção:

```text
tempo de resolução = data_fechamento - data_abertura
```

Somente pares válidos serão elegíveis. Chamados sem abertura ou fechamento inválido serão exibidos como dados insuficientes.

Nenhum percentual de SLA será exibido até aprovação de meta, unidade e calendário.

## 8. Visualizações propostas

### 8.1 Funil admissional

Etapas propostas, sem transição histórica inferida:

1. Solicitação registrada;
2. Equipamento pendente;
3. Acessos pendentes;
4. Chamado fechado no período.

Os volumes serão contagens atuais ou contagens da coorte. Nenhuma etapa poderá mostrar número maior que a anterior por efeito de soma; não haverá etapas artificiais.

O funil não será usado para criar uma previsão de conclusão.

### 8.2 Timeline

Timeline por mês de eventos conhecidos:

- eixo X: mês;
- admissões abertas por mês de `data_abertura`;
- desligamentos abertos por mês de `data_abertura`;
- movimentações abertas por mês de `data_abertura`;
- fechamentos por mês de `data_fechamento` para os três tipos.

Meses sem evento receberão zero apenas nas séries mensais; isso não significa que não existam chamados abertos em outros meses.

### 8.3 Entradas e saídas por mês

Barras agrupadas:

- entradas: chamados da categoria `Novo Funcionário` abertos no mês;
- saídas: chamados da categoria `Desligamento de Funcionário` abertos no mês;
- movimentações: categoria correspondente, separadamente;

A entrada/saída efetiva não é inferida pela `Data Admissão` ou pelo título do chamado.

## 9. SLA, metas e dados insuficientes

Esta sprint não aprova automaticamente uma política SLA.

A métrica poderá ser apresentada como:

- tempo médio em dias;
- mediana;
- máximo;
- chamados sem dados suficientes.

Campos possíveis, mas não obrigatórios até validação:

- meta global de onboarding;
- meta por categoria;
- unidade em dias ou horas;
- dias úteis ou corridos;
- jornada e feriados;
- ponto inicial baseado em abertura, `Data Admissão` ou outro campo;
- ponto final baseado em fechamento ou conclusão explícita.

Até essas decisões, não haverá gauge percentual nem semáforo de SLA.

## 10. Layout e experiência

Em desktop:

1. título, descrição da coorte e filtros laterais;
2. cinco cards: admissões em aberto, desligamentos pendentes, equipamentos pendentes, acessos pendentes e tempo médio de onboarding;
3. funil admissional;
4. timeline em largura total;
5. entradas, saídas e movimentações por mês;
6. tabela detalhada recolhida.

Em viewport estreiro, os componentes empilham verticalmente. Valores sem evidência serão rotulados como indisponíveis ou não registrados.

## 11. Arquitetura proposta

```text
pages/8_RH.py
services/indicadores.py
services/rh.py                     # opcional somente se uma camada separada estiver justificada
services/custom_fields.py          # reutilização futura, sem persistência
 tests/test_indicadores.py
 tests/test_rh_dashboard.py
```

Funções puras propostas:

- `rh_cohort`;
- `rh_category_classification`;
- `rh_summary`;
- `rh_distribution`;
- `rh_monthly_timeline`;
- `rh_pending_equipment`;
- `rh_pending_accesses`;
- `rh_onboarding_timing`;
- `rh_ticket_details`.

Os nomes podem ser ajustados no plano de implementação sem alterar o escopo aprovado.

## 12. Testes e critérios de aceitação

Devem ser cobertos:

1. correspondência exata das três categorias RH, sem caixa ou espaços;
2. exclusão de chamados fechados dos KPIs de pendência;
3. exclusão de situações Finalizado e Cancelado;
4. coorte por data de abertura e visualizações por mês de fechamento onde aplicável;
5. equipamentos pendentes somente com campo `Equipamento-Software` não vazio e chamado aberto;
6. acessos pendentes somente com campo `Acessos Novo Funcionário` não vazio e chamado aberto;
7. contagem por chamado, nunca por número de itens dentro de um campo textual;
8. `Data Admissão` não é usada como substituto de data de abertura sem aprovação;
9. tempo de onboarding com pares válidos e dados insuficientes separados;
10. nenhum percentual de SLA antes da aprovação da meta;
11. aliases reais não são adicionados silenciosamente;
12. manutenção dos dashboards anteriores sem regressão.

## 13. Decisões pendentes para aprovação

Antes da implementação, as seguintes decisões precisam ser aprovadas:

1. incluir as variantes `Novo Colaborador` e `Novo Colaborador (Elo Editora)` como aliases de `Novo Funcionário`;
2. considerar `Equipamento-Software` não vazio como evidência suficiente de equipamento pendente;
3. considerar `Acessos Novo Funcionário` não vazio como evidência suficiente de acessos pendentes;
4. contar equipamento e acessos por chamado, não por itens individuais da lista textual;
5. usar período pela data de abertura para o snapshot principal e fechamento para os fechamentos mensais;
6. usar o funil apresentado na seção 8.1 com etapas não históricas;
7. mostrar tempo médio, mediana e máximo de onboarding, sem percentual até haver meta;
8. layout da timeline e da tabela detalhada conforme proposta;
9. criar ou não uma regra de SLA específica nesta mesma sprint.

## 14. Aprovação

Este blueprint foi aprovado explicitamente para implementação. As decisões da seção 13 foram aprovadas integralmente conforme a proposta, sem alterações adicionais neste ciclo SPDD.
