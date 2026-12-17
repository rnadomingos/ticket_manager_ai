# Blueprint 07 - Filtros Laterais com Seleção Múltipla

> Status: **Concluído**  
> Sprint: Sprint 2 - refinamento dos filtros operacionais  
> Dependência: Blueprint 06 concluído  
> Regra SPDD: nenhuma implementação deste escopo deve começar antes da aprovação explícita deste blueprint.

## 1. Contexto

As páginas Dashboard Executivo, Performance da Equipe e Compras usam controles laterais do tipo `selectbox` para técnico, categoria, prioridade, situação e status.

Esse formato permite selecionar apenas um valor por dimensão. Para operação com vários chamados e várias equipes, é necessário combinar técnicos, categorias, prioridades, situações e status em uma única análise.

Os filtros são enviados para `DashboardFilters` e aplicados em `services/indicadores.py`. O modelo já separa situação e status como dimensões distintas e possui `tecnicos.ativo` como campo administrativo, mas essa marcação não é preenchida por uma sincronização dedicada nem gerenciada por uma interface atual.

## 2. Objetivo

Substituir os `selectbox` laterais por controles `multiselect`, permitindo escolher simultaneamente vários valores em cada dimensão.

Ao final desta revisão:

1. O Dashboard permitirá selecionar vários técnicos, categorias, prioridades, situações e status.
2. A Performance permitirá selecionar vários técnicos, categorias, situações e status.
3. Compras permitirá selecionar vários técnicos, categorias, prioridades, situações e status.
4. Uma seleção vazia representará todos os valores daquela dimensão.
5. Diferentes dimensões serão combinadas com lógica AND.
6. Valores dentro da mesma dimensão serão combinados com lógica OR.
7. Todos os KPIs, gráficos e tabelas da página usarão os mesmos filtros.

## 3. Escopo confirmado

A revisão contempla:

1. Alterar filtro lateral de técnico no Dashboard.
1.1. Exibir técnicos ativos selecionados por padrão ao carregar a página.
1.2. Permitir ativar/desativar técnicos manualmente no cadastro administrativo.
1.3. Ocultar a lista de técnicos inativos por padrão, mas manter opção explícita para visualizá-los.
2. Alterar filtro lateral de categoria no Dashboard.
3. Alterar filtro lateral de prioridade no Dashboard.
4. Alterar filtro lateral de situação no Dashboard.
5. Alterar filtro lateral de status no Dashboard.
6. Alterar os filtros equivalentes em Performance.
7. Alterar os filtros equivalentes em Compras.
8. Adaptar `DashboardFilters` para listas de valores.
9. Adaptar consultas SQLAlchemy para `IN` ou equivalentes.
10. Atualizar os testes de filtros combinados.
11. Atualizar estados vazios e indicadores de filtros aplicados.

## 4. Fora do escopo

- Criar filtros em APIs externas ou no banco separadamente.
- Adicionar seleção hierárquica de categoria pai/subcategoria.
- Persistir filtros selecionados.
- Criar perfil ou favorito de filtros.
- Alterar período, suas regras ou granulação.
- Alterar regras de chamado aberto, fechado, backlog, aging ou SLA.
- Alterar desempenho, rankings ou cálculos existentes.
- Adicionar filtros a páginas futuras.
- Adicionar buscas textuais dentro dos componentes multiselect.
- Sincronizar automaticamente o filtro entre páginas ou navegação.

## 5. Dimensões afetadas

### Dashboard Executivo

Substituir por `multiselect`:

- Técnico;
- Categoria;
- Prioridade;
- Situação;
- Status.

Manter como controle atual:

- Período.

### Performance da Equipe

Substituir por `multiselect`:

- Técnico;
- Categoria;
- Situação;
- Status.

Manter como controle atual:

- Período.

### Compras

Substituir por `multiselect`:

- Técnico;
- Categoria;
- Prioridade;
- Situação;
- Status.

Manter como controles atuais:

- Período;
- Incluir chamados fechados.

## 6. Estrutura dos filtros

`DashboardFilters` passará a representar dimensões por listas ou `None`:

```python
tecnicos: list[str] | None = None
categorias: list[str] | None = None
prioridades: list[str] | None = None
situacoes: list[str] | None = None
statuses: list[str] | None = None
```

Também poderá manter campos legados temporariamente durante a migração, desde que não cause ambiguidade ou dupla aplicação.

O estado aprovado será:

- lista vazia: todos os valores;
- uma opção: exatamente esse valor;
- várias opções: todos os valores selecionados;
- técnico sem qualquer seleção após carregamento inicial: todos os técnicos disponíveis, inclusive inativos;
- combinação de dimensões: AND entre dimensões;
- opções dentro de uma dimensão: OR.

