# Blueprint 03 - Dashboard Executivo e Performance

> Status: **Aguardando aprovação**  
> Sprint: Sprint 2 - dashboard, KPIs, gráficos e rankings  
> Dependência: Blueprint 01 e Blueprint 02 da Sprint 1 aprovados e implementados  
> Regra SPDD: nenhuma implementação deste escopo deve começar antes da aprovação explícita deste blueprint.

## 1. Contexto

A Sprint 1 entregou a integração com a API TomTicket, o banco SQLite, a sincronização paginada e incremental, os campos personalizados, as interações e os detalhes dos chamados.

O README do projeto define para a Sprint 2:

- Dashboard executivo;
- KPIs;
- gráficos;
- rankings de performance da equipe.

Esta sprint usa exclusivamente os dados já persistidos. Não haverá sincronização automática adicional, chamadas diretas à API a partir das telas ou processamento paralelo a partir de arquivos externos.

## 2. Objetivo

Entregar uma interface web operacional em Streamlit que permita visualizar o estado atual da operação de Service Desk e comparar a performance dos técnicos com filtros simples e reproduzíveis.

Ao final desta sprint, o usuário deverá conseguir:

1. Executar a aplicação localmente.
2. Selecionar período e dimensões de análise.
3. Consultar KPIs principais.
4. Visualizar gráficos executivos.
5. Consultar o ranking de técnicos pelos indicadores disponíveis.
6. Navegar por uma tela de dashboard e uma tela de performance.

## 3. Escopo confirmado

A Sprint 2 contempla:

1. Aplicação Streamlit.
2. Página principal de dashboard executivo.
3. Página de performance da equipe.
4. Módulo interno de indicadores baseado no banco SQLite.
5. Filtros compartilhados de período e dimensões.
6. KPIs, gráficos e rankings definidos neste documento.
7. Estados vazios e tratamento explícito de banco sem dados.
8. Testes automatizados dos cálculos e da aplicação disponível.

### Estrutura esperada

```text
app.py
pages/
  1_Dashboard.py
  2_Performance.py
services/
  indicadores.py
  relatorios.py           # opcional, somente se a carga exceder um módulo simples
components/               # opcional; somente componentes reutilizáveis comprovadamente necessários

tests/
  test_indicadores.py
  test_dashboard.py
```

A criação de arquivos adicionais será limitada ao necessário. O nome `app.py` será mantido no README como ponto de entrada do Streamlit.

## 4. Fora do escopo

Não serão implementados nesta sprint:

- Operação detalhada, aging, top filas ou top problemas do módulo futuro de Operação.
- Motor de alertas.
- Gargalos automatizados.
- Insights gerados por regras ou IA.
- Assistente conversacional.
- Microsoft Teams, Outlook, SharePoint, Microsoft Fabric ou e-mail.
- Sincronização automática agendada.
- Previsões e forecast.
- Exportação de relatórios.
- Autenticação e controle de usuários.
- Implantação em nuvem ou PostgreSQL.
- Persistência de novas métricas derivadas no banco.

Reabertura não será implementada nesta sprint, pois o histórico completo de situações/status não é persistido pelo Blueprint 02.

## 5. Dados e fonte única

A aplicação lerá somente o SQLite configurado em `SQLITE_DATABASE_PATH` por meio de `database/repository.py` ou de consultas encapsuladas em `services/indicadores.py`.

Os campos da tabela `tickets` usados nesta sprint são:

- `ticket_id`;
- `assunto`;
- `situacao_nome`;
- `status_nome`;
- `data_abertura`;
- `data_fechamento`;
- `prazo`;
- `ultima_atualizacao`;
- `tecnico_nome`;
- `categoria_nome`;
- `prioridade`;
- `tempo_trabalho`;
- `tempo_decorrido`;
- `tempo_resolucao`;
- `avaliacao_nota`;
- `sla_status`.

As tabelas `ticket_replies`, `ticket_details` e `TicketCustomFieldValue` poderão ser usadas apenas para indicadores explicitamente definidos nesta sprint. Nesta primeira interface, os campos personalizados não são necessários para os gráficos básicos.

Os timestamps serão interpretados no timezone local exibido pela aplicação? Não: os dados SQLite armazenados estão sem timezone. As conversões serão feitas como datetimes ingênuas, usando a mesma convenção já usada pela aplicação. Períodos serão montados com datas inclusivas no calendário local e sem suposição de timezone.

## 6. Definições dos indicadores

As regras abaixo evitam ambiguidades entre a interface e os testes.

### 6.1 Chamados abertos

Chamado aberto quando `data_fechamento` for nula.

Se `situacao_nome` ou `status_nome` indicar explicitamente fechamento, mas `data_fechamento` estiver nula por inconsistência da origem, a aplicação não poderá usar essa divergência para alterar o contador sem uma regra validada. Nesta sprint, prevalece `data_fechamento IS NULL`.

### 6.2 Chamados resolvidos

Chamado resolvido quando `data_fechamento` não for nula.

