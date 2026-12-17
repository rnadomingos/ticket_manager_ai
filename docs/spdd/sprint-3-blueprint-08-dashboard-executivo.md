# Blueprint 08 - Reformulação do Dashboard Executivo

> Status: **Concluído**  
> Sprint: Sprint 3 - Dashboard Executivo  
> Dependência: Sprint 2 concluída, incluindo Blueprint 07  
> Referência funcional: seção `Sprint 3 – Dashboard Executivo` do `readme.md`  
> Regra SPDD: nenhuma implementação deste escopo deve começar antes da aprovação explícita deste blueprint.

## 1. Contexto

O Dashboard Executivo atual reúne contagens de chamados, cards da Sprint 2, aging, gráficos de categoria/prioridade/departamento e uma tabela detalhada. Esta tela precisa evoluir para a visão consolidada de saúde operacional prevista pelo README para coordenação, gerência e diretoria.

A seção detalhada do README define esta etapa como `Sprint 3 – Dashboard Executivo`. A referência anterior do roadmap que identifica a Sprint 3 como Inteligência Operacional foi harmonizada com a seção detalhada: a Sprint 3 será oficialmente Dashboard Executivo nesta implementação. Alertas e insights automáticos permanecem fora do escopo e seguem como evolução futura.

## 2. Objetivo

Reformular a página inicial do Dashboard Executivo para apresentar, em uma leitura executiva:

1. backlog total e chamados fechados;
2. taxa de resolução;
3. satisfação média;
4. backlog por faixas de idade acima de 30, 90 e 180 dias;
5. backlog crítico;
6. Health Score operacional;
7. evolução mensal e relação entre aberturas e fechamentos;
8. criticidade por idade e prioridade.

A tela manterá os filtros da Sprint 2/Blueprint 07, incluindo técnicos ativos pré-selecionados, e aplicará a mesma seleção a todos os indicadores e gráficos.

## 3. Escopo proposto

1. Substituir a composição atual do Dashboard Executivo pela visão executiva deste blueprint.
2. Reorganizar e limitar os KPI cards principais.
3. Implementar o Health Score a partir das regras aprovadas neste documento.
4. Implementar backlog mensal e comparação de aberturas/fechamentos.
5. Implementar heatmap de criticidade.
6. Manter filtros e navegação existentes.
7. Preservar a página de Performance, a página Compras e a página Gestão de Técnicos sem alteração de escopo.
8. Criar testes unitários para todas as novas regras.
9. Validar visualmente o dashboard em desktop e viewport estreito.

## 4. Fora do escopo

- Alertas automáticos, notificações ou canais externos.
- Insights automáticos ou recomendações.
- Assistente de linguagem natural.
- Forecast ou previsão.
- Histórico completo de mudanças de status.
- Histórico de atribuição de técnico.
- Cálculo de tempo por etapa ou fila.
- Alteração de dados persistidos pela página.
- Reabertura de chamados, que requer histórico confiável de estado.
- Alterar filtros das páginas Performance e Compras.
- Alterar regras de sincronização da API.
- Alterar a página de gestão de técnicos ativos.

## 5. Fonte de dados e limitações

A página usará somente dados do SQLite já persistidos:

- `data_abertura`;
- `data_fechamento`;
- `avaliacao_nota`;
- `prioridade`;
- `tecnico_nome`;
- `categoria_nome`;
- `departamento_nome`;
- `situacao_nome`;
- `status_nome`.

Não há uma regra de SLA validada para derivar percentual ou cumprimento; portanto, esta revisão não criará KPI percentual de SLA.

Os valores históricos de situação/status são os atuais do chamado, não um histórico de transições. O dashboard não poderá inferir períodos anteriores em cada situação/status.

A idade do backlog será calculada pela data de abertura, em dias corridos, usando a regra já aprovada no Blueprint 05. Chamados sem `data_abertura` não participam das métricas de age.

## 6. KPIs executivos

### 6.1 Backlog Total

Quantidade de chamados ainda sem `data_fechamento`, de acordo com o conjunto de filtros selecionado.

### 6.2 Chamados Fechados

Quantidade de chamados com `data_fechamento` dentro do período selecionado.

### 6.3 Taxa de Resolução

Regra aprovada:

- coorte: chamados finalizados selecionados pelos filtros de período;
- numerador: chamados fechados na coorte;
- denominador: chamados fechados no período mais chamados ainda abertos no conjunto filtrado;
- exibir como percentual;
- mostrar `Indisponível` se não houver chamados na coorte.

