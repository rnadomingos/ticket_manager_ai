# Blueprint 10 - Dashboard Aging

> Status: **Concluído**  
> Sprint: Sprint 4 - Dashboard Aging  
> Dependência: Sprint 3 (Blueprints 08 e 09) concluída  
> Referência funcional: seção `Sprint 4 – Dashboard Aging` do `readme.md`  
> Regra SPDD: nenhuma implementação deste escopo deve começar antes da aprovação explícita deste blueprint.

## 1. Contexto

O Dashboard Executivo já apresenta indicadores resumidos de backlog por idade (`>30`, `>90` e `>180` dias). A Sprint 4 amplia essa leitura para uma visão operacional dedicada ao envelhecimento do backlog, permitindo identificar concentração de chamados antigos, responsáveis e categorias que demandam atuação.

O projeto já calcula a idade apenas para chamados abertos, em dias corridos, por meio de `data de referência - data_abertura.date()`. Essa regra, aprovada no Blueprint 05, será mantida. Esta sprint não mede tempo de resolução, tempo de trabalho nem tempo em status, pois não existe histórico confiável dessas transições.

O Blueprint 05 usou faixas iniciais diferentes. As faixas abaixo substituem aquelas faixas somente no novo Dashboard Aging; os indicadores históricos já aprovados no Dashboard Executivo não serão alterados.

## 2. Objetivo

Disponibilizar um Dashboard Aging para monitorar o backlog aberto por faixas de idade, técnico e categoria, evidenciando chamados acima dos limiares de atenção (>90 dias) e criticidade (>180 dias).

## 3. Escopo proposto

1. Criar uma página Streamlit dedicada, `pages/4_Aging.py`, acessível no menu lateral como `Dashboard Aging`.
2. Reutilizar os filtros globais já aprovados no Blueprint 07: período, técnico, categoria, prioridade, situação e status.
3. Exibir KPIs de aging médio e máximo para chamados abertos elegíveis.
4. Exibir a distribuição do backlog nas seis faixas definidas pelo README.
5. Exibir aging por técnico e por categoria.
6. Exibir histograma, heatmap, barras empilhadas e ranking de chamados antigos, conforme detalhado neste documento.
7. Destacar visualmente os limiares amarelo e vermelho sem enviar notificações nem modificar chamados.
8. Implementar a lógica em funções puras e cobrir as regras com testes unitários.

## 4. Fora do escopo

- Alterar os componentes, regras ou layout do Dashboard Executivo da Sprint 3.
- Alterar a página Performance, Compras ou Gestão de Técnicos.
- Notificações, e-mails, Teams, WhatsApp ou qualquer alerta externo.
- Criar ou alterar registros no SQLite ou no TomTicket.
- Histórico de status, duração em fila/fase ou tempo por técnico.
- Cálculo de SLA, prazo de atendimento ou previsão de resolução.
- Incluir chamados fechados na idade do backlog atual.
- Novas dependências, mudanças de schema ou chamadas à API TomTicket pela página.

## 5. Dados e regra de elegibilidade

Fonte: tabela SQLite já persistida, usando `data_abertura`, `data_fechamento`, `tecnico_nome`, `categoria_nome`, `prioridade`, `situacao_nome`, `status_nome`, `protocol`, `assunto`, `cliente_nome`, `ultima_atualizacao` e `prazo` apenas para exibição na tabela.

Um chamado participa do Dashboard Aging quando:

- não possui `data_fechamento`;
- possui `data_abertura` válida;
- atende aos filtros selecionados.

A idade em dias é:

```text
age_days = max(data_de_referência - data_abertura.date(), 0)
```

`data_de_referência` será a data atual do servidor no momento da renderização. Chamados fechados ou sem data de abertura ficam fora de todos os KPIs e visualizações de aging. Uma abertura futura gera idade zero, preservando a proteção existente contra valores negativos.

### Interação entre período e backlog

O período deve limitar a população carregada pelos filtros existentes, como ocorre no Dashboard Executivo. Assim, o Dashboard Aging mostra o envelhecimento atual dos chamados abertos retornados por essa seleção; não reconstrói o backlog histórico de um período passado. Títulos e ajuda dos componentes devem deixar essa regra explícita.

