# Blueprint 19 - Compras, RH e Painel do dia

> Status: **Aguardando aprovação**  
> Sprint: Sprint 13 - Áreas e home estratégica  
> Dependência: Sprint 12 (Blueprint 18) concluída  
> Referência: avaliação somente leitura das páginas em 22/12/2026 e seção `Sprint 10 - Home Estratégica` do `readme.md`  
> Regra SPDD: nenhuma implementação deste escopo deve começar antes da aprovação explícita deste blueprint.

> Nota de integração (22/12/2026): a Sprint 9 / Blueprint 15 (Dashboard
> Compras), commitada antes desta reorganização, já entregou parte do que a
> seção 3.1 previa corrigir: coorte de compras própria, KPI de vencidas com
> contagem de sem prazo, kanban por fase, funil, aging por faixa, tempo por
> fase e tabela com fase/idade/prazo. Na aprovação deste blueprint, o escopo
> de Compras deve ser revalidado contra essa entrega para não duplicar
> trabalho.

## 1. Contexto

Esta sprint fecha a reorganização dividida nos Blueprints 16 a 19 tratando das
duas páginas de área e da home:

1. **Compras:** no retrato avaliado, 12 compras abertas, 12 sem prazo e KPI
   "Vencidas 0" — ou seja, o zero significa ausência de prazo, não ausência
   de atraso, e três alertas repetem a mesma informação. O "funil" soma 88
   contra 12 abertas sem rótulo de escopo, as faixas de aging aparecem fora
   de ordem, o tempo médio por fase duplica a tabela ao lado com fases de
   N=1 sem aviso, e a tabela de chamados não tem fase, idade nem prazo.
2. **RH:** o funil admissional só tem barra em "Admissões no período",
   enquanto "Acessos pendentes" e "Fechados" aparecem vazios apesar de KPI
   com valor; decimais com ponto divergem do restante do produto; a timeline
   mensal trunca antes do mês corrente e é duplicada por barras agrupadas
   com uma série zerada.
3. **Home:** hoje é apenas título, texto desatualizado citando duas páginas e
   o caminho do banco de dados. Não há resumo, fila de ação nem atalhos,
   embora o README preveja uma home estratégica desde o início do projeto.

Diferente das sprints anteriores da reorganização, aqui há correções de dado
e de definição antes de qualquer redesenho: KPI e gráfico precisam ler a
mesma consulta e significar a mesma coisa.

## 2. Objetivo

1. Compras responde: "O fluxo de compras está andando e o que está vencendo?"
2. RH responde: "Admissões e acessos estão fluindo?"
3. A home vira Painel do dia e responde: "O que exige ação hoje?"

## 3. Escopo proposto

### 3.1 Compras

1. Correção de definição antes do visual: "Sem prazo definido" passa a ser o
   alerta principal, com denominador ("12 de 12 abertas"); "Vencidas" só é
   exibido sobre compras que possuem prazo. Os alertas repetidos viram um só.
2. KPIs: compras abertas, críticas, sem prazo e tempo mediano de ciclo com N.
3. Fluxo em barras por fase, na ordem do processo, com N e tempo mediano na
   fase; fase com N=1 sinalizada. Os nomes "Kanban" e "Funil" só são usados
   se houver, respectivamente, quadro de cartões e conversão calculada;
   caso contrário, o componente se chama "Chamados por fase".
4. Escopo do fluxo rotulado conforme o Blueprint 16: coorte do período ou
   histórico, nunca soma histórica comparada a abertas atuais sem rótulo.
5. Faixas de aging de compras na ordem crescente correta.
6. Tabela acionável com protocolo, fase, idade, prazo e responsável,
   ordenada por prazo e idade. Sai a tabela que duplica o gráfico de tempo
   por fase, que vai para expander "Ver dados".

### 3.2 RH

1. Correção de dado antes do visual: definir as etapas reais do fluxo
   (Admissão → Acessos solicitados → Acessos liberados → Fechado, a validar
   contra categorias e campos personalizados existentes) e garantir que KPI
   e gráfico leiam a mesma consulta, eliminando funil vazio com KPI cheio.
2. KPIs: admissões no período, acessos pendentes com idade mediana da
   pendência, fechados no período e tempo mediano de admissão até acesso
   liberado, sempre com N e selo de escopo.
3. Gráfico principal: etapas do fluxo RH em barras ordenadas com conversão,
   somente se as etapas forem sequenciais e sustentadas pelos dados; caso
   contrário, barras por categoria com o nome correto do componente.
4. Timeline única de entradas e fechados por semana ou mês, incluindo o mês
   corrente sinalizado como parcial, legenda em português, sem duplicação
   por segundo gráfico.
5. Tabela de pendências RH com protocolo, etapa, idade e responsável — a
   lista de ação da área.
6. Formatação pt-BR consistente, incluindo decimais com vírgula.

### 3.3 Painel do dia (home)

1. KPIs do dia: backlog atual, novos hoje, vencendo ou vencidos de SLA hoje
   e sem atualização há 7 dias ou mais, com selo de escopo e N.
2. Fila de ação: tabela de chamados ordenada por risco, com coluna
   "Por que está aqui" explicando cada linha em linguagem simples a partir
   dos critérios aprovados (idade, prioridade, SLA, tempo sem atualização).