### 6.4 Satisfação Média

Média de `avaliacao_nota` para registros não nulos dentro do período definido pelos chamados fechados.

- Não converter a escala para percentual.
- Exibir na escala original retornada pela TomTicket.
- Exibir `Indisponível` quando não houver avaliação válida.

### 6.5 Backlog por Idade

Para chamados abertos, calcular `age_days` pela diferença entre a data de referência e `data_abertura.date()`.

Cards:

- Backlog >30 dias;
- Backlog >90 dias;
- Backlog >180 dias.

Os limites são estritos, conforme “mais de N dias”: por exemplo, `>30` exclui age exatamente igual a 30.

### 6.6 Backlog Crítico

O README lista o KPI, mas não define a regra.

Proposta para validação:

- contar chamados abertos que atendam pelo menos uma das condições: prioridade `Crítica`, prazo vencido ou age superior a 180 dias;
- manter prioridade sem valor fora da contagem;
- não usar atraso por prazo como sinônimo de crítico.

Alternativa possível: considerar também chamados com age superior a 180 dias ou prazo vencido. Esta alternativa não será adotada sem aprovação, pois mistura prioridade, aging e prazo.

## 7. Health Score

### Regras especificadas no README

- Excelente: backlog >180 igual a zero e satisfação média >=4,8.
- Boa: backlog >180 menor ou igual a 10.
- Atenção: backlog >90 maior que 20.
- Crítica: backlog >180 maior que 10.

As condições se sobrepõem e deixam casos sem classificação. Exemplo: >90 dias acima de 20 e >180 dias igual a 5 satisfaz “Boa” e “Atenção”. Também não há regra para baixa satisfação com backlog >180 igual a zero.

### Prioridade de classificação proposta

Para produzir um estado determinístico, validar esta precedência:

1. Crítica, se backlog >180 for maior que 10;
2. Atenção, se backlog >90 for maior que 20;
3. Excelente, se backlog >180 for zero e satisfação média >=4,8;
4. Boa, se backlog >180 estiver entre 1 e 10, inclusive;
5. Dados insuficientes, quando faltar satisfação necessária ou nenhuma regra se aplicar.

A precedência deve ser aprovada. Não serão criados limites adicionais para satisfação sem decisão do responsável.

### Representação visual

O README pede Gauge de Saúde e Health Score, mas não define pontuação numérica de 0 a 100.

Proposta para validação:

- exibir gauge por faixas nomeadas `Crítica`, `Atenção`, `Boa`, `Excelente`;
- exibir o estado textual e os valores que determinaram a faixa;
- não exibir número 0-100 até existir fórmula aprovada;
- estado de dados insuficientes deve ser visível e não receber score artificial.

Se for indispensável um score numérico, sua fórmula, escala, limites e comportamento com dados faltantes deverão ser acrescentados a este blueprint antes da implementação.

## 8. Visualizações

### 8.1 KPI Cards

Exibir cards para:

- Backlog Total;
- Chamados Fechados;
- Taxa de Resolução;
- Satisfação Média;
- Backlog >30 dias;
- Backlog >90 dias;
- Backlog >180 dias;
- Backlog Crítico.

O Health Score será um componente de destaque separado, não mais um card concorrente com os oito KPIs.

### 8.2 Gauge de Saúde

- estado definido pela seção 7;
- rótulo textual sempre visível;
- cores distintas e acessíveis por faixa;
- tooltip ou texto secundário com os indicadores usados;
- sem valor numérico sintético enquanto não aprovado.

### 8.3 Backlog por mês

Tipo: linha ou área.

- eixo X: mês;
- eixo Y: quantidade de chamados abertos ao final do mês;
- cálculo histórico: `data_abertura <= último instante do mês` e (`data_fechamento` nula ou `data_fechamento > último instante do mês`);
- mês inicial determinado pela seleção de período;
- chamados sem data de abertura excluídos;
- rótulo e tooltip deverão explicitar que é saldo de backlog no fim do mês.

### 8.4 Abertos x Fechados

Tipo: barras agrupadas ou linhas.

- abertos: agrupados pelo mês de `data_abertura`;
- fechados: agrupados pelo mês de `data_fechamento`;
- preencher meses sem evento com zero;
- não confundir eventos de abertura/fechamento com backlog ao fim do mês.

