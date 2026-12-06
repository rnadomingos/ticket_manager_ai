# Blueprint 04 - Proximidade visual com o dashboard Google Looker Studio

> Status: **Aprovado para implementação**  
> Sprint: Sprint 2 - refinamento do Dashboard Executivo  
> Dependência: Blueprint 03 aprovado e considerado concluído  
> Referência: Google Looker Studio/Data Studio reportado em `https://datastudio.google.com/u/0/reporting/b839be24-6dd6-4a77-9815-cdc833ba35d4/page/kVtAD`  
> Regra SPDD: nenhuma implementação deste escopo deve começar antes da aprovação explícita deste blueprint.

## 1. Contexto

O dashboard atual da Sprint 2 usa Streamlit, Plotly e filtros laterais. A página já apresenta KPIs, evolução temporal, backlog, categoria, prioridade e distribuição de SLA, mas ainda não reproduz a composição visual e a hierarquia da referência Google Looker Studio/Data Studio utilizada pela operação.

A URL informada é pública e foi aberta nesta revisão. A estrutura visual pôde ser observada, porém os dados dos componentes foram rejeitados pela sessão pública do Data Studio com `Erro do sistema`. Portanto, este blueprint separa claramente:

- decisões já viáveis pelo modelo de dados e pelo Blueprint 03;
- decisões visuais confirmadas pela captura pública;
- valores e agrupamentos que dependem dos dados da referência e não devem ser inferidos sem evidência.

## 2. Objetivo

Reorganizar o dashboard inicial para aproximar sua experiência visual e operacional da referência Google Looker Studio, preservando as regras de cálculo já validadas na Sprint 2.

Ao final desta sprint de refinamento, o usuário deverá:

1. Abrir uma tela inicial limpa e orientada à saúde operacional.
2. Identificar rapidamente totais, situação do backlog e tendência do período.
3. Navegar por filtros visíveis e consistentes.
4. Comparar categorias, prioridades e situações em gráficos compactos.
5. Usar o mesmo dashboard em viewport amplo e em resolução menor sem sobreposição de elementos.
6. Manter todos os cálculos existentes com resultados equivalentes aos da versão atual.

## 3. Viabilidade

### Viável agora

- KPI strip no topo;
- hierarquia visual em cabeçalho, filtros e área principal;
- gráficos Plotly com tema operacional neutro;
- layout responsivo em linhas e colunas Streamlit;
- filtros acima ou abaixo dos KPIs;
- gráficos compactos de tendência, backlog, categoria e prioridade;
- estado vazio sem dados;
- preservação das regras de SLA e disponibilidade dos dados;
- abertura desta página como tela inicial do aplicativo.

### Confirmado pela referência pública

- título do relatório: `Tiveo - Helpdesk`;
- título principal da página visualizada: `Metricas de Helpdesk`;
- uso de fundo azul escuro;
- presença da marca Tiveo no cabeçalho;
- componente com título `Chamados por Categoria`;
- componente visual tipo treemap nas categorias;
- componente com título `Departamento por Protocolo`;
- componente visual tipo rosca na distribuição por departamento;
- layout em grade, com painel amplo à esquerda e componentes menores à direita;
- quatro cartões inferiores à direita em fundo rosa:
  - `Protocolo`: 2,6 mil;
  - `Cliente`: 206;
  - `Categoria`: 20;
  - `Departamento`: 16;
- hierarquia visual orientada por título, conteúdo e divisões claras.

### Viável apenas após os dados da referência serem carregados

- nomes exatos de todas as demais páginas do relatório;
- ordem definitiva dos componentes fora da primeira página visualizada;
- dimensões finais dos componentes visíveis;
- tipos de gráfico específicos para os componentes ainda não identificados;
- filtros apresentados na barra superior ou lateral;
- agrupamentos adicionais não presentes no Blueprint 03;
- presença ou ausência de ranking na tela inicial;
- distribuição de anotações e segmentos laterais.

### Não viável sem novo projeto de dados

- copiar objetos da referência diretamente;
- calcular reabertura sem histórico;
- inventar percentual de SLA sem regra oficial;
- apresentar aging sem uma decisão formal de limites;
- separar chamados por equipe em dimensões não persistidas;
- reproduzir uma métrica cuja origem não exista no SQLite;
- calcular SLA por prazo enquanto `sla_status` não tiver regra confirmada.

## 4. Decisão de escopo para validação

Este blueprint adota uma direção conservadora: aproximar o dashboard inicial da referência em composição e densidade, mas não alterar o significado dos indicadores já aprovados.

A implementação futura deverá ser limitada a:

1. remodelar o Dashboard Executivo;
2. tornar o dashboard a experiência inicial da aplicação;
3. ajustar o tema visual global;
4. reorganizar filtros e gráficos;
5. ajustar responsividade e estados vazios;
6. validar regressões dos indicadores existentes.

