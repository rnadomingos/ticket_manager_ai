# Blueprint 16 - Escopo explícito, menus agrupados e filtros globais

> Status: **Aprovado**  
> Sprint: Sprint 10 - Fundação da reorganização da experiência  
> Dependência: Sprint 9 (Blueprint 15) do responsável pelo produto  
> Referência: avaliação somente leitura das 10 páginas em 22/12/2026 e blueprint de reorganização página a página entregue na mesma data  
> Regra SPDD: nenhuma implementação deste escopo deve começar antes da aprovação explícita deste blueprint.

## 1. Contexto

A avaliação das páginas em execução e a leitura do código identificaram que o
principal problema atual não é visual, e sim de contrato de dados:

1. `load_tickets` carrega, numa única população sem nome, chamados abertos de
   qualquer idade somados a chamados fechados no período. Cada página deriva
   seus KPIs dessa população de um jeito, e nenhum número na tela declara a
   qual conjunto pertence. Convivem, sem rótulo, coorte do período (911
   chamados em Demandas no retrato avaliado), backlog atual (348) e histórico
   completo (15.083 registros em "Dados insuficientes" no SLA).
2. Os filtros vivem na sidebar de cada página, ocupando cerca de 1,5 tela de
   rolagem, repetidos com variações não explicadas entre páginas (Performance
   sem Prioridade, Gargalos com filtro adicional, RH com categoria
   pré-preenchida). Não há persistência entre páginas, botão limpar, presets
   de período nem contador do recorte resultante.
3. "Situação" e "Status" coexistem como filtros sem definição exibida, e
   faltam filtros de Departamento e Cliente, dimensões que os gráficos já
   exibem.
4. O menu lateral é uma lista plana com três itens contendo "Dashboard",
   mistura de inglês e português, item sem acento ("Gestao Tecnicos") e a
   página administrativa editável intercalada entre visões analíticas.
5. O filtro de técnico sempre inclui chamados sem técnico, mesmo quando há
   técnicos selecionados, sem que isso seja declarado na interface.
6. `load_filter_options` carrega todos os tickets a cada página e não há
   cache em nenhum ponto do app, o que explica a lentidão percebida.

Este blueprint é a fundação da reorganização dividida nos Blueprints 16 a 19.
Ele não redesenha gráficos página a página; ele define escopo, navegação e
filtros para que os blueprints seguintes tenham um contrato estável.

## 2. Objetivo

Dar nome e rótulo a cada população de chamados, agrupar a navegação por
pergunta de gestão e tornar os filtros globais, persistentes e auditáveis,
sem alterar nenhuma regra de cálculo de KPI já aprovada.

Ao final desta sprint:

1. Todo KPI, gráfico e tabela exibe selo de escopo e N.
2. O menu lateral é agrupado e renomeado, sem item chamado só "Dashboard".
3. Os filtros globais vivem numa barra no topo do conteúdo, persistem entre
   páginas e podem ser limpos em um clique.
4. Departamento entra como filtro global; Situação e Status ganham definição
   exibida e, se aprovado, agrupamento em etapas do fluxo.
5. A população carregada por `load_tickets` passa a ter nome e contrato
   documentados, com testes que travam esse contrato.

## 3. Escopo proposto

1. Definir os três escopos nomeados da seção 5 e exibi-los como selo em KPI,
   gráfico e tabela, sempre acompanhados do N do recorte.
2. Reorganizar a navegação em `app.py` com `st.navigation` agrupado conforme
   a seção 6, incluindo renomeações e correção de acentos.
3. Criar a barra de filtros globais no topo do conteúdo (seção 7), com estado
   em `st.session_state`, chips de filtros ativos, contador de registros e
   botão "Limpar filtros".
4. Adicionar Departamento como filtro global e busca por protocolo.
5. Definir Situação e Status na interface e, conforme decisão da seção 12,
   agrupar os status em etapas do fluxo para filtro e gráfico, preservando o
   status original na tabela detalhada.
6. Declarar e corrigir o comportamento do filtro de técnico quanto a chamados
   sem técnico (seção 7.4).
7. Extrair componentes reutilizáveis de filtro, selo de escopo e formatação
   para um módulo próprio, eliminando a duplicação do bloco de filtros nas
   páginas.
8. Aplicar cache às opções de filtro e à carga de tickets do recorte, com
   invalidação explícita quando a sincronização concluir.
9. Atualizar testes de filtros, de população e de navegação.

## 4. Fora do escopo

- Redesenhar gráficos, KPIs ou tabelas de qualquer página específica
  (Blueprints 17, 17 e 18).
