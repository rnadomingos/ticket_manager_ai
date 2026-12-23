# Blueprint 18 - Reorganização de Backlog & Aging, Gargalos e SLA

> Status: **Aguardando aprovação**  
> Sprint: Sprint 12 - Gráficos legíveis e sem duplicação (parte 2: Operação)  
> Dependência: Sprint 11 (Blueprint 17) concluída  
> Referência: avaliação somente leitura das páginas em 22/12/2026  
> Regra SPDD: nenhuma implementação deste escopo deve começar antes da aprovação explícita deste blueprint.

## 1. Contexto

As três páginas de Operação já possuem os melhores subtítulos de escopo do
produto (Aging, SLA e Gargalos explicam a própria população), mas a leitura
ainda é prejudicada por denominadores ambíguos e gráficos sobrecarregados:

1. **Aging:** idade média de 133,8 dias distorcida por uma máxima de 1.912
   dias, sem mediana; barras agrupadas faixa × técnico com dezenas de
   barrinhas ilegíveis; heatmap em meia largura com rótulos cortados; ranking
   de chamados críticos sem idade, técnico ou data visíveis; e convivência
   não explicada entre filtro de período de 30 dias e backlog de anos.
2. **Gargalos:** coorte do período (137 ainda abertos no retrato avaliado)
   sem ponte visual com o backlog total (348); KPI de sem atualização maior
   que o universo de críticos sem denominador; tabelas duplicando os gráficos
   com percentuais sem formatação; ranking ordenado por contagem, não por
   tempo parado; "funil" que é barra horizontal em ordem invertida do
   processo, com etapa zerada mantida.
3. **SLA:** dois gauges enormes ocupando a primeira tela; KPIs de escopo
   confuso ("Dados insuficientes" na casa dos quinze mil e "Em curso" acima
   do backlog, contra período de 30 dias); tendência mensal com eixo semanal
   de um único mês e legendas `snake_case`; ranking por técnico não ordenado,
   com 100% baseado em N=1 e decimais longos; tabela detalhada com valores
   `None` e colunas cortadas.

Esta sprint aplica às páginas de Operação o contrato de escopo do
Blueprint 16 e os padrões de gráfico do Blueprint 17, sem alterar metas,
faixas ou fórmulas aprovadas.

## 2. Objetivo

Responder, com denominador sempre visível, a três perguntas:

1. Backlog & Aging: "Há quanto tempo o backlog está parado e com quem?"
2. Gargalos: "Onde a coorte do período trava?"
3. SLA: "Estamos cumprindo as metas de primeira resposta e de solução?"

## 3. Escopo proposto

### 3.1 Backlog & Aging

1. Subtítulo mantém a definição atual e declara explicitamente se o filtro de
   período se aplica ao snapshot; a proposta é não aplicar ao backlog atual,
   apenas aos demais filtros globais, com o selo `Backlog atual` do
   Blueprint 16.
2. KPIs: backlog atual, idade mediana, p90 de idade e backlog acima de 90
   dias com percentual do backlog. Idade média e máxima saem dos KPIs; a
   máxima aparece na tabela de críticos.
3. Gráfico principal: barras por faixa de idade aprovada, ordenadas, com cor
   semântica crescente, rótulo de valor e percentual em cada barra.
4. Faixa × técnico como barras empilhadas por técnico (um barra por técnico,
   segmentos por faixa), ordenadas pelo volume acima de 90 dias.
5. Heatmap categoria × técnico acima de 90 dias em largura total, Top 8
   categorias, valor na célula e rótulos legíveis.
6. Tabela de chamados críticos com protocolo, idade em dias, técnico,
   categoria, prioridade e última atualização, ordenada por idade
   decrescente.

### 3.2 Gargalos

1. Ponte de denominadores no topo da página, no formato: "Coorte do período:
   X ainda abertos de Y abertos · Backlog total atual: Z", com os selos de
   escopo correspondentes.
2. Etapas do fluxo em barras horizontais na ordem do processo, de cima para
   baixo, com N e percentual de conversão entre etapas. O nome "funil" só é
   usado se houver conversão calculada; etapa zerada é omitida ou anotada.
