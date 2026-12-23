# Blueprint 17 - Reorganização de Executivo, Performance e Demandas

> Status: **Aguardando aprovação**  
> Sprint: Sprint 11 - Gráficos legíveis e sem duplicação (parte 1)  
> Dependência: Sprint 10 (Blueprint 16) concluída  
> Referência: avaliação somente leitura das páginas em 22/12/2026  
> Regra SPDD: nenhuma implementação deste escopo deve começar antes da aprovação explícita deste blueprint.

## 1. Contexto

Com escopo, menus e filtros globais definidos no Blueprint 16, esta sprint
trata das três páginas cuja leitura hoje é prejudicada por excesso de
categorias e duplicação de componentes:

1. **Executivo:** donut de Departamento com 16 fatias (várias abaixo de 1%,
   rótulos sobrepostos), treemap de Categoria com cerca de 21 blocos,
   heatmap Categoria × Status de 8 × 16 majoritariamente zerado e incluindo
   status de encerramento em gráfico de abertos, duas fileiras de KPIs sem
   delta nem denominador, "Backlog Crítico" duplicando o corte de idade, e
   mini-cards de contagem de distintos ocupando lugar de KPI.
2. **Performance:** linha de interações por técnico com 7 séries diárias
   (incluindo zeros de fim de semana e um técnico do filtro sem série),
   tabela bruta longa que alimenta o gráfico exibida na página, tabela de
   indicadores com cabeçalhos `snake_case`, decimais longos e coluna de tempo
   vazia, satisfação sem N de avaliações e KPI de tempo médio sem dado.
3. **Demandas:** a mesma distribuição por categoria exibida três vezes
   (Pareto, donut e tabela Top 10), evolução mensal com 11 séries e apenas
   dois pontos, delta da categoria líder exibindo o próprio valor como
   variação e crescimento mensal comparando janelas não equivalentes.

As barras horizontais ordenadas de Departamento e Top solicitantes em
Demandas são os componentes mais legíveis do produto e viram o padrão desta
sprint.

## 2. Objetivo

Cada página responde a uma pergunta central com um gráfico principal legível,
no máximo dois secundários e uma tabela acionável, sem repetir a mesma
distribuição em mais de um componente.

1. Executivo: "Como está a operação no período e onde está o risco?"
2. Performance: "Como cada técnico está entregando no período?"
3. Demandas: "O que está sendo pedido, por quem, e está crescendo?"

## 3. Escopo proposto

### 3.1 Executivo

1. KPIs em cards, no máximo quatro por fileira, cada um com valor, delta vs.
   período anterior equivalente, denominador/N e selo de escopo do
   Blueprint 16: Backlog atual, Abertos no período, Fechados no período e
   Taxa de resolução.
2. A segunda fileira de cortes de idade vira um único card de risco
   (ex.: "Backlog >90d: N, X% do backlog"), sem KPIs separados para
   >30/>90/>180/Crítico exibindo o mesmo número.
3. Gráfico principal: Abertos × Fechados por semana, janela mínima de 12
   semanas, mês/semana parcial sinalizado. Substitui a área de backlog por
   mês com poucos pontos e eixo inconsistente.
4. Categoria e Departamento como barras horizontais ordenadas Top 8 +
   "Outros", com valor e percentual. Saem treemap e donut.
5. Heatmap Categoria × Etapa somente com chamados abertos, etapas agrupadas
   conforme o Blueprint 16, Top 8 categorias, valor dentro da célula.
6. Mini-cards de contagem de distintos saem dos KPIs; se úteis, viram linha
   de contexto sob os filtros.
7. Tabela detalhada recolhida mantida, ganhando técnico e data de abertura,
   sem coluna cortada à direita.
8. Health Score: exibir a regra de classificação vigente junto ao card
   (expander "Como é calculado") ou suspender o card até a fórmula ser
   aprovada. A divergência entre a classificação implementada e a fórmula do
   README precisa de decisão explícita (seção 10).

### 3.2 Performance

1. KPIs: Resolvidos da equipe, tempo mediano de resolução e satisfação da
   equipe com N de avaliações. Satisfação fica em uma única página (esta ou
   Executivo, decisão da seção 10), não nas duas.
2. KPI sem dado não vai para a tela: ou o cálculo é viabilizado, ou o card
   some com explicação do dado que falta.
3. Tendência por técnico como small multiples com escala comum, ou um técnico
   em destaque mais a média da equipe, com média móvel de 7 dias e fins de
   semana ocultos ou sombreados. Todo técnico do filtro aparece, inclusive
   com série zerada anotada.
4. Rankings em barras horizontais ordenadas; satisfação com eixo fixo de 0 a
   5 e N de avaliações por técnico; ranking com N pequeno sinalizado.
5. Tabela de indicadores com cabeçalhos em português, uma casa decimal, sem
   coluna vazia e sem corte. A tabela bruta diária vai para expander
   "Ver dados".

### 3.3 Demandas

1. KPIs: total da coorte, categoria líder com participação percentual,
   crescimento vs. período anterior equivalente e departamento líder.
2. Um único gráfico de categoria: barras horizontais ordenadas com percentual
   acumulado. Saem donut e tabela Top 10 que repetem a distribuição.
