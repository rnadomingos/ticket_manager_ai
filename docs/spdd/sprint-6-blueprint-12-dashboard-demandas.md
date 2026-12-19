# Blueprint 12 - Dashboard Demandas

> Status: **Concluído**  
> Sprint: Sprint 6 - Dashboard Demandas  
> Dependência: Sprint 5 (Blueprint 11) concluída  
> Referência funcional: seção `Sprint 6 – Dashboard Demandas` do `readme.md`  
> Regra SPDD: nenhuma implementação deste escopo deve começar antes da aprovação explícita deste blueprint.

## 1. Contexto

O README define a Sprint 6 como a visão para identificar a origem dos chamados por categoria, departamento e solicitante, com foco nas categorias NBS, E-mail, Impressoras, Telefonia, WiseManager, Aplicativos, Novo Funcionário e Manutenção de Equipamentos. Os dados persistidos já contêm `ticket_id`, `data_abertura`, `categoria_nome`, `departamento_nome`, `cliente_nome`, técnico, prioridade, situação e status.

O Dashboard Executivo já usa categoria e departamento em componentes próprios. Esta sprint não os altera: cria uma visão analítica dedicada a demanda, sua participação e evolução no tempo.

## 2. Objetivo

Disponibilizar um Dashboard Demandas para identificar quais categorias, departamentos e solicitantes originam mais chamados, sua representatividade no volume selecionado e a evolução mensal das demandas abertas.

## 3. Escopo proposto

1. Criar a página `pages/6_Demandas.py`, acessível no menu lateral como `Dashboard Demandas`.
2. Aplicar filtros de período, técnico, categoria, prioridade, situação e status.
3. Exibir volume por categoria, participação percentual, crescimento mensal, volume por departamento e volume por solicitante.
4. Exibir Pareto, treemap, série temporal e Top 10 categorias.
5. Incluir categorias ausentes como `Sem categoria`, departamentos ausentes como `Sem departamento` e solicitantes ausentes como `Sem solicitante`.
6. Implementar agregações em funções puras e cobri-las com testes.
7. Usar apenas SQLite e dependências já existentes (Pandas, Plotly e Streamlit).

## 4. Fora do escopo

- Alterar ou normalizar os nomes de categoria persistidos.
- Inferir um solicitante a partir de assunto, e-mail ou outro dado quando `cliente_nome` estiver ausente.
- Reclassificar chamados pelo assunto, IA, palavra-chave ou histórico de status.
- Criar, editar ou excluir chamados, categorias ou departamentos.
- Alterar o Dashboard Executivo, Aging, SLA, Performance, Compras ou Gestão de Técnicos.
- Chamadas à API TomTicket durante a renderização.
- Previsão de demanda, sazonalidade preditiva, alertas ou metas de volume.
- Nova tabela, migração de schema ou persistência de agregações.

## 5. Fonte de dados e coorte temporal

Cada unidade de volume será um `Ticket.ticket_id` distinto. A coorte proposta é de **chamados abertos no período**:

```text
data_abertura >= início do período
AND data_abertura <= fim do período
```

Chamados sem `data_abertura` ficam fora de todas as métricas temporais, pois não é possível atribuí-los a um mês de origem. Chamados fechados continuam incluídos quando foram abertos no período: esta sprint mede demanda gerada, não backlog atual ou resoluções.

Todos os filtros adicionais devem ser aplicados à mesma coorte. O filtro de categoria restringe tanto os KPIs como todos os gráficos; portanto, o percentual de representatividade será relativo ao conjunto já filtrado, não ao banco inteiro.

## 6. Categorias de referência

As oito categorias citadas no README serão tratadas como categorias prioritárias de leitura:

- NBS;
- E-mail;
- Impressoras;
- Telefonia;
- WiseManager;
- Aplicativos;
- Novo Funcionário;
- Manutenção de Equipamentos.

Proposta: não usá-las como whitelist. O painel exibirá todas as categorias efetivamente encontradas, preservando categorias novas, grafias distintas e `Sem categoria`. As oito citadas poderão receber destaque visual ou filtro rápido somente após confirmação de equivalências/aliases; não será feita correspondência aproximada sem regra aprovada.

## 7. KPIs

### 7.1 Volume por categoria

Quantidade de chamados abertos no período por `categoria_nome`. A categoria ausente ou vazia será `Sem categoria`.

### 7.2 Representatividade

Para cada categoria:

```text
representatividade (%) = chamados da categoria / total de chamados da coorte * 100
```

Se a coorte estiver vazia, não haverá percentual. Valores não serão transformados em zero artificialmente.

### 7.3 Crescimento mensal

Para cada mês, contar chamados por mês de `data_abertura`. A taxa de crescimento proposta compara o total do mês com o mês imediatamente anterior:

```text
crescimento (%) = (volume atual - volume anterior) / volume anterior * 100
```

Quando o mês anterior for zero, o crescimento será `Indisponível` em vez de infinito ou percentual inventado. O KPI superior pode exibir o último mês completo dentro da seleção e seu crescimento versus o mês anterior, desde que essa regra seja aprovada.

### 7.4 Volume por departamento

Quantidade de chamados da coorte por `departamento_nome`, usando `Sem departamento` para ausências. A métrica é contagem de chamados, não protocolos distintos, clientes ou departamentos cadastrados.

### 7.5 Volume por solicitante

Na base atual, `cliente_nome` será a dimensão de solicitante. A métrica é a quantidade de chamados da coorte por solicitante, usando `Sem solicitante` quando `cliente_nome` estiver ausente ou vazio. Não haverá deduplicação por cliente: cada chamado aberto no período compõe o volume.