### 6.3 Backlog

Mesmo conjunto dos chamados abertos no período filtrado: `data_fechamento IS NULL`.

O período será aplicado pela `data_abertura` do chamado, não pela `ultima_atualizacao`.

### 6.4 Tempo médio de resolução

Média de `tempo_resolucao` quando o campo não for nulo e o chamado estiver fechado no período.

O campo `tempo_trabalho` não substituirá `tempo_resolucao`; `tempo_trabalho` representa trabalho registrado e não necessariamente o tempo total de resolução.

Quando não houver valor válido, exibir `Indisponível`, sem converter o resultado em zero.

### 6.5 Índice de satisfação

Média de `avaliacao_nota` para avaliações não nulas no período. Se não houver avaliações, exibir `Indisponível`.

A aplicação não normaliza a nota para escala percentual sem uma escala oficial confirmada. A tela exibirá a média na escala originalmente recebida pela API.

### 6.6 SLA

A sprint utilizará `sla_status` como dado persistido pela origem/sincronização.

Como o modelo atual não contém uma regra oficial implementada para derivar SLA, a aplicação não recalculará SLA a partir de `prazo` nesta versão. A tela deverá:

- contar registros cujo `sla_status` esteja preenchido;
- exibir uma distribuição por valor normalizado, removendo vazios e normalizando texto apenas por trim/case;
- exibir `Indisponível` quando não houver registros com `sla_status`.

É obrigatório que a tela não apresente um percentual sem uma regra definida de quantos registros estão dentro ou fora do SLA.

## 7. Dashboard executivo

### Filtros

A página terá controles para:

- Período inicial;
- Período final;
- Técnico;
- Categoria;
- Prioridade;
- Situação/status.

Os filtros não serão obrigatórios. Por padrão:

- período: últimos 30 dias, calculados pela data atual menos 29 dias até hoje;
- técnico: todos;
- categoria: todas;
- prioridade: todas;
- situação/status: todos.

Os filtros devem aplicar-se aos mesmos dados que alimentam os KPIs e gráficos da página.

### KPIs

Exibir em cards:

1. Chamados abertos;
2. Chamados resolvidos;
3. Backlog;
4. SLA disponível/distribuição;
5. Tempo médio de resolução;
6. Índice de satisfação.

Chamados abertos e backlog podem ter valores iguais por definição. Isso deve ser aceito e explicado no tooltip ou texto secundário, não escondido.

### Gráficos

#### Evolução de chamados

- Tipo: linha;
- Eixo X: dia;
- Eixo Y: quantidade;
- Séries: chamados abertos no dia e chamados resolvidos no dia;
- Bases: `data_abertura` para abertos/criados e `data_fechamento` para resolvidos;
- Preencher dias sem evento com zero.

#### Backlog

- Tipo: área;
- Eixo X: dia;
- Eixo Y: chamados ainda abertos;
- Cálculo: chamados cuja `data_abertura <= dia 23:59:59` e (`data_fechamento` nula ou `data_fechamento > dia 23:59:59`).

Se `data_abertura` não existir, o chamado não entra em nenhuma série temporal.

#### Chamados por categoria

- Tipo: barra horizontal ou vertical;
- Dimensão: `categoria_nome`;
- Métrica: quantidade;
- Chamados sem categoria: agrupados como `Sem categoria`.

#### Chamados por prioridade

- Tipo: rosca;
- Dimensão: `prioridade`;
- Métrica: quantidade;
- Chamados sem prioridade: agrupados como `Sem prioridade`.

#### Distribuição de SLA por período

- Tipo: linha;
- Dimensão temporal: dia;
- Série: valores de `sla_status` encontrados no período;
- Exibir somente dias com dados disponíveis;
- Não calcular percentual ou cor sem significado aprovado.

## 8. Performance da equipe

### Indicadores

A página de performance deve mostrar:

- Chamados atendidos;
- Chamados resolvidos;
- Tempo médio de resolução;
- Índice de satisfação;
- Quantidade de chamados com primeira interação no período;
- Quantidade de interações de usuário/cliente;
- Quantidade de interações de atendente/agente.

Chamados atendidos: chamados no período com `tecnico_nome` preenchido, agrupados pelo técnico.

Chamados resolvidos: chamados com `data_fechamento` no período e técnico atribuído no registro atual.

Tempo médio de resolução: média de `tempo_resolucao` entre os chamados resolvidos do técnico.

Satisfação: média de `avaliacao_nota` por técnico.

Chamados com primeira interação no período:

- usa `ticket_details.first_reply_date`;
- conta uma vez por chamado;
- considera somente `first_reply_date` dentro do período;
- não usa a quantidade de respostas como substituto da primeira interação.

Interações por tipo:

- conta registros em `ticket_replies` por `ticket_id`;
- `C` representa cliente/usuário;
- `A` representa atendente/agente;
- aplica o período pela coluna `date` da interação.