- Alterar fórmulas de KPI, metas de SLA, faixas de aging ou regras de
  classificação aprovadas nos Blueprints 01 a 14.
- Criar a home estratégica / Painel do dia (Blueprint 19); nesta sprint a
  home apenas deixa de expor o caminho do banco de dados.
- Alterar schema, sincronização, modelo de dados ou dados persistidos.
- Persistir filtros entre sessões, perfis ou favoritos de filtro.
- Implementar autenticação, permissões ou multiusuário.
- Editar blueprints anteriores. Onde este blueprint substituir uma decisão
  anterior, a substituição é declarada aqui (seção 10), sem reescrever o
  documento original.

## 5. Escopos nomeados

Existem exatamente três escopos, e nenhum componente pode exibir número sem
um deles:

| Escopo | Definição | Exemplo de selo |
|---|---|---|
| Coorte do período | Chamados abertos cuja `data_abertura` pertence ao período filtrado | `Coorte do período · N=911` |
| Backlog atual | Chamados abertos agora (`data_fechamento IS NULL` e situação não finalizada/cancelada), independente do período | `Backlog atual · N=348` |
| Histórico | Base completa sincronizada, sem recorte temporal | `Histórico · N=15.083` |

Regras:

1. A população hoje retornada por `load_tickets` (abertos de qualquer idade +
   fechados no período) passa a se chamar, no código e na documentação,
   **população operacional do período**, e cada componente declara de qual
   subconjunto deriva seu número. Se a implementação preferir separar a carga
   em consultas por escopo, o comportamento observável deve ser idêntico e
   coberto por teste.
2. Comparativos usam sempre janelas equivalentes; mês parcial nunca é
   comparado a mês cheio sem aviso visual de "mês parcial".
3. Percentual sempre exibe denominador; média sempre exibe N.
4. O selo de escopo fica junto ao título do componente, não em rodapé.

## 6. Navegação proposta

```text
Ticket Manager AI            (home)
VISÃO GERAL
  Executivo                  (hoje: Dashboard)
OPERAÇÃO
  Backlog & Idade            (hoje: Aging)
  Gargalos                   (hoje: Dashboard Gargalos)
  SLA
DEMANDA
  Demandas
EQUIPE
  Desempenho                 (hoje: Performance)
ÁREAS
  Compras
  RH                         (hoje: Dashboard RH)
ADMINISTRAÇÃO
  Gestão de Técnicos         (hoje: Gestao Tecnicos)
```

1. Grupos com título na sidebar; item ativo destacado.
2. Administração separada visualmente das visões analíticas, por ser a única
   página editável.
3. Renomear arquivos de página para eliminar a duplicidade de prefixo
   (`4_Aging.py` e `4_Gestao_Tecnicos.py`) e refletir os novos títulos,
   mesmo com possível quebra de URLs antigas (decisão registrada na seção 12).
4. A home deixa de exibir o caminho do banco de dados nesta sprint.

## 7. Filtros globais

### 7.1 Barra global (topo do conteúdo, todas as páginas analíticas)

| Filtro | Controle | Padrão |
|---|---|---|
| Período | Presets 7 / 30 / 90 dias + personalizado | 30 dias |
| Técnico | Multiselect com busca | Técnicos ativos |
| Categoria | Multiselect com busca | Todas |
| Departamento | Multiselect com busca | Todos |
| Prioridade | Multiselect | Todas |
| Situação | Multiselect | Todas |
| Status / Etapa | Multiselect | Todos |

1. Seleção vazia significa "todos os valores da dimensão", com texto
   "Todas/Todos" no controle, nunca placeholder em inglês.
2. Dimensões combinam com AND; valores dentro da dimensão, com OR
   (comportamento já aprovado no Blueprint 07, preservado).
3. Prioridade passa a existir também em Performance, uniformizando o conjunto.

### 7.2 Persistência e auditoria do recorte

1. Estado em `st.session_state` com chaves estáveis (`f_periodo_inicio`,
   `f_periodo_fim`, `f_tecnicos`, `f_categorias`, `f_departamentos`,
   `f_prioridades`, `f_situacoes`, `f_status`); trocar de página não reseta
   o recorte.
2. Chips abaixo da barra listam cada filtro ativo; "Limpar filtros" restaura
   o padrão em um clique.
3. Contador permanente do recorte: "N chamados neste recorte" e, em páginas
   de backlog, "N no backlog atual".
4. Busca por protocolo como campo de texto na barra global.

### 7.3 Filtros locais

Permanecem na página, rotulados "Filtros desta visão:", apenas os filtros
específicos já existentes: Status crítico (Gargalos), Categoria RH (RH) e
"Incluir chamados fechados" (Compras). Filtro local nunca altera o significado
dos globais.