Esta sprint não inclui:

- alteração nas regras básicas de chamado aberto/resolvido/backlog já aprovadas;
- alertas, gargalos ou insights;
- assistente IA;
- novas integrações externas;
- autenticação no Google;
- sincronização direta com o Looker Studio;
- exportação ou publicação do relatório;
- SQL ou API específica do Google;
- novas tabelas no SQLite;
- reabertura, aging ou previsão.

## 5. Referência visual necessária para aprovação visual

O PDF exportado confirmou a primeira página, incluindo os cartões inferiores e os dois componentes principais. Para concluir a comparação visual de eventuais páginas adicionais, ainda será necessário disponibilizar ao menos uma das opções abaixo:

1. uma sessão do Data Studio autorizada que carregue os dados;
2. captura ou vídeo da referência com os dados visíveis;
3. exportação PDF ou imagem do relatório completo;
4. captura separada das páginas e componentes inferiores;
5. descrição textual confirmada pelo responsável com títulos, ordem e métricas dos cartões não identificados.

Sem esse material, o documento deverá implementar uma aproximação baseada na estrutura confirmada. Não será inventado o conteúdo dos componentes que não carregaram.

## 6. Composição inicial proposta

A seguinte composição é proposta para aproximar a estrutura confirmada pelo PDF:

```text
┌────────────────────────────────────────────────────────────┐
│ TIVEO | Métricas de Helpdesk                               │
├───────────────────────────────────────────────┬────────────┤
│ Chamados por Categoria                        │ Departamento│
│ treemap                                      │ por        │
│                                               │ Protocolo  │
│                                               │ rosca      │
├───────────────────────────────────────────────┼──────┬─────┤
│ Evolução/backlog/prioridade ou conteúdo       │ Card │ Card│
│                                               ├──────┼─────┤
│                                               │ Card │ Card│
├───────────────────────────────────────────────┴──────┴─────┤
│ Tabela detalhada de chamados                               │
└────────────────────────────────────────────────────────────┘
```

Os gráficos adicionais do Blueprint 03 permanecem viáveis, mas sua posição exata deve seguir a captura completa da referência.

Esta composição é uma proposta funcional e não representa uma aprovação do layout da referência.

### Tabela inferior

A tabela deverá estar abaixo dos cards e gráficos, mostrar os chamados filtrados e admitir ordenação e paginação ou rolagem.

Colunas mínimas propostas:

- protocolo;
- assunto;
- cliente;
- categoria;
- departamento;
- prioridade traduzida;
- situação;
- status;
- técnico;
- data de abertura;
- prazo;
- data de fechamento;
- última atualização;
- quantidade de interações, quando disponível.

Tempo de trabalho não deve aparecer nesta tabela nem em cards ou gráficos desta sprint.

## 7. Hierarquia visual proposta

### Cabeçalho

- título curto;
- contexto do período ativo;
- atualização da fonte ou última sincronização, somente se esse dado puder ser consultado sem ambiguidade;
- evitar textos explicativos longos na tela.

### Filtros

- barra horizontal no desktop;
- controles empilhados em largura pequena;
- período com intervalo de datas;
- filtros separados de `Situação` e `Status`;
- opção clara `Todos` ou `Todas`;
- estado do período visível perto dos KPIs;
- Dashboard: técnico, categoria, prioridade, situação e status;
- Performance: período, técnico, categoria, situação e status;
- opções de situação/status carregadas dos valores presentes no banco, sem lista fixa que possa omitir opções novas da conta TomTicket.

### KPIs

- manter chamados abertos, resolvidos e backlog como indicadores principais;
- adicionar contagens ou cards compactos de protocolos, clientes, categorias e departamentos;
- incluir satisfação e tempo médio de resolução apenas quando houver dados válidos;
- não exibir tempo de trabalho ou tempo decorrido, pois não são usados nesta análise;
- valores indisponíveis serão explicitados como `Indisponível`;
- labels devem ser comparáveis em tamanho e hierarquia;
- os cards devem operar sob os mesmos filtros da página.

### Gráficos

- títulos objetivos;
- legenda curta;
- eixos legíveis;
- tooltips com quantidade e período;
- cores consistentes entre aberta, resolvida e backlog;
- estados vazios no próprio painel;
- altura estável para evitar reposicionamento durante filtros;
- treemap de categoria inspirado no painel `Chamados por Categoria`;
- rosca de departamento inspirada no painel `Departamento por Protocolo`;
- gráfico de chamados por prioridade com rótulos legíveis;
- linha ou barras de chamados abertos/resolvidos por período;
- cartões compactos rosa para contagens principais;
- tabela inferior com chamados, respeitando os filtros da página.

### Dados ilustrativos confirmados no PDF