3. Atalhos para Executivo, Gargalos e SLA exibindo o número-chave de cada
   página.
4. Sem gráficos na home: ela é para agir, não para analisar. Sem caminho de
   banco de dados, sem texto desatualizado.
5. A fila é somente leitura nesta sprint: nenhuma ação automática sobre
   chamados, nenhuma alteração no TomTicket.

## 4. Fora do escopo

- Aprofundamento funcional de Compras além da correção de definição e leitura
  (o roadmap original previa uma sprint própria de Compras; ela permanece
  como evolução futura, renumerada após esta reorganização).
- IA conversacional, insights automáticos e recomendações geradas por modelo.
- Alertas externos, notificações, integrações com RH, AD, e-mail ou
  Microsoft 365.
- Criar, editar, concluir ou reatribuir chamados automaticamente.
- Alterar categorias, campos personalizados, schema ou sincronização.
- Editar blueprints anteriores; substituições são declaradas na seção 8.

## 5. Regras de definição e qualidade de dado

1. KPI e gráfico da mesma página leem a mesma consulta e o mesmo escopo;
   divergência entre eles é defeito, não variação de leitura.
2. Ausência de prazo é um estado próprio e contado, nunca convertida em
   "não vencido".
3. Etapa de fluxo só é exibida se houver evidência persistida que a sustente;
   campo personalizado vazio significa "não registrado", não zero.
4. Tempo de ciclo e de onboarding são resumidos por mediana com N; média, se
   exibida, vai para tooltip.
5. Critérios e pesos da fila de risco são decisão explícita da seção 10 e
   ficam visíveis na própria página, em expander "Como a fila é ordenada".

## 6. Layout e experiência

Anatomia do Blueprint 16 em Compras e RH. O Painel do dia segue ordem própria:
KPIs do dia, fila de ação em largura total e atalhos. Estado vazio desenhado
("Nenhuma pendência neste recorte"), formatação pt-BR e selo de escopo com N
em todos os componentes.

## 7. Arquitetura proposta

```text
app.py                        # Painel do dia como home
pages/3_Compras.py
pages/8_RH.py
components/kpis.py            # reutiliza padrões dos Blueprints 17 e 17
components/graficos.py
services/indicadores.py       # definições corrigidas de Compras/RH e fila de risco
tests/test_indicadores.py
tests/test_compras_rh_painel.py
```

Funções puras propostas incluem contagem de compras sem prazo, tempo mediano
por fase com N, etapas RH a partir de evidência persistida e ordenação da
fila de risco com justificativa por linha. Nomes podem ser ajustados no plano
de implementação sem alterar o escopo aprovado.

## 8. Relação com blueprints anteriores

1. **Mantém** identificação de chamados de compra, fases e regras aprovadas no
   Blueprint 05; corrige definição e exibição de prazo, escopo e ordem das
   faixas.
2. **Mantém** categorias, coorte e evidências de campos personalizados do
   Blueprint 14; corrige a divergência entre KPI e funil e a timeline.
3. **Realiza** a home estratégica prevista no README, incorporando-a a esta
   sprint da reorganização e renumerando o roadmap restante: aprofundamento
   de Compras e IA conversacional passam para sprints posteriores a esta,
   com blueprints próprios.
4. Ao concluir esta sprint, a reorganização dos Blueprints 16 a 19 está
   completa e qualquer mudança posterior de menu, filtro, escopo ou gráfico
   exige novo blueprint sequencial.

## 9. Testes e critérios de aceitação

Devem ser cobertos:

1. compra sem prazo conta em "Sem prazo" e nunca em "Vencidas" nem como
   dentro do prazo;
2. fluxo de Compras declara escopo e reconcilia com o KPI de abertas ou com
   o histórico rotulado;
3. faixas de aging de compras em ordem crescente e somando o total exibido;
4. KPI e gráfico de RH retornam o mesmo conjunto para o mesmo recorte;
5. etapa RH sem evidência persistida aparece como "não registrado", não zero;
6. timeline de RH inclui o mês corrente sinalizado como parcial;
7. fila do Painel do dia ordena pelos critérios aprovados e cada linha traz
   justificativa coerente com seus dados;
8. home não exibe caminho de banco, gráfico ou número sem selo de escopo;
9. testes existentes de Compras e RH passam, com expectativas alteradas
   somente onde a correção de definição aprovada exigir.

## 10. Decisões pendentes para aprovação

Antes da implementação, as seguintes decisões precisam ser aprovadas:

1. etapas reais do fluxo RH e a evidência persistida de cada uma;
2. critérios e pesos da fila de risco do Painel do dia;
3. "Sem prazo definido" como alerta principal de Compras, com a definição da
   seção 3.1;
4. renumerar o roadmap: aprofundamento de Compras e IA conversacional após
   esta sprint;
5. atalhos da home limitados a Executivo, Gargalos e SLA ou conjunto maior;
6. limite de linhas da fila de ação exibida na home.

## 11. Aprovação

Este blueprint aguarda aprovação explícita. Nenhuma implementação deste escopo
deve começar antes dela. Alterações posteriores neste escopo deverão seguir um
novo ciclo de revisão SPDD com o próximo número sequencial.