### 7.4 Chamados sem técnico

Hoje o filtro de técnico inclui chamados sem técnico mesmo com seleção ativa.
Decisão registrada (seção 12): a lista oferece a opção explícita "Sem
técnico"; chamados sem técnico só entram no recorte quando essa opção está
selecionada, ou quando nenhum técnico está selecionado (seleção vazia =
todos). O comportamento deve ser travado por teste, porque altera contagens
atuais.

### 7.5 Situação, Status e etapas do fluxo

Validação feita em 22/12/2026, com autorização do responsável pelo produto,
em leitura somente da tela do TomTicket (Painel, Busca Avançada, listagem de
abertos e Administração → Status de Chamado), sem alterar nenhum chamado.

**Situação** é campo do sistema, sem tela de administração, derivado
automaticamente do ciclo de interação. Valores do filtro: `Novo chamado`,
`Aguardando interação do atendente`, `Aguardando resposta do cliente`,
`Aguardando resposta do atendente`, `Cancelada` e `Finalizada`. O Painel usa
rótulos equivalentes para os mesmos estados (`Respondido pelo atendente`,
`Respondido pelo cliente`, `Sem atendente vinculado`); a equivalência exata
de `Sem atendente vinculado` com `Novo chamado` não é confirmada pela
interface e deve ser tratada com cautela na normalização.

**Status** é campo manual e configurável da conta: são **30 status**
cadastrados em Administração → Status de Chamado, todos editáveis, cada um
podendo opcionalmente pausar SLA e/ou finalizar o chamado. O Status é
opcional na prática: na primeira página de abertos, 18 de 30 chamados estavam
com Status em branco. Status não determina Situação: havia 10 chamados
abertos com Status `Solucionado` e Situação `Respondido pelo atendente`, ou
seja, **Solucionado não significa fechado**.

Regra de derivação da etapa, combinando os dois campos, nesta precedência:

1. Situação terminal (`Finalizada` ou `Cancelada`) define a etapa terminal,
   independente do Status.
2. Status manual define a etapa operacional, conforme a tabela abaixo.
3. Status em branco ou genérico usa a Situação de interação para distinguir
   espera de cliente e espera de atendente.

| Etapa | Status agrupados |
|---|---|
| Novo/Triagem | (em branco), Atendente Vinculado, Vinculado |
| Em atendimento | Em andamento, Aguardando atualização, Stand-by, Solucionado, Preparação - Aguarda Configuração, Preparação - Acessos Criados, Preparação - Aguarda Validação, Preparação - Aguarda Entrega de Máquina Nova, Compras - 1 Especificação Técnica, Compras - 7 Preparação / Instalação, Compras - 8 Entrega |
| Aguardando cliente | Aguarda Cliente |
| Aguardando terceiros | Dependência de Terceiros, Aguarda Visita - * (11 variantes por unidade), Compras - 2 Cotação, Compras - 3 Wise / Solicitação de Compra, Compras - 4 Pool de Compras, Compras - 5 Compra Efetivada, Compras - 6 Recebido |
| Fechado | nenhum Status; Situação Finalizada (Cancelada como estado terminal separado) |

Classificações validadas pelo responsável pelo produto em 22/12/2026:

1. `Stand-by` é pausa dentro de **Em atendimento**, não aguardando terceiros.
2. `Preparação - Aguarda Validação` e `Preparação - Aguarda Entrega de
   Máquina Nova` ficam em **Em atendimento**, não aguardando cliente.
3. `Solucionado` ainda aberto continua em **Em atendimento**: é o status usado
   pela equipe para marcar que o problema foi resolvido e aguarda validação
   do cliente. Não é etapa própria nem fechamento; a leitura "resolvido
   aguardando validação" pode ser exibida como subestado dentro de
   Em atendimento, sem virar etapa do fluxo.

Com isso, as etapas do fluxo são cinco: Novo/Triagem, Em atendimento,
Aguardando cliente, Aguardando terceiros e Fechado (com Cancelada como estado
terminal separado).

O status original continua visível na tabela detalhada e no tooltip; a etapa
é apenas a leitura agrupada para filtro e gráfico. Status novo cadastrado no
TomTicket e ainda não mapeado aparece como etapa "Não classificado", nunca
some do recorte.

## 8. Arquitetura proposta