Os seguintes rótulos e proporções aparecem na exportação usada como referência visual:

- categorias: `NBS`, `Email`, `Aplicativos`, `Outros`, `Manut. Equipamento`, `Novo Funcionário`, `Impressoras`, `Telefonia`, `Único`, `Orgarn/Compr...`;
- departamentos: `Pessoas & Finance`, `Vendas`, `RH`, `Administração`, `Fiscal` e `Peças`;
- cards ilustrativos: `Protocolo=2,6 mil`, `Cliente=206`, `Categoria=20`, `Departamento=16`;
- a proporção da categoria `NBS` aparece próxima de `42,57%` na exportação.

Esses valores são históricos da exportação. Eles não devem ser usados como dados padrão, fixtures permanentes ou regras de cálculo. O dashboard deve continuar lendo o SQLite atual e exibindo o período filtrado.

## 8. Regras de dados preservadas

Nenhuma alteração visual poderá alterar as seguintes regras aprovadas no Blueprint 03:

- chamado aberto: `data_fechamento IS NULL`;
- chamado resolvido: `data_fechamento IS NOT NULL`;
- backlog: mesmos registros abertos no período;
- tempo médio: média de `tempo_resolucao` válido em chamados fechados;
- satisfação: média de `avaliacao_nota` válida;
- SLA: distribuição de `sla_status`, sem percentual derivado;
- evolução diária: dias vazios preenchidos com zero;
- backlog histórico: abertura até o fim do dia e fechamento posterior ao fim do dia;
- categoria ou prioridade ausente: `Sem categoria` ou `Sem prioridade`.

A tela não deverá apresentar dados de reabertura ou aging até haver um novo blueprint e mudanças no modelo.

## 8.1 Prioridade

A carga real persistida contém os códigos `1`, `2`, `3` e `4`; não contém nomes completos no campo normalizado. A documentação oficial TomTicket define:

- `1`: Baixa;
- `2`: Normal;
- `3`: Alta;
- `4`: Urgente.

A interface deve evitar mostrar apenas `1/2/3/4`. Para a proposta de domínio solicitada nesta revisão:

- `1`: Baixa;
- `2`: Média;
- `3`: Alta;
- `4`: Crítica.

Decisão aprovada: os códigos da API serão exibidos como `Baixa`, `Média`, `Alta` e `Crítica`, com o mapeamento `1 -> Baixa`, `2 -> Média`, `3 -> Alta` e `4 -> Crítica`. O título atual da aplicação não será alterado nesta implementação.

## 8.2 Situação e status

Situação e status são campos distintos e possuem filtros independentes.

No payload real foi identificado que a normalização atual procura `name`, mas os objetos podem usar `description` para situação e status. A implementação desta revisão deverá normalizar pelo campo disponível:

- situação: `situation.description` ou `situation.name`;
- status: `status.description` ou `status.name`;
- preservados junto com `situacao_id` e `status_id`.

Situação não deve ser confundida com status. O dashboard deverá separar os controles e os filtros.

A lista fornecida pelo usuário serve como referência operacional:

- situações conhecidas incluem aguardando interação do atendente, sem atendente vinculado, respostas pendentes, em andamento, dependência de terceiros e respondido pelo atendente;
- status conhecidos incluem aguarda cliente, aguardando atualização, em andamento, solucionado, stand-by e vinculado, além dos estados comerciais e de preparação fornecidos.

As opções exibidas devem ser derivadas dos dados persistidos. A lista fixa não substitui o catálogo retornado pela API.

## 8.3 Interações por técnico e por dia

A Performance deverá mostrar um gráfico diário com a quantidade de respostas realizadas por atendente.

Definição inicial proposta:

- contar somente respostas `TicketReply.sender_type = A`;
- agrupar pela data da resposta;
- atribuir a resposta ao técnico atualmente vinculado ao chamado;
- considerar separadamente técnicos, categorias e status/situação aplicáveis ao chamado;
- preencher dias sem respostas com zero;
- apresentar também tabela diária por técnico.

Esta primeira interpretação não prova o autor histórico de cada resposta, pois `ticket_replies` atualmente não persiste `sender_id` nem `sender_name`. Se o usuário precisar da autoria histórica real, o modelo deverá ser ampliado em nova revisão SPDD para persistir o agente da resposta e recalcular detalhes existentes. A implementação aprovada desta revisão não deve afirmar autoria histórica que os dados não suportam.

## 9. Tema e estilos

O tema deverá ser implementado por configuração e CSS Streamlit mínimo:

- fundo azul escuro, conforme observado na referência;
- cabeçalho com marca Tiveo e título institucional curto;
- componentes sem excesso de bordas decorativas;
- cores consistentes para estados, com cartões de destaque em rosa conforme a referência;
- prioridade visual em dados, não em ornamentos;
- tipografia legível em desktop e mobile;
- espaçamento uniforme;
- gráficos com margens controladas;
- sem dependência de SVG decorativo;
- sem novas bibliotecas visuais além de Streamlit e Plotly já aprovados.