## 8. Visualizações propostas

### 8.1 Pareto de categorias

- barras: categorias principais definidas pela quantidade de chamados da coorte, sempre em ordem decrescente;
- linha: percentual acumulado da coorte;
- desempate: categoria em ordem alfabética, sem distinção de caixa;
- incluir `Sem categoria`;
- referência visual em 80% do acumulado;
- tooltip com volume, participação e acumulado.

### 8.2 Treemap

- cada bloco representa uma categoria;
- área proporcional ao volume de chamados;
- rótulo com categoria, volume e participação;
- todas as categorias da coorte, inclusive `Sem categoria`;
- não exibir um bloco de demonstração em estado vazio.

### 8.3 Série temporal

- eixo X: mês de abertura;
- eixo Y: volume de chamados abertos;
- séries: Top 10 categorias da coorte ordenadas pelo volume total;
- categorias restantes agrupadas em `Outras categorias`;
- meses sem eventos preenchidos com zero;
- `Sem categoria` pode figurar entre as Top 10 se seu volume justificar.

O agrupamento de categorias além das dez evita uma legenda ilegível e preserva o total mensal. O conjunto das Top 10 será determinado uma vez sobre a coorte inteira, não recalculado mês a mês.

### 8.4 Top 10 categorias

Tabela ou barras horizontais com posição, categoria, volume e participação. Exibir até dez registros; se houver menos categorias, mostrar apenas as existentes. Empates no limite seguem o desempate alfabético definido no Pareto.

### 8.5 Volume por departamento

O README pede este KPI sem especificar visualização. Proposta: barras horizontais por departamento, ordenadas por volume decrescente, exibidas ao lado do Top 10. O componente usa a mesma coorte e filtros dos demais.

### 8.6 Top 10 solicitantes

Tabela ou barras horizontais com solicitante, volume e participação na coorte. A dimensão é `cliente_nome`, apresentada como `Solicitante` na interface. Exibir até dez solicitantes em ordem decrescente de volume, com desempate alfabético sem distinção de caixa. `Sem solicitante` permanece visível quando estiver entre os dez maiores volumes.

## 9. Layout e experiência

Em desktop:

1. título, descrição da coorte e filtros laterais;
2. cards de total de chamados, categorias distintas, categoria líder e crescimento mensal;
3. Pareto em largura total;
4. treemap e Top 10 lado a lado;
5. série temporal em largura total;
6. volume por departamento e Top 10 solicitantes.

Em viewport estreito, os blocos empilham verticalmente. Gráficos vazios devem apresentar mensagem informativa; não pode haver sobreposição, scroll horizontal ou percentuais sem denominador.

## 10. Arquitetura proposta

```text
pages/6_Demandas.py
services/indicadores.py
tests/test_indicadores.py
tests/test_demandas_dashboard.py
```

Serão criadas funções puras para coorte de abertura, distribuição de categorias, departamentos e solicitantes, Pareto, Top 10 e série mensal. O `Repository` será usado apenas para leitura. A página não persistirá valores derivados.

## 11. Testes e critérios de aceitação

### Testes unitários

- coorte inclui somente chamados com `data_abertura` dentro do período;
- chamados fechados que abriram no período continuam no volume;
- chamados sem abertura ficam fora das métricas temporais;
- categoria e departamento ausentes recebem os rótulos aprovados;
- solicitante usa `cliente_nome`, inclui `Sem solicitante` quando ausente e não deduplica chamados;
- distribuição, participação e Pareto preservam o total da coorte;
- percentual acumulado do Pareto chega a 100% quando há dados;
- Top 10 respeita ordem, desempate e limite;
- série temporal preenche meses sem eventos com zero;
- Top 10 mais `Outras categorias` preserva o total por mês;
- crescimento mensal trata mês anterior zero como indisponível;
- todos os filtros afetam KPIs e visualizações de forma uniforme.

### Critérios de aceitação

- a página identifica demanda pela categoria, departamento e solicitante persistidos, sem inferências;
- os quatro KPIs e as quatro visualizações pedidos no README estão disponíveis;
- volumes representam chamados abertos no período selecionado;
- categorias não listadas no README e valores ausentes não desaparecem;
- cálculos não misturam abertura, backlog e fechamento;
- a página é somente leitura e não gera regressão nas páginas existentes.

## 12. Decisões validadas

1. A coorte usa chamados abertos no período, incluindo os que já foram fechados.
2. A lista de oito categorias do README é referência/destaque, não whitelist; todas as categorias persistidas aparecem no painel.
3. `Sem categoria`, `Sem departamento` e `Sem solicitante` integram volumes e percentuais visíveis.
4. Crescimento mensal compara o último mês da seleção com o anterior e é `Indisponível` quando o mês anterior é zero.
5. A série temporal usa Top 10 global da coorte e agrega as demais em `Outras categorias`.
6. O Pareto usa as categorias principais pela quantidade de chamados, sempre do maior para o menor, com percentual acumulado e linha de referência de 80%.
7. Volume por departamento será representado por barras horizontais.
8. O filtro de categoria restringe o denominador dos percentuais de representatividade, assim como todos os outros filtros restringem a mesma coorte.
9. `cliente_nome` é a dimensão aprovada de solicitante; o painel apresenta volume por solicitante e Top 10 solicitantes sem deduplicar chamados.

## 13. Aprovação

Blueprint aprovado. As decisões da seção 12 foram validadas e a implementação da Sprint 6 foi concluída.