Não serão usadas opções artificiais como `Todos`, `Todas` ou `Todos os técnicos` dentro do `multiselect`. A ausência de seleção representa esse comportamento.

A opção `Sem categoria`, `Sem prioridade`, `Sem situação`, `Sem status` ou `Sem técnico` será considerada somente como valor calculado onde a interface tiver uma categoria nula correspondente.

## 7. Prioridade

A prioridade será armazenada internamente por código ou rótulo, conforme compatibilidade da carga atual.

A interface mostrará:

- Baixa;
- Média;
- Alta;
- Crítica;
- Sem prioridade, quando aplicável.

As seleções serão traduzidas para os códigos possíveis da API:

- Baixa: `1`, `Baixa`;
- Média: `2`, `Média`, `Normal`;
- Alta: `3`, `Alta`;
- Crítica: `4`, `Crítica`, `Urgente`.

Essa tradução não deve criar nova prioridade. Ela apenas resolve os formatos já existentes no banco.

## 8. Consultas

A função `load_tickets` utilizará filtros em `WHERE` com `IN`:

- Técnico: `Ticket.tecnico_nome.in_(...)`, resolvido a partir dos nomes vinculados aos registros `Tecnico.ativo` selecionados;
- Categoria: `Ticket.categoria_nome.in_(...)`;
- Prioridade: expansão por código/rótulo;
- Situação: `Ticket.situacao_nome.in_(...)`;
- Status: `Ticket.status_nome.in_(...)`.

Para valores nulos, a consulta deverá considerar explicitamente `IS NULL` ou adicionar fallback como `Sem categoria`.

O período continuará governando a seleção da mesma forma já implementada:

- chamados abertos até o fim do período;
- chamados fechados dentro do intervalo;
- regras de backlog e aging preservadas.

## 9. Comportamento da interface

Cada filtro lateral:

- inicia vazio ou com nenhum valor selecionado;
- mostra o catálogo disponível pela fonte do banco;
- ordena os valores alfabeticamente;
- permite limpar todas as seleções;
- permite digitar para localizar uma opção longa;
- não aplica o filtro até a seleção estar definida;
- no primeiro carregamento da página, pré-seleciona todos os técnicos com `Tecnico.ativo=true`;
- se o usuário limpar o filtro após o carregamento, a seleção vazia volta a significar todos os técnicos disponíveis;
- permite ativar/desativar técnicos manualmente na área administrativa;
- permite selecionar um técnico inativo depois que ele estiver ativo novamente ou por ação explícita do usuário;
- não inclui técnicos que tenham registros históricos mas estejam marcados como inativos no filtro padrão;
- mantém sua seleção enquanto o usuário altera período ou outras dimensões.

A seleção deverá continuar válida após atualização dos dados. Quando uma opção deixar de existir no banco:

- ela será removida da interface;
- nenhum registro será retornado por uma opção antiga não persistida;
- não haverá valor fantasma salvo no estado.

## 10. Indicadores e visualizações

Todos os componentes da página deverão consumir o mesmo objeto de filtros:

- KPIs;
- cards de aging;
- evolução temporal;
- backlog;
- treemap de categoria;
- rosca de prioridade;
- rosca de departamento;
- distribuição de SLA;
- rankings;
- interações por técnico/dia;
- tabela detalhada;
- tabela de Compras;
- distribuição por status atual.

Nenhum gráfico poderá aplicar um filtro diferente daquele usado nos demais componentes.

## 10.1 Gestão de técnicos ativos

A marcação de ativo deverá usar a tabela existente `tecnicos.ativo`:

- `true`: técnico ativo e selecionado por padrão;
- `false`: técnico inativo, excluído da seleção padrão;
- técnicos presentes somente em `tickets.tecnico_nome` e ausentes em `tecnicos`: tratados como `Sem cadastro de ativo` e exibidos em seção separada;
- técnicos inativos não serão removidos do histórico nem excluídos da base.

### Forma administrativa mínima

Incluir na Sprint 2 uma página separada no menu do Streamlit, `pages/4_Gestao_Tecnicos.py`, dedicada à gestão dos técnicos ativos. A gestão não deve ficar dentro da página Performance.

- tabela de técnicos com nome, equipe e ativo;
- checkbox ou toggle para ativar/inativar;
- ação de salvar alteração;
- nenhum cadastro novo manualmente nesta primeira versão;
- atualização somente dos registros já existentes em `tecnicos`.

A página separada deverá ser acessível pelo menu lateral e conter somente a gestão do cadastro e do estado ativo dos técnicos.