3. Evolução de abertos por semana com janela mínima de 12 semanas; abertura
   por categoria somente Top 5 + "Outras". Sai a linha de muitas séries com
   dois pontos.
4. Manter barras horizontais de Departamento e Top solicitantes como padrão
   de legibilidade.
5. Corrigir o delta da categoria líder e o crescimento mensal para janelas
   equivalentes, com mês parcial sinalizado.

## 4. Fora do escopo

- Alterar fórmulas de KPI, metas ou classificações aprovadas, exceto a
  exibição/ocultação do Health Score conforme decisão da seção 10.
- Páginas de Operação, Compras, RH e home (Blueprints 18 e 18).
- Novos indicadores, novas fontes de dado ou mudança de schema/sincronização.
- Ranking público de técnicos fora do produto ou qualquer uso avaliativo
  formal dos rankings.
- Editar blueprints anteriores; substituições são declaradas na seção 8.

## 5. Regras de gráfico desta sprint

1. Nenhum gráfico categórico com mais de 8 categorias visíveis; o excedente
   agrupa em "Outros" com total no tooltip.
2. Nenhuma linha com mais de 2 séries sem destaque; tendência diária usa
   média móvel de 7 dias.
3. Donut/pizza somente com até 5 fatias e pergunta de participação; treemap
   não é usado para ranking de categorias.
4. Todo gráfico exibe título, selo de escopo, N, unidade no eixo e tooltip
   com valor absoluto e percentual.
5. Cores consistentes entre páginas: abertos e fechados sempre nas mesmas
   cores; risco/idade em escala semântica única.
6. Tabela que repete gráfico só existe dentro de expander "Ver dados".

## 6. Layout e experiência

Cada página segue a anatomia do Blueprint 16: título, subtítulo-pergunta,
barra de filtros globais, até quatro KPIs, gráfico principal em largura
total, até dois secundários em meia largura, tabela acionável e expander de
dados. Estado vazio desenhado com ação de limpar filtros. Formatação pt-BR
em todos os números, sem `snake_case`, `None` ou decimal com ponto.

## 7. Arquitetura proposta

```text
components/graficos.py        # barras Top N, empilhadas, tendência, small multiples
components/kpis.py            # card padrão: valor, delta, N, escopo
pages/1_Dashboard.py          # Executivo reorganizado
pages/2_Performance.py
pages/6_Demandas.py
services/indicadores.py       # agregações puras novas/ajustadas, sem regra nova de KPI
tests/test_indicadores.py
tests/test_executivo_performance_demandas.py
```

Funções puras propostas incluem agregação Top N + Outros, série semanal de
abertos/fechados, delta vs. período anterior equivalente e participação
percentual com denominador explícito. Nomes podem ser ajustados no plano de
implementação sem alterar o escopo aprovado.

## 8. Relação com blueprints anteriores

1. **Substitui** os componentes de categoria e departamento aprovados no
   Blueprint 09 (treemap, donut e cartões de contagem) por barras Top 8 +
   Outros, mantendo as mesmas regras de cálculo e filtros.
2. **Substitui** as visualizações de Pareto, treemap e Top 10 do Blueprint 12
   por um único gráfico de categoria com percentual acumulado, mantendo
   coorte, denominadores e dimensões aprovadas.
3. **Mantém** KPIs e classificações dos Blueprints 03 e 08, salvo a decisão
   sobre exibição do Health Score.
4. Rankings e indicadores de Performance preservam as definições do
   Blueprint 03; muda apenas a apresentação e a exibição de N.

## 9. Testes e critérios de aceitação

Devem ser cobertos:

1. Top 8 + Outros soma o total da coorte e ordena por volume decrescente;
2. série semanal cobre a janela mínima e sinaliza período parcial;
3. delta compara janelas equivalentes e não mês parcial contra mês cheio;
4. heatmap contém somente abertos e etapas agrupadas, sem status de
   encerramento;
5. todo técnico filtrado aparece na tendência, inclusive com zeros anotados;
6. satisfação sempre acompanhada do N de avaliações e eixo de 0 a 5;
7. nenhum componente duplica a distribuição de categoria em Demandas;
8. selo de escopo e N presentes em todos os componentes das três páginas;
9. testes existentes de indicadores passam sem mudança de expectativa de
   cálculo.

## 10. Decisões pendentes para aprovação

Antes da implementação, as seguintes decisões precisam ser aprovadas:

1. Health Score: exibir regra atual junto ao card, aprovar fórmula numérica
   única (resolvendo a divergência com o README) ou suspender o card;
2. satisfação exibida em Performance, no Executivo ou em nenhuma das duas
   como KPI (mantida nos rankings);
3. tendência de Performance em small multiples ou técnico em destaque +
   média da equipe;
4. janela padrão das séries semanais: 12 semanas ou outra;
5. Top 8 + Outros como limite categórico padrão do produto.

## 11. Aprovação

Este blueprint aguarda aprovação explícita. Nenhuma implementação deste escopo
deve começar antes dela. Alterações posteriores neste escopo deverão seguir um
novo ciclo de revisão SPDD com o próximo número sequencial.
