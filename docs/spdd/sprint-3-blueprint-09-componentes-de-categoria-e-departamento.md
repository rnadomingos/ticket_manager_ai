# Blueprint 09 - Componentes de Categoria e Departamento no Dashboard Executivo

> Status: **Concluído**  
> Sprint: Sprint 3 - Dashboard Executivo  
> Dependência: Blueprint 08 concluído  
> Referência visual: composição do Dashboard Executivo do Blueprint 04, retomada como complemento da Sprint 3  
> Regra SPDD: nenhuma implementação deste escopo deve começar antes da aprovação explícita deste blueprint.

## 1. Contexto

O Blueprint 08 concluiu a reorganização do Dashboard Executivo, priorizando Health Score, KPIs de backlog, evolução mensal, comparação de aberturas e fechamentos, heatmap e consulta detalhada recolhida.

Esta proposta retoma componentes visuais de categoria, departamento e contagens resumidas que já fizeram parte da composição do dashboard. O objetivo é complementar a Sprint 3 sem substituir nem alterar as regras ou componentes aprovados no Blueprint 08.

## 2. Objetivo

Adicionar ao Dashboard Executivo:

1. o componente `Chamados por Categoria`, em treemap;
2. o componente `Departamento por Protocolo`, em gráfico de rosca;
3. um layout em grade com painel amplo à esquerda e painéis menores à direita;
4. quatro cartões cor-de-rosa no canto inferior direito com os totais de protocolos, clientes, categorias e departamentos.

## 3. Escopo proposto

1. Acrescentar os dois gráficos e os quatro cartões à página do Dashboard Executivo.
2. Reaproveitar os filtros e os dados já carregados pelo Dashboard Executivo.
3. Preservar todos os componentes e cálculos do Blueprint 08.
4. Manter a tabela de chamados no expander existente.
5. Validar o layout em viewport amplo e estreito.

## 4. Fora do escopo

- Alterar KPIs, Health Score, heatmap ou séries mensais definidos no Blueprint 08.
- Alterar os filtros, a página Performance, Compras ou Gestão de Técnicos.
- Criar novos campos, tabelas, integrações ou dependências.
- Fixar valores de contagem no código ou persistir contagens derivadas.
- Alterar os dados de chamados.

## 5. Componentes

### 5.1 Chamados por Categoria

- Título: `Chamados por Categoria`.
- Visualização: treemap.
- Cada segmento representa uma categoria e seu tamanho representa a quantidade de chamados no conjunto filtrado.
- Categorias ausentes ou vazias serão apresentadas como `Sem categoria`.
- A visualização seguirá as mesmas seleções de período, técnico, categoria, prioridade, situação e status do restante do dashboard.

### 5.2 Departamento por Protocolo

- Título: `Departamento por Protocolo`.
- Visualização: gráfico de rosca.
- Cada segmento representa um departamento e sua participação no total de protocolos do conjunto filtrado.
- Chamados sem departamento serão agrupados em `Sem departamento`, evitando ocultar esse volume.
- A visualização seguirá as mesmas seleções de filtro do restante do dashboard.

### 5.3 Cartões de contagem

Os cartões ocuparão a região inferior direita e usarão fundo rosa, mantendo texto e valores legíveis. Os valores são dinâmicos:

| Rótulo | Valor de referência |
|---|---:|
| Protocolo | 2,6 mil |
| Cliente | 206 |
| Categoria | 20 |
| Departamento | 16 |

Cada cartão conta valores distintos e não vazios no conjunto filtrado:

- `Protocolo`: protocolos distintos;
- `Cliente`: nomes de cliente distintos;
- `Categoria`: categorias distintas;
- `Departamento`: departamentos distintos.

`2,6 mil`, `206`, `20` e `16` são referências para reconciliação visual, não valores fixos. Os cartões mostram os resultados efetivamente calculados e formatam contagens a partir de mil como `x,x mil`.

O nome do cliente é a dimensão de unicidade aprovada para o cartão `Cliente`. Valores ausentes não entram nas contagens distintas dos cartões.

## 6. Layout proposto

Em viewport amplo, organizar a área complementar em uma grade de duas colunas, com a área esquerda mais larga que a direita:

```text
┌──────────────────────────────────────────┬──────────────────┐
│                                          │ Departamento por │
│ Chamados por Categoria                  │ Protocolo        │
│ Treemap (painel amplo)                  │ Rosca            │
│                                          ├────────┬─────────┤
│                                          │ Protocolo│ Cliente│
│                                          ├────────┼─────────┤
│                                          │ Categoria│Departamento│
└──────────────────────────────────────────┴────────┴─────────┘
```

O bloco será integrado abaixo do heatmap, sem remover os componentes do Blueprint 08. Essa posição preserva a prioridade de leitura do Health Score e dos KPIs.

Em viewport estreito, os painéis deverão reordenar-se verticalmente, mantendo primeiro `Chamados por Categoria`, depois `Departamento por Protocolo` e, por fim, os quatro cartões. Não deverá haver scroll horizontal nem sobreposição.

## 7. Dados, filtros e estados vazios

- Os componentes usarão os chamados retornados pelos filtros do Dashboard Executivo.
- Os totais e gráficos não devem consultar uma população diferente da usada pelo dashboard sem indicação explícita.
- Valores ausentes terão agrupamento visível nos gráficos.
- Se não houver dados para um gráfico, mostrar um estado vazio informativo sem exceção ou gráfico enganoso.
- Se não houver entidades distintas para um cartão, exibir zero.
- Não exibir valores fixos de demonstração como se fossem totais reais.

## 8. Testes e critérios de aceitação

### Testes funcionais

- treemap agrupa chamados pela categoria e inclui `Sem categoria` para valores ausentes;
- rosca agrupa protocolos por departamento e inclui `Sem departamento`;
- cartões contam valores distintos não vazios conforme suas dimensões;
- filtros existentes refletem-se em ambos os gráficos e nos quatro cartões;
- coleções vazias produzem estados válidos e não lançam exceção;
- os valores de referência não são codificados como totais fixos.

### Testes visuais

- viewport amplo mostra painel esquerdo maior e componentes menores à direita;
- quatro cartões têm fundo rosa, ordem e rótulos definidos;
- viewport estreito empilha os componentes sem overlap ou scroll horizontal;
- títulos, rótulos de segmento e valores permanecem legíveis;
- os componentes do Blueprint 08 continuam disponíveis e funcionais.

### Critérios de aceitação

- Os dois gráficos aparecem com os títulos e tipos definidos.
- Os cartões mostram contagens dinâmicas coerentes com os filtros atuais.
- O layout preserva a hierarquia executiva e o conteúdo aprovado no Blueprint 08.
- Nenhum valor de referência é exibido como total fixo quando os dados filtrados indicam outra contagem.

## 9. Decisões que exigem validação

1. Gráficos, títulos, tipos e layout em grade: aprovados.
2. Totais dinâmicos; números da proposta servem apenas como referências: aprovado.
3. `Cliente` contado por nome distinto: aprovado.
4. Ausentes aparecem como `Sem categoria` e `Sem departamento` nos gráficos e ficam fora dos cartões: aprovado.
5. Bloco posicionado abaixo do heatmap: aprovado.

## 10. Aprovação

Este blueprint descreve exclusivamente a adição dos componentes de categoria e departamento ao Dashboard Executivo. As decisões da seção 9 foram validadas e a implementação está concluída.