Caso essa área não esteja disponível no mesmo release, os administradores poderão gerenciar `tecnicos.ativo` diretamente no banco por processo controlado. Porém, essa opção não pode ser deixada como o único mecanismo permanente se o objetivo for operar sem suporte técnico.

### Sincronização

A sincronização atual não deverá reaplicar `ativo=true` sobre técnicos já existentes. Ela deverá:

- inserir técnicos novos com `ativo=true` por padrão;
- preservar `ativo` de técnicos já cadastrados quando o operador vier com resultado ambíguo;
- atualizar nome e equipe quando houver dados confiáveis;
- não inferir inatividade pela ausência de chamados em um período.

A API da TomTicket só deverá fornecer atividade nativa se existir uma fonte confirmada pelo endpoint oficial ou pelo payload já coletado. Situação/status de chamados não indicam que o atendente está ativo na organização.

### Tabela auxiliar

Não será criada uma segunda tabela auxiliar enquanto a tabela `tecnicos` puder armazenar `ativo` e os dados necessários.

Uma tabela auxiliar só será considerada em revisão posterior se houver necessidade de:

- histórico das mudanças de ativo;
- usuário que realizou a mudança;
- data inicial/final da atividade;
- motivos administrativos;
- ativos por equipe e período.

## 11. Performance

Na página Performance:

- lista vazia de técnico significa todos os técnicos disponíveis após o usuário limpar a seleção;
- várias opções de técnico produzem uma tabela com cada técnico selecionado;
- categoria, situação e status serão aplicados aos chamados antes da agregação;
- interações por dia serão limitadas aos chamados filtrados;
- rankings serão recalculados somente entre técnicos selecionados;
- interações continuam atribuídas ao técnico atualmente vinculado ao chamado.

Não se deverá inferir autoria histórica que não esteja persistida em `ticket_replies`.

## 12. Compras

Na página Compras:

- todos os filtros serão multiselect;
- status conhecidos e desconhecidos continuarão sendo exibidos;
- `Status não informado` continuará disponível como estado calculado;
- a classificação baseada em categoria/assunto/status continuará configurável;
- os cards, gráficos e tabelas usarão o conjunto filtrado;
- incluir fechados continuará independentemente dos filtros de dimensão.

## 13. Testes previstos

### Testes unitários

- lista vazia aplica todos os valores;
- uma opção produz filtro equivalente ao anterior;
- várias opções usam `IN`;
- combinação de várias dimensões usa AND;
- opções dentro da mesma dimensão usam OR;
- prioridade aceita código e rótulo;
- nulos aparecem somente como fallback onde definido;
- `Sem categoria` não exclui registros sem categoria ao combinar outros filtros;
- filtros não alteram período;
- ranking considera somente técnicos selecionados;
- interações diárias consideram chamados filtrados;
- aging considera somente chamados filtrados;
- compras consideram filtros combinados.

### Testes de integração

- Dashboard recebe múltiplos técnicos;
- Dashboard recebe múltiplas categorias;
- Dashboard recebe múltiplas prioridades;
- Dashboard recebe múltiplas situações e status;
- Performance recebe múltiplos técnicos e categorias;
- Compras recebe múltiplos status e situações;
- banco temporário sem dados retorna estado vazio;
- banco temporário com registros nulos não lança exceção.

### Testes de interface

- todos os filtros usam `multiselect`;
- seleção vazia significa todos;
- técnicos ativos iniciam pré-selecionados no carregamento;
- é possível limpar todas as opções;
- filtro de prioridade exibe nomes aprovados;
- situação e status continuam separados;
- sidebar não cria scroll horizontal;
- componentes não usam `Todos` como opção artificial;
- seleção múltipla não altera período.

## 14. Critérios de aceitação

- Não existe `selectbox` para dimensão categórica nas três páginas;
- seleção vazia significa todos;
- técnicos ativos iniciam pré-selecionados e podem ser removidos ou ampliados;
- uma ou várias opções são aplicadas corretamente;
- filtros dentro de uma dimensão usam OR;
- dimensões diferentes usam AND;
- prioridade continua traduzida sem duplicar registros;
- situação e status permanecem separadas;
- todos os indicadores e tabelas respondem aos mesmos filtros;
- nenhum filtro altera regras de dados fora da dimensão;
- `Tecnico.ativo` controla o filtro padrão sem excluir históricos antigos da base;
- nenhum `selectbox` categórico permanece após a implementação;
- regressões existentes continuam verdes.

## 15. Aprovação

Este blueprint pode iniciar a substituição dos filtros laterais após aprovação explícita.

Qualquer mudança em persistência, autoria histórica, período ou regras de indicador exigirá novo blueprint SPDD.