## 6. Faixas de aging

As faixas são mutuamente exclusivas, inclusivas nos limites e exibidas nesta ordem:

| Ordem | Rótulo | Regra |
|---:|---|---|
| 1 | 0 a 7 dias | `0 <= age_days <= 7` |
| 2 | 8 a 30 dias | `8 <= age_days <= 30` |
| 3 | 31 a 60 dias | `31 <= age_days <= 60` |
| 4 | 61 a 90 dias | `61 <= age_days <= 90` |
| 5 | 91 a 180 dias | `91 <= age_days <= 180` |
| 6 | Acima de 180 dias | `age_days > 180` |

As funções atuais de distribuição de aging deverão ser evoluídas ou receber uma variante específica para essas faixas, sem quebrar consumidores das faixas da Sprint 2.

## 7. KPIs e alertas visuais

### 7.1 Aging médio

Média aritmética de `age_days` dos chamados elegíveis. Exibir em dias, com uma casa decimal. Quando não houver chamados elegíveis, exibir `Indisponível`, não zero.

### 7.2 Aging máximo

Maior `age_days` entre os chamados elegíveis. Exibir em dias. Quando não houver chamados elegíveis, exibir `Indisponível`.

### 7.3 Aging por técnico e categoria

São dimensões analíticas, não cards numéricos isolados:

- técnico: média de idade e distribuição por faixa para cada técnico;
- categoria: média de idade e distribuição por faixa para cada categoria.

Ausências serão agrupadas como `Sem técnico` e `Sem categoria`, evitando ocultar volume sem atribuição/classificação.

### 7.4 Alertas

Os alertas serão exclusivamente visuais e derivados da idade atual:

- amarelo: chamados com `age_days > 90`;
- vermelho: chamados com `age_days > 180`.

Como `>180` também satisfaz `>90`, a apresentação terá precedência vermelha: `>180` será vermelho; de `91` a `180`, amarelo. Os totais deverão ser apresentados como `91–180 dias` e `Acima de 180 dias`, de modo que não haja dupla contagem.

## 8. Visualizações propostas

### 8.1 Histograma de aging

- eixo X: as seis faixas definidas na seção 6, na ordem fixa;
- eixo Y: quantidade de chamados abertos;
- barras das faixas 91–180 e acima de 180 com cores amarela e vermelha, respectivamente;
- demais faixas com cores neutras e distinguíveis;
- estado vazio explícito quando não houver população elegível.

Embora chamado de histograma no README, as faixas são discretas e pré-definidas; portanto, será implementado como gráfico de barras por bucket, e não com bins automáticos que alterem os limites.

### 8.2 Heatmap de aging

Proposta: cruzar `categoria` (linhas) por `técnico` (colunas), com cada célula exibindo a quantidade de chamados abertos cuja idade é superior a 90 dias.

- valores ausentes: `Sem categoria` e `Sem técnico`;
- células representam quantidade, não média e não score de SLA;
- categorias e técnicos sem chamados acima de 90 dias não precisam ser exibidos;
- tooltip mostra também a quantidade acima de 180 dias da mesma célula.

Esta escolha prioriza a identificação conjunta de concentração operacional. O README não especifica os eixos nem a métrica do heatmap e ela requer validação.

### 8.3 Barras empilhadas

- uma barra por técnico, ordenada pela quantidade de chamados acima de 90 dias e, em empate, pelo aging médio decrescente;
- segmentos: as seis faixas da seção 6;
- métrica: quantidade de chamados abertos;
- `Sem técnico` incluído como uma barra;
- técnicos sem chamados elegíveis não são exibidos.

Essa visualização atende ao KPI de aging por técnico e permite comparar volume e gravidade. Se a dimensão mais importante for categoria, a seleção deverá ser trocada antes da implementação.

### 8.4 Ranking de chamados antigos

Tabela ordenada por `age_days` decrescente, com todos os chamados elegíveis por padrão. Colunas:

- protocolo;
- assunto;
- cliente;
- categoria;
- técnico;
- prioridade;
- situação;
- status;
- data de abertura;
- idade em dias;
- última atualização;
- prazo.