3. Todo KPI exibe denominador (ex.: "Sem atualização há 7d+: 47 de 137,
   34%"), nunca número maior que seu universo de referência sem explicação.
4. Ranking de gargalos ordenado por tempo parado mediano, com N ao lado;
   contagem vira coluna secundária.
5. Tabelas que duplicam gráficos vão para expander "Ver dados"; percentuais
   formatados com uma casa e vírgula decimal.

### 3.3 SLA

1. Gauges substituídos por dois cards de meta: percentual de cumprimento,
   meta aprovada, N avaliável, N sem dado e delta vs. período anterior
   equivalente, com barra de progresso até a meta.
2. Escopo dos KPIs corrigido e rotulado: a leitura principal é a coorte do
   período; "dados insuficientes" e "em curso" são quantificados dentro
   dessa coorte, separados do percentual, e qualquer leitura histórica usa o
   selo `Histórico`.
3. Tendência de SLA por semana, janela mínima de 12 semanas, no máximo duas
   séries (primeira resposta e solução), cores bem distintas e legendas em
   português.
4. Ranking por técnico ordenado, com N avaliável ao lado de cada percentual e
   sinalização visual para N pequeno; 100% com N=1 não lidera o ranking sem
   esse aviso.
5. SLA por categoria em barras horizontais Top 8 + "Outras", com linha da
   meta aprovada.
6. Tabela detalhada sem valores `None` (usar "—" com explicação de sem dado),
   colunas-chave primeiro e sem corte à direita.

## 4. Fora do escopo

- Alterar metas de SLA, base de horas (corridas ou úteis), faixas de aging,
  status críticos ou fórmulas aprovadas nos Blueprints 10, 11 e 13.
- Criar histórico de transições de status ou medir tempo acumulado por etapa
  além do que os dados atuais suportam.
- Alertas automáticos, notificações ou ações sobre chamados.
- Páginas de Executivo, Performance, Demandas, Compras, RH e home
  (Blueprints 17 e 18).
- Editar blueprints anteriores; substituições são declaradas na seção 8.

## 5. Regras de denominador e qualidade de dado

1. Percentual de SLA é calculado somente sobre avaliáveis (OK + NOK);
   "em curso" e "dados insuficientes" são exibidos ao lado, nunca dentro do
   denominador sem declaração.
2. Idade do backlog é resumida por mediana e p90; média, se exibida, vai para
   tooltip com N.
3. Ranking com N abaixo do mínimo aprovado é sinalizado e não recebe destaque
   visual de melhor desempenho.
4. Chamado sem data de abertura não participa de métricas de idade e é
   contado à parte como dado insuficiente, conforme regra já aprovada.

## 6. Layout e experiência

Anatomia do Blueprint 16 em todas as páginas, com a ponte de denominadores de
Gargalos logo abaixo do subtítulo. Formatação pt-BR, cabeçalhos em português,
estado vazio desenhado e selo de escopo com N em cada componente.

## 7. Arquitetura proposta

```text
pages/4_Aging.py              # Backlog & Aging reorganizado
pages/7_Gargalos.py
pages/5_SLA.py
components/graficos.py        # reutiliza padrões do Blueprint 17
components/kpis.py
services/indicadores.py       # mediana/p90, conversão entre etapas, denominadores
tests/test_indicadores.py
tests/test_operacao_reorganizacao.py
```

Funções puras propostas incluem resumo de idade por mediana e p90,
empilhamento faixa × técnico, conversão entre etapas da coorte e resumo de
SLA com denominadores explícitos. Nomes podem ser ajustados no plano de
implementação sem alterar o escopo aprovado.

## 8. Relação com blueprints anteriores

1. **Mantém** faixas, elegibilidade e ranking do Blueprint 10; muda o resumo
   estatístico exibido (mediana/p90) e a forma dos gráficos.
2. **Mantém** metas, fórmulas e elegibilidade do Blueprint 11; muda a
   apresentação (cards de meta no lugar de gauges) e o rótulo de escopo dos
   KPIs de dados insuficientes e em curso.
3. **Mantém** população, status críticos e regras de evidência do
   Blueprint 13; muda a ordem do ranking para tempo parado mediano e exige
   denominador em todos os KPIs. Registra-se que o texto de aprovação do
   Blueprint 13 permanece como aguardando aprovação apesar de implementado;
   a regularização desse registro é decisão da seção 10, sem reescrever o
   documento original.
4. Subtítulos de escopo atuais das três páginas são preservados como padrão.

## 9. Testes e critérios de aceitação

Devem ser cobertos:

1. mediana e p90 de idade com conjunto conhecido, incluindo outlier extremo;
2. snapshot de backlog ignora o período e respeita os demais filtros
   globais, conforme decisão aprovada;
3. barras empilhadas faixa × técnico somam o backlog filtrado;
4. ponte de denominadores de Gargalos reconcilia coorte e backlog total;
5. conversão entre etapas calculada somente sobre a coorte declarada;
6. percentual de SLA usa somente avaliáveis, com em curso e dados
   insuficientes fora do denominador e exibidos ao lado;
7. ranking de SLA ordenado, com N e sinalização de N pequeno;
8. nenhum componente exibe `None`, `snake_case` ou percentual sem formatação;
9. testes existentes de Aging, Gargalos e SLA passam sem mudança de
   expectativa de cálculo.

## 10. Decisões pendentes para aprovação

Antes da implementação, as seguintes decisões precisam ser aprovadas:

1. filtro de período não se aplica ao snapshot de backlog (proposta da
   seção 3.1) ou se aplica com rótulo explícito;
2. N mínimo para destaque em ranking de SLA (proposta: sinalizar abaixo de 10
   avaliáveis);
3. ranking de Gargalos por tempo parado mediano como critério principal;
4. cards de meta substituindo os gauges de SLA;
5. regularizar o registro de aprovação do Blueprint 13 em documento de
   índice, sem editar o blueprint original;
6. meta percentual de cumprimento de SLA exibida nos cards, confirmando a
   meta já registrada no projeto.

## 11. Aprovação

Este blueprint aguarda aprovação explícita. Nenhuma implementação deste escopo
deve começar antes dela. Alterações posteriores neste escopo deverão seguir um
novo ciclo de revisão SPDD com o próximo número sequencial.
