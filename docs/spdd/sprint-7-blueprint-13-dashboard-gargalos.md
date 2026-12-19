# Blueprint 13 - Dashboard Gargalos

> Status: **Proposto**  
> Sprint: Sprint 7 - Dashboard Gargalos  
> Dependência: Sprint 6 (Blueprint 12) concluída  
> Referência funcional: seção `Sprint 7 – Dashboard Gargalos` do `readme.md`  
> Regra SPDD: nenhuma implementação deste escopo deve começar antes da aprovação explícita deste blueprint.

## 1. Contexto

O README define a Sprint 7 como uma visão operacional para identificar bloqueios em chamados abertos. Os status críticos definidos são Stand-by, Dependência de Terceiros, Aguarda Cliente, Compras e Em andamento.

O banco já persiste os campos atuais `status_nome`, `status_aplicado_em`, `situacao_nome`, `ultima_atualizacao`, `data_abertura`, `data_fechamento`, técnico, categoria, prioridade e situação. Os campos `status_aplicado_em` e `ultima_atualizacao` permitem medir o tempo atual de permanência em um status e a atualização mais recente conhecida, mas não fornecem o histórico completo de todas as passagens por status.

## 2. Objetivo

Disponibilizar um Dashboard Gargalos para identificar chamados abertos bloqueados ou estagnados, medir seu tempo em cada status crítico e destacar as maiores concentrações de gargalos, sem alterar chamados ou inventar estados históricos não disponíveis.

## 3. Escopo proposto

1. Criar `pages/7_Gargalos.py`, acessível no menu lateral como `Dashboard Gargalos`.
2. Aplicar filtros reutilizáveis de período, técnico, categoria, prioridade, situação e status.
3. Exibir Índice de Gargalo, tempo médio por status crítico, chamados sem atualização e chamados parados há mais de 15 dias.
4. Exibir funil operacional, tempo por status e ranking de gargalos.
5. Implementar agregações puras e testáveis em `services/indicadores.py`.
6. Usar apenas dados SQLite já persistidos e dependências existentes.

## 4. Fora do escopo

- Criar ou alterar status, situações ou chamados no TomTicket.
- Inferir históricos de status a partir de textos, payloads antigos ou mensagens.
- Criar nova tabela ou persistir indicadores derivados.
- Alterar os dashboards das Sprints anteriores.
- Notificações, escalonamento automático, atribuição ou ações em lote.
- Previsão de resolução, probabilidade de atraso ou inteligência preditiva.
- Reclassificação aproximada por assunto ou palavras-chave.
- Alterar chamados fechados ou incluir resultados resolvidos no cálculo principal.

## 5. População analisada

A unidade de análise é um `Ticket.ticket_id` distinto.

O painel principal considera chamados abertos na referência da execução:

```text
data_fechamento IS NULL
AND situação não equivale a Finalizado ou Cancelado
AND data_abertura dentro do período selecionado
```

Chamados sem `data_abertura` não serão elegíveis ao período, mas poderão aparecer em contagens sem vínculo temporal quando a opção de período amplo estiver disponível.

Os filtros adicionais serão aplicados antes dos cálculos: técnico, categoria, prioridade, situação e status. A situação será usada como filtro de estado atual e não como substituto de status.

## 6. Status críticos

Os status críticos serão definidos de forma explícita:

| Classe | Regra de correspondência | Exemplos observados |
|---|---|---|
| Stand-by | `status_nome` igual a `Stand-by` | Stand-by |
| Dependência de Terceiros | `status_nome` igual a `Dependência de Terceiros` | Dependência de Terceiros |
| Aguarda Cliente | `status_nome` igual a `Aguarda Cliente` | Aguarda Cliente |
| Compras | `status_nome` começa com `Compras - ` | Compras - 2 Cotação; Compras - 5 Compra Efetivada |
| Em andamento | `status_nome` igual a `Em andamento` | Em andamento |

Regras:

- comparação sem distinção de caixa e ignorando espaços nas extremidades;
- a classe Compras normaliza todas as fases persistidas como um único gargalo executivo;
- status não reconhecido fica fora da distribuição crítica;
- status ausente será contado como `Sem status` apenas em tabelas de detalhe, sem entrar no Índice de Gargalo;
- não serão usadas categorias ou palavras-chave do assunto para decidir gargalo.

## 7. Data de referência e períodos

A data de referência será `date.today()` no ambiente local, mantendo consistência com filtros e idade dos chamados.

O período do painel será aplicado pela `data_abertura`, assim como nas demais páginas, salvo em indicadores diretamente baseados em timestamps de status ou atualização. Chamados fechados continuam excluídos da coorte principal.

As regras temporais propostas são:

```text
idade atual = data de referência - data_abertura
tempo em status = data de referência - status_aplicado_em
tempo sem atualização = data de referência - última evidência de atualização
```

Evidência de atualização será `ultima_atualizacao`, com `status_aplicado_em` como fallback apenas quando a primeira estiver ausente. Não serão consideradas como atualização `situacao_aplicada_em`, `criado_em` ou `atualizado_em` do sistema.

Datas futuras em relação à referência serão tratadas como dados inválidos para o cálculo e excluídas do indicador específico.

## 8. KPIs

### 8.1 Índice de Gargalo

```text
Índice de Gargalo = chamados abertos em status crítico / chamados abertos elegíveis no período * 100
```

- mostra apenas chamados abertos na coorte;
- status crítico é a classificação da seção 6;
- denominador zero resulta em `Indisponível`, não em `0%` ou `100%`.

O README não define metas para o índice. Nenhuma faixa verde/amarela/vermelha será criada nesta sprint sem aprovação.

### 8.2 Tempo médio por status

Para cada classe crítica:

```text
tempo_em_status = referência - status_aplicado_em
```

Serão exibidos quantidade de chamados, média e mediana em dias. Chamados sem `status_aplicado_em`, com status aplicado posteriormente à referência ou com status não crítico ficam fora dessa média. Média e mediana serão calculadas em dias decimais ou inteiros arredondados apenas na apresentação.

Como o banco não guarda histórico de entrada e saída de um status, o tempo medido representa o tempo desde a última aplicação conhecida do status atual.

### 8.3 Tickets sem atualização

Chamado sem atualização é aquele aberto sem evidência utilizável de atualização:

- `ultima_atualizacao` ausente;
- `status_aplicado_em` ausente quando usado como fallback;
- nenhuma das datas é válida ou anterior à referência.

Chamados fechados ficam fora da contagem.

### 8.4 Tickets parados há mais de 15 dias

Chamado aberto é considerado parado quando a evidência de atualização é anterior ou igual a:

```text
referência - 15 dias
```

Se a evidência vier apenas de `status_aplicado_em`, a mesma regra será aplicada. O README não define 15 dias como limite exclusivo de calendário útil; a proposta usa 15 dias corridos.

## 9. Visualizações propostas

### 9.1 Funil operacional

Representação horizontal ou vertical em cinco etapas críticas:

1. Em andamento;
2. Stand-by;
3. Dependência de Terceiros;
4. Aguarda Cliente;
5. Compras.

A ordem é apenas uma convenção de leitura do README e não representa transições obrigatórias. O funil mostrará volume atual de chamados abertos em cada classe, sem um efeito artístico que reduzisse artificialmente os volumes. Na ausência de dados, exibirá estado vazio informativo.

### 9.2 Tempo por status

Gráfico de barras ou box plot com tempo médio por status crítico. Para evitar ambiguidade:

- barras representam média em dias;
- tabela adjacente apresenta mediana, máximo e quantidade elegível;
- status sem evidência não recebe barra;
- tooltip identifica quantidade considerada e quantidade com data ausente.

### 9.3 Ranking de gargalos

Tabela ordenada primeiro por número de chamados críticos e, em empate, por tempo médio em status decrescente e nome em ordem alfabética. Recomenda-se ranking por status crítico, não por técnico:

| Status crítico | Chamados | Índice dentro da coorte | Tempo médio | >15 dias |
|---|---:|---:|---:|---:|

Também será possível detalhar os chamados do status selecionado em tabela: protocolo, assunto, técnico, categoria, situação, status, abertura, última atualização, tempo em status e tempo parado.

## 10. Layout e experiência

Em desktop:

1. título, descrição da coorte e filtros laterais;
2. quatro cards: Índice de Gargalo, tempo médio geral em status crítico, sem atualização e parados >15 dias;
3. funil operacional em largura total;
4. tempo por status e ranking lado a lado;
5. detalhamento recolhido dos chamados críticos.

Em viewport estreito, os componentes empilham verticalmente. Cores não serão a única indicação: cada classe terá rótulo, volume e tooltip. Nenhum gráfico vazio será preenchido com dados fictícios.

## 11. Arquitetura proposta

```text
pages/7_Gargalos.py
services/indicadores.py
services/normalizacao.py      # somente se surgir necessidade justificada para normalizar nomes
config/                        # opcionais: constantes das classes críticas
 tests/test_indicadores.py
```

Funções puras propostas:

- `bottleneck_cohort`;
- `bottleneck_classification`;
- `bottleneck_distribution`;
- `bottleneck_summary`;
- `bottleneck_status_timing`;
- `bottleneck_ranking`;
- `stale_without_update`;
- `stale_over_15_days`.

Os nomes podem ser ajustados no plano de implementação sem alterar o escopo aprovado.

## 12. Arquitetura de filtros

A página reutilizará o padrão `DashboardFilters` já aprovado. O período será aplicado pela `data_abertura` da coorte e o filtro de status poderá selecionar a classe crítica em vez de exigir todos os nomes persistidos.

Os controles propostos:

- período pela data de abertura;
- técnico;
- categoria;
- prioridade;
- situação;
- status crítico.

A seleção vazia manterá o comportamento já adotado pelas páginas anteriores: nenhum filtro desse campo significa todos os valores disponíveis.

## 13. Testes e aceitação

Os testes devem cobrir:

1. classificação Stand-by, Dependência de Terceiros, Aguarda Cliente e Em andamento por correspondência exata;
2. normalização de todos os status iniciados por `Compras - ` em uma única classe Compras;
3. exclusão de chamados fechados da coorte;
4. exclusão de datas futuras ou inválidas;
5. cálculo do índice com denominador zero exibido como indisponível;
6. tempo médio e mediano em status usando somente `status_aplicado_em` válido;
7. fallback de atualização para `status_aplicado_em` apenas quando `ultima_atualizacao` estiver ausente;
8. contagem sem evidência de atualização;
9. regra estrita `>15 dias` para chamados parados;
10. desempates alfabéticos e ausência de gráficos fictícios;
11. manutenção dos dashboards anteriores sem regressão.

A aceitação visual exigirá que o menu lateral contenha `Dashboard Gargalos`, que os status críticos estejam rotulados corretamente e que os denominadores e datas sem evidência sejam visíveis em tooltips ou tabelas.

## 14. Decisões pendentes para aprovação

Antes da implementação, as seguintes decisões precisam ser aprovadas:

1. período aplicado pela data de abertura ou apenas visão snapshot do banco atual;
2. threshold de Tickets sem atualização: ausência de evidência somente ou também uma janela específica;
3. 15 dias corridos como limite oficial de chamado parado;
4. fórmula final do Índice de Gargalo como proporção da coorte aberta;
5. normalização dos status que começam com `Compras - ` como uma única classe Compras;
6. uso de `ultima_atualizacao` com fallback em `status_aplicado_em`;
7. layout do ranking por status crítico e detalhamento recolhido;
8. manter status não reconhecidos fora do índice, mas disponíveis no detalhamento.

Este blueprint não autoriza implementação até aprovação explícita.