Cada linha terá indicador amarelo para 91–180 dias e vermelho acima de 180 dias. Como o README não define limite de registros, a proposta é exibir todos os resultados filtrados, com ordenação da tabela disponível; nenhuma lista será truncada silenciosamente.

## 9. Layout e experiência

Ordem proposta para viewport amplo:

1. título, explicação curta da data de referência e filtros laterais;
2. cards: Aging médio, Aging máximo, chamados 91–180 dias e chamados acima de 180 dias;
3. histograma em largura total;
4. barras empilhadas por técnico e heatmap categoria × técnico, lado a lado;
5. ranking de chamados antigos.

Em viewport estreito, os gráficos serão empilhados verticalmente, sem scroll horizontal. Os rótulos devem permanecer legíveis e gráficos/tabela devem informar estado vazio sem lançar exceção.

## 10. Arquitetura proposta

```text
pages/4_Aging.py
services/indicadores.py
tests/test_indicadores.py
tests/test_aging_dashboard.py
```

- `pages/4_Aging.py`: composição Streamlit e gráficos Plotly.
- `services/indicadores.py`: constantes das novas faixas e funções puras para resumo, distribuição, agrupamentos e ranking.
- `Repository` e `DashboardFilters`: reutilizados para leitura e filtragem; sem alteração de schema.
- Pandas e Plotly já presentes no projeto serão reutilizados; não serão adicionadas dependências.

## 11. Testes e critérios de aceitação

### Testes unitários

- cálculo de idade em 0, 7, 8, 30, 31, 60, 61, 90, 91, 180 e 181 dias;
- chamados fechados e sem `data_abertura` não participam;
- distribuição contém todas as seis faixas, inclusive com zero;
- faixas não se sobrepõem nem deixam lacunas;
- média e máximo ignoram registros não elegíveis e retornam `None` sem dados;
- agrupamentos por técnico/categoria incluem os rótulos para valores ausentes;
- heatmap conta apenas chamados `>90` e reporta o subconjunto `>180` no detalhe;
- barras empilhadas preservam a ordem das faixas e totais por técnico;
- ranking é decrescente por idade e preserva empates sem perda de tickets;
- alertas aplicam amarelo somente a 91–180 e vermelho acima de 180;
- todos os filtros aprovados afetam todas as métricas e componentes de forma uniforme.

### Testes de interface

- página aparece no menu e não altera dados;
- gráficos e tabela apresentam estado vazio claro;
- desktop e viewport estreito não apresentam sobreposição ou scroll horizontal indevido;
- cores de alerta não são a única forma de comunicar gravidade (rótulo/texto visível);
- Dashboard Executivo, Performance e Compras continuam sem regressão.

### Critérios de aceitação

- a página mede apenas o backlog aberto pela regra aprovada;
- todas as seis faixas do README aparecem na ordem e limites corretos;
- aging médio e máximo não transformam ausência de dados em zero;
- há destaque visual distinto para 91–180 e acima de 180 dias;
- as quatro visualizações pedidas pelo README estão disponíveis e usam a mesma população filtrada;
- não há cálculo de SLA, tempo em fase ou histórico inventado;
- nenhuma implementação começa antes da aprovação explícita deste blueprint.

## 12. Decisões que exigem validação

1. Criar página dedicada `pages/4_Aging.py`, sem alterar o Dashboard Executivo existente.
2. Manter dias corridos e a data atual como referência; chamados fechados e sem abertura não participam.
3. Aplicar o período como filtro da população atual, sem reconstrução histórica de backlog.
4. Tratar `>90` como 91–180 (amarelo) e `>180` como vermelho, com precedência vermelha e sem dupla contagem.
5. Usar heatmap de quantidade de chamados `>90` por categoria × técnico, com detalhe de `>180`.
6. Usar barras empilhadas por técnico; `Sem técnico` e `Sem categoria` permanecem visíveis.
7. Exibir no ranking todos os chamados filtrados, ordenados por idade decrescente, sem limite artificial.
8. Evoluir a distribuição de aging sem modificar os buckets já usados pelos componentes anteriores.

## 13. Aprovação

Blueprint aprovado. As decisões da seção 12 foram validadas e a implementação da Sprint 4 foi concluída.