Para esses indicadores, o técnico atribuído ao chamado no período é o valor atual de `tecnico_nome`, pois o Blueprint 01 não persistiu histórico de atribuição por resposta.

### Rankings

Os rankings disponíveis serão:

- Maior produtividade: mais chamados resolvidos;
- Melhor satisfação: maior média de `avaliacao_nota`;
- Menor tempo médio: menor média de `tempo_resolucao`.

Os rankings serão calculados apenas entre técnicos com dados suficientes:

- produtividade: pelo menos um chamado resolvido;
- satisfação: pelo menos uma avaliação não nula;
- tempo médio: pelo menos um tempo de resolução válido.

Não incluirá ranking de SLA por técnico nesta sprint, pois não existe uma regra oficial de SLA derivada no modelo atual.

A comparação pode ser mostrada em tabela, com indicadores, ou em três rankings separados. O detalhamento visual fica sujeito à implementação aprovada, mas a ordem e os critérios são fixos.

## 9. Arquitetura técnica

A leitura será feita pela camada de serviço:

```text
Streamlit -> services/indicadores.py -> Repository/SQLAlchemy -> SQLite
```

Responsabilidades:

- `app.py`: ponto de entrada, configuração da página e navegação.
- `pages/1_Dashboard.py`: composição da visão executiva.
- `pages/2_Performance.py`: composição da visão de equipe.
- `services/indicadores.py`: funções puras ou testáveis para consultas, agregação e ranking.
- `database/repository.py`: acesso centralizado ao SQLite e criação do schema necessário.

Cada filtro será convertido em um objeto de período/dimensões comum e passado às funções de indicador. Funções de cálculo não devem depender diretamente de componentes Streamlit.

O Streamlit pode usar cache apenas para consultas determinísticas e observar cache invalidado pelo usuário ou por uma execução registrada. O primeiro uso deverá testar corretamente contra SQLite temporário antes de otimizações.

## 10. Dependências

Adicionar ao projeto após aprovação:

- `streamlit`;
- `plotly`;
- `pandas` ou outra estrutura tabular já compatível com o ecossistema.

A opção preferida é `pandas` somente para transformação tabular necessária à Plotly. Não adicionar framework adicional de dashboard.

Manter `SQLAlchemy`, `Pydantic Settings` e `httpx` já definidos pela Sprint 1.

## 11. Comandos previstos

Aplicação:

```bash
streamlit run app.py
```

Testes:

```bash
pytest
```

O uso do ambiente virtual e do gerenciador do projeto deve seguir o `pyproject.toml` aprovado.

## 12. Estados da interface

A interface deverá tratar:

- banco inexistente;
- banco sem chamados;
- filtros que não encontram registros;
- campo opcional nulo;
- ausência de avaliações;
- ausência de tempos de resolução;
- ausência de `sla_status`;
- ausência de interações;
- ausência de técnico/categoria/prioridade.

Estados vazios devem mostrar uma mensagem clara e não zerar métricas indisponíveis. Quantidades podem ser zero; médias e indicadores percentuais podem ser `Indisponível`.

## 13. Testes e critérios de aceitação

### Testes unitários

- Cálculo de chamados abertos e resolvidos.
- Cálculo de backlog por data.
- Média de resolução ignorando nulos.
- Média de satisfação ignorando nulos.
- Evolução diária com dias vazios preenchidos por zero.
- Chamados por categoria e prioridade com grupos fallback.
- Distribuição de `sla_status` sem inventar percentual.
- Ranking de produtividade.
- Ranking de satisfação exigindo avaliações válidas.
- Ranking de menor tempo médio exigindo tempos válidos.
- Contagem de chamadas com primeira interação.
- Contagem separada de interações `C` e `A`.
- Aplicação de filtros combinados.

### Testes de integração

- Inicialização da aplicação contra banco SQLite temporário.
- Criação do dashboard sem dados.
- Criação do dashboard com tickets representativos.
- Inicialização da página de performance.
- Renderização dos gráficos Plotly com datasets vazios e completos.

### Critérios de aceitação

- O usuário consegue iniciar a interface por `streamlit run app.py`.
- Há uma página de Dashboard Executivo e uma página de Performance da Equipe.
- Os filtros alteram todas as visualizações da página correspondente.
- Chamados abertos são definidos por `data_fechamento` nula.
- Chamados resolvidos são definidos por `data_fechamento` não nula.
- Médias ignoram valores nulos e mostram indisponível quando não houver dados válidos.
- Evoluções temporais têm dias vazios preenchidos com zero.
- Rankings seguem os critérios deste blueprint.
- Interações são separadas por `C` e `A` e periodizadas pela data da interação.
- Nenhum percentual de SLA é inventado sem campo definido.
- Nenhuma operação desta sprint modifica dados persistidos.

## 14. Aprovação

Este blueprint inicia a Sprint 2 e deverá ser aprovado explicitamente antes de qualquer implementação.

Qualquer alteração posterior exigirá uma nova revisão SPDD com próximo número sequencial.