As cores exatas da referência deverão ser confirmadas visualmente antes da implementação.

## 10. Responsividade

O layout deverá usar larguras proporcionais e breakpoints práticos:

- desktop amplo: KPIs em uma linha e gráficos em grades de duas ou três colunas;
- desktop estreito: KPIs em duas linhas;
- tablet: filtros empilhados e gráficos em uma ou duas colunas;
- mobile: KPIs verticalizados e gráficos em largura integral.

Os elementos não poderão:

- sobrepor títulos;
- cortar labels;
- alterar a altura dos gráficos de maneira imprevisível;
- transformar tooltips em conteúdo principal;
- exigir scroll horizontal para a leitura básica.

## 11. Arquitetura prevista

A implementação prevista permanece simples:

```text
app.py
pages/1_Dashboard.py
services/indicadores.py
services/tema_dashboard.py          # somente se necessário
assets/                            # somente logos, fontes ou imagens confirmadas
```

É preferível manter os cálculos em `services/indicadores.py`. Arquivos visuais adicionais só serão criados quando realmente necessários para o tema ou layout.

Nenhuma mudança nesta versão deverá exigir:

- migrar o banco;
- criar novas tabelas;
- criar novos serviços externos;
- executar sincronização pela interface;
- chamar a API TomTicket na página.

A correção de situação/status fica limitada à normalização já existente e ao preenchimento dos campos atuais em futuras sincronizações. Persistir a autoria direta de cada interação ficaria fora desta revisão e exigiria ampliar `ticket_replies` e uma nova carga dos detalhes.

## 12. Testes previstos

### Testes de regressão

- chamados abertos e resolvidos permanecem iguais;
- backlog diário permanece igual;
- evolução diária permanece igual;
- categorias e prioridades preservam grupos fallback;
- prioridade recebe tradução aprovada e valores desconhecidos ficam como `Sem prioridade` ou código original;
- situação e status são normalizados separadamente a partir de `description` ou `name`;
- distribuição de SLA não cria percentuais;
- filtros continuam afetando os mesmos indicadores;
- filtros separados de situação e status funcionam no Dashboard e na Performance;
- interações `A` são agrupadas por dia e técnico atribuído ao chamado;
- tabela inferior respeita período e filtros;
- períodos vazios continuam mostrando estado claro;
- valores nulos continuam como indisponível.

### Testes de interface

- renderização em desktop amplo;
- renderização em desktop estreito;
- renderização em tablet;
- renderização em mobile;
- screenshot para comparação com a referência aprovada;
- ausência de overlap em títulos, filtros e tooltips;
- ausência de scroll horizontal;
- gráficos vazios não lançam exceções;
- prioridade não exibe apenas códigos `1/2/3/4` depois da tradução aprovada;
- situação e status aparecem em filtros independentes;
- não há cards ou gráficos mostrando tempo de trabalho;
- interações diárias exibem dias vazios como zero;
- tabela inferior é paginável ou rolável sem quebrar o layout.

### Critérios de aceitação

- a tela inicial está mais próxima da referência aprovada em hierarquia e densidade;
- os nomes e cálculos existentes permanecem válidos;
- o período e os filtros permanecem acessíveis;
- nenhuma métrica não definida é inventada;
- prioridade usa nomes aprovados e não rótulos numéricos;
- situação e status permanecem dimensionamentos independentes;
- Performance permite filtrar técnico, categoria, situação e status;
- a tabela inferior permite análise detalhada dos chamados;
- interações de atendente podem ser analisadas por dia independentemente da quantidade de chamados;
- desktop e mobile apresentam leitura coerente;
- não há regressão nos 25 testes ou na nova suíte visual/funcional;
- a direção visual foi validada a partir da referência observável.

## 13. Ordem sugerida de implementação

Se aprovado, a implementação deverá seguir esta ordem:

1. validar uma captura ou acesso à referência;
2. registrar a lista confirmada de métricas e componentes;
3. criar o tema visual base;
4. reorganizar o cabeçalho e os filtros;
5. redesenhar os cartões;
6. ajustar a grade de gráficos;
7. revisar responsividade;
8. executar regressões e testes visuais;
9. apresentar o resultado para validação.

## 14. Aprovação

Este blueprint autoriza uma reformulação visual conservadora do dashboard inicial, não uma cópia funcional ou visual do Google Looker Studio baseada em suposição.

A aprovação visual da referência ainda depende de material compartilhado ou acesso autorizado. Alterações em métricas, layout aprovado ou regras de dados deverão gerar uma nova revisão SPDD.