### 8.5 Heatmap de Criticidade

Regra aprovada:

- eixo X: `status_nome` dos chamados abertos;
- eixo Y: `categoria_nome` dos chamados abertos;
- célula: quantidade de chamados abertos na interseção categoria/status;
- valores ausentes permanecem como `Sem categoria` ou `Sem status`;
- não usar escala de cor como score de SLA.

## 9. Filtros e período

Manter os filtros multiselect já aprovados no Blueprint 07:

- técnicos, com técnicos ativos pré-selecionados;
- categorias;
- prioridades;
- situações;
- status;
- período.

Os filtros afetarão todos os cards, Health Score e visualizações de forma uniforme. A seleção de técnico poderá excluir tickets sem técnico se o filtro estiver preenchido; avaliar se os KPIs de visão executiva devem incluir `Sem técnico` por padrão.

A data de referência do backlog será a data atual. O período controlará eventos e histórico visual; a relação entre filtro inicial e saldo de backlog deverá ser descrita nos rótulos e nos testes.

## 10. Composição da página

Hierarquia recomendada:

1. Cabeçalho e filtros.
2. Health Score em região de destaque.
3. Linha principal dos KPIs executivos.
4. Backlog mensal e Abertos x Fechados.
5. Heatmap de criticidade.
6. Detalhes de chamados em região recolhida ou removidos da página executiva.

A página deve priorizar leitura executiva na primeira dobra. A tabela detalhada atual não deverá ocupar a área principal; confirmar se permanece em expander no final ou se a consulta detalhada fica somente nas páginas operacionais.

## 11. Arquitetura e persistência

- manter o fluxo Streamlit -> `services/indicadores.py` -> `Repository` -> SQLite;
- implementar cálculos em funções puras/testáveis;
- não adicionar novas dependências se Plotly e Pandas existentes forem suficientes;
- não alterar o schema;
- não persistir score, buckets ou agregações derivadas;
- não incluir chamadas à API TomTicket no dashboard.

## 12. Testes e critérios de aceitação

### Testes unitários

- backlog total considera `data_fechamento IS NULL`;
- fechados do período usam `data_fechamento`;
- taxa de resolução segue a fórmula aprovada e trata denominador zero;
- satisfação ignora nulos e preserva escala original;
- contagens `>30`, `>90`, `>180` respeitam limites estritos;
- backlog mensal calcula saldo ao fim do mês;
- abertos/fechados agrupam pela data correta;
- heatmap agrupa por faixa e prioridade;
- Health Score respeita precedência aprovada;
- casos sem regra retornam `Dados insuficientes`;
- filtros aplicam-se uniformemente;
- períodos sem registros não lançam exceção.

### Testes visuais

- desktop amplo e estreito;
- primeira dobra executiva sem excesso de detalhes;
- gauge legível com todos os estados;
- heatmap mantém categorias legíveis;
- números nulos/indisponíveis não são exibidos como zero;
- sem overlap ou scroll horizontal.

### Critérios de aceitação

- painel representa os KPIs listados no README;
- backlog usa dados de abertura/fechamento e faixas com limites aprovados;
- Health Score não inventa score numérico;
- condições sobrepostas têm precedência aprovada;
- `Backlog Crítico` tem definição explícita aprovada;
- gráficos usam eventos ou saldos sem misturá-los;
- todos os componentes respeitam o mesmo filtro;
- não há dependência de histórico de status;
- não há regressão na Performance, Compras ou Gestão de Técnicos.

## 13. Decisões que exigem validação

Antes da implementação, confirmar:

1. A coorte da `Taxa de Resolução` usa os chamados finalizados do período selecionado.
2. `Backlog Crítico` combina prioridade crítica, prazo vencido e age acima de 180 dias.
3. A precedência proposta do Health Score e o fallback `Dados insuficientes` estão aprovados.
4. O Health Score será categórico, sem escala numérica 0-100.
5. O heatmap cruzará categoria/status.
6. Os KPIs executivos incluirão chamados sem técnico mesmo com técnicos ativos pré-selecionados.
7. A tabela de chamados permanecerá em expander ao final da página executiva.
8. O README será harmonizado para oficializar a Sprint 3 como Dashboard Executivo.

## 14. Aprovação

Este blueprint define a reformulação executiva da página Dashboard na Sprint 3 e está concluído.

As regras abertas foram validadas na sessão 13 e registradas neste documento.
