# Blueprint 05 - Aging de Chamados e Painel de Compras

> Status: **Aprovado para implementação**  
> Sprint: Sprint 2 - operação e acompanhamento de compras  
> Dependência: Blueprint 04 aprovado e implementado  
> Regra SPDD: nenhuma implementação deste escopo deve começar antes da aprovação explícita deste blueprint.

## 1. Contexto

O Blueprint 04 entregou o dashboard executivo, a Performance da Equipe e os filtros separados de situação e status. Também confirmou que prioridade é persistida como código da API e que situação/status devem ser normalizados pelos campos disponíveis no payload.

Os dados atuais permitem identificar duas necessidades operacionais:

1. medir há quanto tempo chamados abertos permanecem sem fechamento;
2. acompanhar chamados de compras pelas categorias, assuntos e fases presentes no status atual.

A tabela atual não persiste o histórico completo de status ou situação. Ela preserva o nome e o identificador do status atual, além de `status_aplicado_em` para a última aplicação conhecida. Portanto, a primeira versão desta sprint utilizará o status atual e não concluirá quanto tempo cada chamado permaneceu em cada fase.

## 2. Objetivo

Adicionar ao aplicativo:

1. métricas de idade dos chamados abertos no Dashboard;
2. faixas de aging por chamado;
3. filtros e gráficos operacionais de aging;
4. uma página adicional `Compras`;
5. acompanhamento dos chamados de compra por status atual e categoria;
6. tabela detalhada com o tempo aberto e a situação atual.

A página de Compras será usada para gestão operacional, não para executar ou alterar compras no TomTicket.

## 3. Escopo confirmado

A Sprint 2, nesta revisão, contempla:

1. cálculo de age em dias úteis ou corridos, conforme decisão aprovada;
2. cards de aging no Dashboard Executivo;
3. distribuição de chamados abertos por faixa de idade;
4. tabela detalhada de chamados antigos;
5. nova página Streamlit `3_Compras.py`;
6. identificação configurável de chamados relacionados a compras;
7. agrupamento por categoria, status e técnico;
8. indicadores de compras abertas, atrasadas e sem atualização;
9. tabela detalhada dos chamados de compra;
10. testes unitários e de interface.

## 4. Fora do escopo

Não serão implementados:

- histórico completo de status;
- tempo acumulado em cada fase de compra;
- SLA financeiro ou prazo oficial de compras;
- criação, aprovação ou atualização de compra;
- integração com ERP ou sistema financeiro;
- previsão de entrega;
- alertas automáticos por e-mail, Teams ou WhatsApp;
- reabertura ou recorrência;
- conversão automática de assunto em regra definitiva;
- exportação PDF/Excel;
- FastAPI, PostgreSQL ou Microsoft 365;
- modificação direta no TomTicket.

## 5. Dados disponíveis

### Chamados abertos

Fonte principal:

- `tickets.data_abertura`;
- `tickets.data_fechamento`;
- `tickets.prazo`;
- `tickets.ultima_atualizacao`;
- `tickets.situacao_nome`;
- `tickets.status_nome`;
- `tickets.status_aplicado_em`;
- `tickets.tecnico_nome`;
- `tickets.categoria_nome`;
- `tickets.departamento_nome`;
- `tickets.assunto`.

### Compras

Os dados já observados no ambiente incluem:

- categoria `Orçamento/Indicação para compra`;
- categoria `Novo Funcionário` e outros chamados que podem envolver máquinas ou equipamentos;
- assuntos que mencionam compra, notebook, equipamento, cotação, compra de produto ou reposição.

Os status operacionais fornecidos incluem:

- `Compras - 1 Especificação Técnica`;
- `Compras - 2 Cotação`;
- `Compras - 3 Wise / Solicitação de Compra`;
- `Compras - 4 Pool de Compras`;
- `Compras - 5 Compra Efetivada`;
- `Compras - 6 Recebido`;
- `Compras - 7 Preparação / Instalação`;
- `Compras - 8 Entrega`;
- além de status gerais como `Aguardando atualização`, `Dependência de Terceiros`, `Em andamento`, `Preparação - Aguarda Entrega de Máquina Nova` e `Solucionado`.

Antes da implementação, os status devem ser confirmados pelos dados persistidos após uma nova sincronização. Neste momento, o banco observado registra `status_nome` como nulo em todos os chamados existentes.

## 6. Definição de Aging

### Definição recomendada

Para chamado aberto:

```text
age = data atual - data_abertura
```