```text
app.py                         # st.navigation agrupado
components/
  filtros.py                   # barra global, chips, limpar, contador
  escopo.py                    # selo de escopo + N
  formatacao.py                # números pt-BR, percentuais, durações
services/indicadores.py        # população nomeada; sem regra nova de KPI
pages/*.py                     # consomem a barra global; sem bloco próprio de filtros
tests/test_filtros_globais.py
tests/test_escopo_populacao.py
```

1. Nomes de módulo podem ser ajustados no plano de implementação sem alterar
   o escopo aprovado.
2. Cache com `st.cache_data` para opções de filtro e carga do recorte, com
   chave incluindo os filtros e o instante da última sincronização concluída.
3. Nenhuma página monta filtro global por conta própria após esta sprint.

## 9. Layout e experiência

1. Barra de filtros fixa no topo do conteúdo; sidebar fica só com navegação.
2. Estado vazio desenhado: "Nenhum chamado neste recorte" + ação de limpar
   filtros, em vez de gráfico em branco.
3. Carregamento com indicador por seção; botões padrão do Streamlit
   ("Deploy" e menu) ocultos em uso operacional (decisão registrada na
   seção 12).

## 10. Relação com blueprints anteriores

1. **Substitui** a decisão do Blueprint 07 de manter filtros laterais sem
   sincronização entre páginas: a seleção múltipla e a semântica AND/OR são
   preservadas; a posição e a persistência mudam.
2. **Não altera** regras de cálculo dos Blueprints 03, 05, 08–14; apenas
   rotula o escopo do que já é calculado.
3. Divergências encontradas entre README e blueprints (estrutura de pastas,
   roadmap, fórmula de Health Score) não são resolvidas aqui; o README passa
   a ser tratado como visão geral, e regra de negócio mora nos blueprints.

## 11. Testes e critérios de aceitação

Devem ser cobertos:

1. população operacional do período: aberto antigo entra, fechado no período
   entra, fechado fora do período não entra (contrato atual travado);
2. selo de escopo e N presentes em KPI, gráfico e tabela de cada página;
3. filtros globais persistem ao trocar de página e "Limpar filtros" restaura
   o padrão de 30 dias e técnicos ativos;
4. Departamento filtra de fato a população exibida;
5. comportamento de chamados sem técnico conforme a decisão aprovada;
6. chips e contador refletem exatamente o recorte aplicado;
7. navegação agrupada com os nomes da seção 6 e nenhuma página órfã;
8. nenhuma regra de KPI alterada: os testes existentes de indicadores passam
   sem mudança de expectativa, salvo as decorrentes da decisão 7.4;
9. cache não serve dado anterior à última sincronização concluída.

## 12. Decisões registradas

Decisões validadas pelo responsável pelo produto em 22/12/2026:

1. **Situação × Status:** Situação é definida automaticamente pelo TomTicket;
   Status é definido pelos técnicos que atendem os chamados. O agrupamento
   de status em etapas do fluxo foi validado contra a tela do TomTicket em
   22/12/2026 (seção 7.5: 30 status configurados, Status opcional e
   divergente da Situação), e as três classificações ambíguas foram
   validadas na mesma data: `Stand-by`, `Preparação - Aguarda Validação`,
   `Preparação - Aguarda Entrega de Máquina Nova` e `Solucionado` ainda
   aberto ficam todos em Em atendimento, sendo `Solucionado` o subestado
   "resolvido aguardando validação do cliente". Não resta pendência de
   decisão neste blueprint.
2. **Chamados sem técnico:** oferecer a opção explícita "Sem técnico" no
   filtro (seção 7.4).
3. **Padrão do filtro Técnico:** todos os técnicos ativos.
4. **Idioma do menu:** traduzir "Aging" e "Performance" (seção 6 propõe
   "Backlog & Idade" e "Desempenho").
5. **Arquivos de página:** renomear mesmo com possível quebra de URL.
6. **Botões padrão do Streamlit:** ocultar em uso operacional.
7. **Presets de período:** 7/30/90 dias aprovados.

## 13. Aprovação

Todas as decisões da seção 12 foram validadas em 22/12/2026 e o mapeamento
status → etapa foi conferido na tela do TomTicket na mesma data, incluindo as
três classificações ambíguas da seção 7.5.

**Este blueprint foi aprovado explicitamente para implementação em
22/12/2026**, sem alterações adicionais neste ciclo SPDD. A numeração foi
corrigida na mesma data para Sprint 10 / Blueprint 16, porque o responsável
pelo produto já estava na Sprint 9 em trabalho local ainda não commitado;
os Blueprints seguintes da reorganização passam a 17, 18 e 19 (Sprints 11,
12 e 13). Alterações posteriores neste escopo
deverão seguir um novo ciclo de revisão SPDD com o próximo número
sequencial.