A idade será calculada em dias corridos como diferença entre a data de referência e a data de abertura. Dias não serão arredondados por horário: ambos serão comparados pela parte da data.

Chamados fechados não entram no aging atual.

Exemplo:

```text
abertura em 01/12 às 18:00
referência em 06/12 às 10:00
age = 5 dias
```

A idade não será confundida com tempo de resolução ou tempo de trabalho.

### Faixas iniciais propostas

- `0-7 dias`;
- `8-15 dias`;
- `16-30 dias`;
- `31-60 dias`;
- `Mais de 60 dias`.

Os limites serão configuráveis no código ou por variáveis de ambiente para não exigir alteração estrutural da interface.

### Agrupamentos previstos

- age médio dos chamados abertos;
- age mediano dos chamados abertos;
- age máximo;
- quantidade de chamados por faixa;
- tabela dos chamados mais antigos;
- aging por técnico;
- aging por categoria;
- aging por situação/status.

### Métricas propostas

Cards superiores do Dashboard:

- chamados abertos;
- chamados abertos há mais de 30 dias;
- chamados abertos há mais de 60 dias;
- age médio;
- age máximo;
- chamados sem atualização há mais de 7 dias.

Os cards poderão ser exibidos em adição aos cards já existentes, sem remover os indicadores aprovados no Blueprint 04.

### Sem atualização

Chamado aberto considerado sem atualização há mais de 7 dias quando:

```text
ultima_atualizacao IS NOT NULL
AND ultima_atualizacao <= referência - 7 dias
```

Quando `ultima_atualizacao` estiver nula, poderá ser usada `status_aplicado_em` como fallback quando preenchido. Quando ambas estiverem nulas, o registro não será contabilizado como sem atualização até haver evidência suficiente.

Chamados com `prazo` vencido não serão incluídos automaticamente em aging sem atualização.

## 7. Visualizações de Aging

### Distribuição por faixa

- tipo preferido: barras horizontais;
- eixo: faixa de dias;
- métrica: quantidade de chamados abertos;
- cores consistentes por faixa;
- ordem: crescente até `Mais de 60 dias`.

### Aging por técnico

- tipo preferido: barras horizontais;
- eixo: técnico;
- métrica: age médio dos chamados abertos;
- técnicos sem chamados abertos não serão exibidos.

### Aging por categoria

- tipo preferido: barras horizontais ou treemap;
- eixo: categoria;
- métrica: age médio ou quantidade por faixa;
- categoria nula: `Sem categoria`.

### Tabela de chamados antigos

Colunas mínimas:

- protocolo;
- assunto;
- cliente;
- categoria;
- departamento;
- técnico;
- situação;
- status;
- prioridade;
- data de abertura;
- idade em dias;
- última atualização;
- prazo.

A tabela será ordenada por idade decrescente por padrão.

## 8. Página de Compras

### Objetivo da página

Criar uma visão única para acompanhar chamados de compra sem alterar o chamado ou executar aprovação no TomTicket.

### Navegação

Adicionar a página:

```text
pages/3_Compras.py
```

Ela deverá ser acessível pelo menu lateral do Streamlit.

### Filtros

- período pela data de abertura;
- técnico;
- categoria;
- status;
- situação;
- prioridade;
- idade mínima/máxima;
- opção para incluir fechados.

O padrão será:

- período: últimos 30 dias pela data de abertura;
- incluir fechados: não;
- técnico: todos;
- categoria: todas;
- status: todos;
- situação: todas;
- prioridade: todas.

### Identificação de chamados de compra

A identificação inicial será configurável e baseada em evidências existentes:

1. categoria igual a `Orçamento/Indicação para compra`;
2. categoria ou assunto contendo palavras aprovadas como `compra`, `cotação`, `cotacao`, `equipamento`, `notebook`, `headset`, `máquina`, `instalação`, `instalacao`, `entrega`, `recebido`, `pool de compras`;
3. status iniciando por `Compras - `;
4. status contendo `Preparação - Aguarda Entrega de Máquina Nova` ou outros termos aprovados.

A página não classificará automaticamente como compra somente pelo assunto “Novo Funcionário” ou “Novo Colaborador”; essas categorias poderão ser adicionadas por configuração, mas não serão presumidas nesta regra inicial.

Palavras e categorias serão mantidas em configuração explícita, não distribuídas em strings escondidas pela interface.

### Cards da página Compras

- compras abertas;
- compras fechadas no período;
- age médio das compras abertas;
- compras vencendo ou vencidas pelo prazo;
- compras sem atualização há mais de 7 dias;
- quantidade por status.

O card de vencido pelo prazo deverá usar `prazo` somente quando estiver preenchido.

## 9. Pipeline de status de compras

Os status fornecidos pelo usuário representam fases conhecidas:

1. Especificação Técnica;
2. Cotação;
3. Wise / Solicitação de Compra;
4. Pool de Compras;
5. Compra Efetivada;
6. Recebido;
7. Preparação / Instalação;
8. Entrega.

A página poderá mostrar:

- cards por fase;
- gráfico de funil;
- distribuição por status atual;
- tabela filtrada por status;
- age médio por fase;
- técnico responsável;
- prazo e última atualização.

A ordem das fases será fixa apenas para os nomes aprovados. Fases novas ou desconhecidas deverão aparecer em `Outros status` ou `Não classificado`, sem perder o chamado.

## 10. Histórico de status

A tabela atual não possui histórico completo de status. Antes de medir tempo por fase, será necessário:

- persistir um evento por mudança de status;
- armazenar status anterior, status novo, data/hora e técnico/origem;
- preservar status atual sem substituir o histórico;
- fazer uma carga incremental que registre novas mudanças;
- recuperar mudanças passadas somente se o detalhe ou API fornecer evidência.

A implementação desta revisão não deverá inventar tempo em fase ou transições passadas.

Esta lacuna exige um novo blueprint separado se o objetivo incluir tempo acumulado por fase.

## 11. Arquitetura prevista

```text
app.py
pages/
  1_Dashboard.py
  2_Performance.py
  3_Compras.py
services/
  indicadores.py
config/
  compras.py                    # palavras-chave e fases aprovadas
```

A lógica de aging e compras será implementada em funções testáveis dentro de `services/indicadores.py` ou em módulo específico criado somente se houver complexidade suficiente.

Não haverá chamadas externas à API nesta página. Todas as informações serão obtidas do SQLite.

## 12. Configuração prevista

A configuração de compras deverá permitir:

- categorias consideradas compra;
- palavras-chave no assunto;
- prefixos de status;
- nomes das fases;
- limites de aging;
- limite de atualização sem movimento;

O usuário poderá alterar os termos sem mexer em classes ou SQL. Os valores iniciais serão registrados no módulo de configuração.

## 13. Testes previstos

### Aging

- cálculo de 0, 7, 15, 30, 60 e mais de 60 dias;
- chamado fechado não entra em aging;
- chamado sem abertura não entra em aging;
- age médio ignora nulos;
- age máximo usa data de referência controlada;
- faixa `31-60` e `Mais de 60` não se sobrepõem;
- sem atualização usa fallback explícito sem inventar resultado;
- filtros aplicam idade, técnico, categoria, situação e status.

### Compras

- categoria `Orçamento/Indicação para compra` é identificada;
- assunto com palavra-chave aprovada é identificado;
- status `Compras - N` é identificado;
- chamados fechados não entram no padrão aberto;
- status desconhecido entra em `Outros status`;
- uma chamada não é perdida por usar categorias distintas;
- filtros combinados funcionam;
- prazo vencido usa somente prazo preenchido;
- não há transição de fase inventada.

### Interface

- cards envelhecidos não exibem texto de tempo de trabalho;
- tabela é ordenada por idade decrescente;
- página Compras aparece no menu lateral;
- estado vazio é claro;
- desktop e mobile não apresentam overlap;
- gráficos vazios não lançam exceção;
- página não altera registros no banco.

## 14. Critérios de aceitação

- o Dashboard mostra age em dias para chamados abertos;
- cards de aging usam regras explícitas e datas consistentes;
- tabela detalhada permite ordenar por idade;
- a página Compras aparece no menu;
- compras são identificadas por regras configuráveis;
- status conhecidos são agrupados pelas oito fases;
- status desconhecidos não desaparecem da tabela;
- tempo em fase não é exibido sem histórico real;
- nenhuma métrica usa tempo de trabalho;
- nenhuma alteração visual altera regras básicas já aprovadas;
- nenhum registro é criado, alterado ou apagado pela interface;
- regressão da Sprint 2 permanece verde.

## 15. Aprovação

Este blueprint pode iniciar a revisão operacional de aging e compras após aprovação explícita.

Alterações em limites de faixa, identificação de compra, histórico de status ou regras de prazo exigem nova revisão SPDD.
