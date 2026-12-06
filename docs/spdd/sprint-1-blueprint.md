# Blueprint — Sprint 1

> Status: **Aprovado para implementação**  
> Revisão documental: baseada na API oficial da TomTicket em `https://tomticket.tomticket.com/kb/api`  
> Roadmap: Integração TomTicket, SQLite e estrutura inicial  
> Regra SPDD: nenhuma implementação deve ser iniciada antes da aprovação explícita deste blueprint.

## 1. Objetivo

Criar a fundação técnica do Ticket Manager AI para que dados de chamados, técnicos e categorias do TomTicket sejam coletados, normalizados e persistidos em SQLite, ficando disponíveis para as sprints de dashboard e inteligência operacional.

Ao final desta sprint, o sistema deverá demonstrar um fluxo funcional de ponta a ponta:

```text
TomTicket API -> coleta -> normalização -> SQLite -> consulta por serviço/repositório
```

## 2. Escopo confirmado

A Sprint 1 contempla:

1. Estrutura inicial do projeto Python.
2. Configuração centralizada por variáveis de ambiente.
3. Integração autenticada com a API TomTicket.
4. Sincronização inicial e incremental de chamados.
5. Sincronização de técnicos/responsáveis.
6. Sincronização do catálogo de categorias e subcategorias.
7. Persistência em SQLite.
8. Atualização manual executável por linha de comando.
9. Registro básico de execuções e erros da sincronização.
10. Testes automatizados dos componentes desta sprint.

## 3. Fora do escopo

Não serão implementados nesta sprint:

- Streamlit ou interface web.
- Dashboards, KPIs e gráficos.
- Motor de alertas ou gargalos.
- Insights automáticos.
- Assistente de linguagem natural.
- FastAPI.
- PostgreSQL.
- Microsoft 365 ou notificações externas.
- Agendamento automático em 30 minutos.
- Previsões, recomendações ou detecção recorrente de incidentes.

O agendamento será preparado como uma interface executável, mas não será ativado como serviço nesta sprint.

## 4. Arquitetura proposta

```text
config/settings.py
        |
        v
jobs/sync_tomticket.py
        |
        v
services/tomticket.py -> API TomTicket
        |
        v
services/normalizacao.py
        |
        v
database/models.py -> database/repository.py -> SQLite
```

### Componentes

| Componente | Responsabilidade |
|---|---|
| `config/settings.py` | Ler configurações, validar variáveis obrigatórias e controlar caminhos locais. |
| `services/tomticket.py` | Executar autenticação e chamadas HTTP à API TomTicket. |
| `services/normalizacao.py` | Mapear respostas da API para os modelos internos da aplicação. |
| `database/models.py` | Definir entidades e schema SQLite. |
| `database/repository.py` | Criar, consultar, inserir e atualizar registros de forma centralizada. |
| `jobs/sync_tomticket.py` | Orquestrar sincronização completa ou incremental e registrar o resultado. |
| `main.py` | Expor o ponto de entrada da aplicação e os comandos previstos. |

## 5. Modelo de dados mínimo

O modelo definido no README será adotado como visão de negócio, mas a persistência da Sprint 1 deverá preservar os identificadores e campos disponibilizados pela API v2.0 da TomTicket.

A referência oficial utilizada é `https://tomticket.tomticket.com/kb/chamados-api/consultar-chamados`. Informações documentadas incluem:

- Endpoint: `GET https://api.tomticket.com/v2.0/ticket/list`.
- Paginação: até 50 chamados por página, controlada pelo parâmetro `page`.
- Rate limit: 3 requisições por segundo.
- Incremento baseado em `last_update_ge`, limitado a períodos de até 90 dias; a data/hora aceita no ambiente foi validada no formato `YYYY-MM-DD HH:MM:SS-0300`.
- A consulta incremental envia os filtros antes de `page` (por exemplo, `last_update_ge=...&page=1`); a API também aceitou a ordem inversa no teste, mas a implementação segue o exemplo validado.
- Filtros por situação, departamento, atendente, status, organização, protocolo, datas de criação/modificação e prioridade.
- Campos utilizáveis para ordenação, incluindo id, protocolo, assunto, mensagem, cliente, organização, prioridade, tempos, prazo, custos, avaliação, situação, status, encerramento, categoria, departamento e atendente.

### `tickets`

- `ticket_id`: texto, chave primária; corresponde ao `id` da API e pode conter identificadores alfanuméricos/hash.
- `protocol`: inteiro ou texto; protocolo público exibido pela API.
- `assunto`: texto.
- `mensagem`: texto, opcional.
- `situacao_id`: inteiro.
- `situacao_nome`: texto, opcional.
- `situacao_aplicada_em`: datetime, opcional.
- `status_id`: inteiro ou texto, opcional.
- `status_nome`: texto, opcional.
- `status_aplicado_em`: datetime, opcional.
- `categoria_id`: inteiro ou texto, opcional.
- `categoria_nome`: texto, opcional.
- `departamento_id`: inteiro ou texto, opcional.
- `departamento_nome`: texto, opcional.
- `tecnico_id`: inteiro ou texto, opcional.
- `tecnico_nome`: texto, opcional.
- `cliente_id`: inteiro ou texto, opcional.
- `cliente_nome`: texto, opcional.
- `cliente_email`: texto, opcional.
- `organizacao_id`: inteiro ou texto, opcional.
- `organizacao_nome`: texto, opcional.
- `prioridade`: texto ou inteiro normalizado.
- `data_abertura`: datetime.
- `prazo`: datetime, opcional.
- `data_fechamento`: datetime, opcional.
- `ultima_atualizacao`: datetime, opcional.
- `tempo_trabalho`: real, opcional.
- `tempo_decorrido`: real, opcional.
- `custo_hora`: real, opcional.
- `custo_hora_extra`: real, opcional.
- `custo_final`: real, opcional.
- `custo_gross`: real, opcional.
- `avaliacao_problema_resolvido`: booleano ou inteiro, opcional.
- `avaliacao_nota`: real, opcional.
- `sla_status`: texto derivado ou reservado para regra futura.
- `tempo_resolucao`: real derivado, opcional.
- `dados_originais`: JSON/texto, opcional; usado para preservar payload não mapeado.
- `criado_em`: datetime.
- `atualizado_em`: datetime.

### `tecnicos`

- `tecnico_id`: inteiro, chave primária.
- `nome`: texto.
- `equipe`: texto, opcional.
- `ativo`: booleano.
- `criado_em`: datetime.
- `atualizado_em`: datetime.

### `categorias`

- `categoria_id`: inteiro, chave primária.
- `nome`: texto.
- `categoria_pai_id`: inteiro, opcional.
- `ativa`: booleano.
- `criado_em`: datetime.
- `atualizado_em`: datetime.

### `sync_runs`

- `id`: inteiro, chave primária.
- `tipo`: texto.
- `iniciada_em`: datetime.
- `concluida_em`: datetime, opcional.
- `status`: texto.
- `itens_recebidos`: inteiro.
- `itens_criados`: inteiro.
- `itens_atualizados`: inteiro.
- `mensagem_erro`: texto, opcional.

Índices são necessários para consultas de status, categoria, técnico, prioridade, datas e chave da execução incremental.

## 6. Configuração

Variáveis propostas:

- `TOMTICKET_API_URL`
- `TOMTICKET_API_TOKEN`
- `TOMTICKET_TIMEOUT_SECONDS`
- `SQLITE_DATABASE_PATH`
- `TOMTICKET_PAGE_SIZE` — padrão inicial: 50, respeitando o limite documentado.
- `TOMTICKET_SYNC_INTERVAL_MINUTES`

Nenhum segredo será versionado. Um exemplo seguro será fornecido em `.env.example` após aprovação.

O intervalo de 30 minutos documentado no README será adotado como configuração padrão, sem iniciar um processo agendador nesta sprint.

## 7. Fluxo de sincronização

### Sincronização completa

1. Validar configuração.
2. Abrir/criar o banco SQLite.
3. Criar ou verificar schema.
4. Registrar uma execução em `sync_runs`.
5. Obter chamados por paginação até esgotar os registros.
6. Normalizar dados suportados pelo modelo.
7. Inserir novos registros e atualizar os existentes.
8. Sincronizar técnicos e categorias.
9. Finalizar a execução com contadores e status.

### Sincronização incremental

1. Consultar a última execução bem-sucedida.
2. Solicitar registros modificados usando `last_update_ge` no endpoint `GET /v2.0/ticket/list`.
3. Converter a referência UTC para o formato `YYYY-MM-DD HH:MM:SS-0300`.
4. Enviar os filtros de atualização antes do parâmetro `page`, iniciando em `page=1`.
5. Respeitar o período máximo de 90 dias documentado pela API.
6. Percorrer todas as páginas até receber menos registros que o limite ou uma resposta sem novos itens.
7. Aplicar os mesmos passos de normalização e persistência.
8. Atualizar a execução apenas após conclusão bem-sucedida.

Caso o período desejado ultrapasse 90 dias, a coleta deverá ser dividida em janelas menores e sequenciais. O intervalo entre requisições deverá respeitar o rate limit documentado de 3 requisições por segundo.

A estratégia incremental não deve inferir modificações sem evidência da API. Caso o filtro não esteja disponível ou seja incompatível, a sincronização completa será usada de forma segura.

## 8. Dependências planejadas

Dependências mínimas após aprovação:

- `httpx` para chamadas HTTP com timeout e suporte a testes.
- `pydantic` ou `pydantic-settings` para configuração tipada.
- `sqlalchemy` para modelagem, migração leve de schema e acesso ao SQLite.
- `pytest` para testes.

Decisão aprovada: a persistência da Sprint 1 utilizará SQLAlchemy com SQLite.

O requisito `Python >=3.11` do README prevalece sobre a versão atual do `pyproject.toml`, até uma decisão posterior.

## 9. Estrutura de diretórios esperada

```text
ticket_manager_ai/
├── app.py                 # adicionado somente em sprint futura
├── main.py
├── pages/                 # adicionado na Sprint 2
├── services/
│   ├── tomticket.py
│   ├── normalizacao.py
│   └── __init__.py
├── database/
│   ├── models.py
│   ├── repository.py
│   └── __init__.py
├── jobs/
│   ├── sync_tomticket.py
│   └── __init__.py
├── config/
│   ├── settings.py
│   └── __init__.py
├── tests/
│   ├── test_settings.py
│   ├── test_tomticket.py
│   ├── test_normalizacao.py
│   ├── test_repository.py
│   └── test_sync_job.py
├── docs/spdd/
│   └── sprint-1-blueprint.md
├── .env.example
├── .gitignore
├── pyproject.toml
└── requirements.txt
```

## 10. Contratos e robustez

- Falhas HTTP deverão ser transformadas em exceções específicas da integração.
- Requests devem possuir timeout configurável e não dependem de timeout infinito.
- Consultas em lote deverão respeitar o limite de 50 chamados por página e o rate limit de 3 requisições por segundo.
- Respostas inesperadas deverão ser rejeitadas ou registradas de forma estruturada.
- Páginas vazias ou repetidas deverão encerrar a coleta com segurança.
- Dados opcionais de data, técnico, categoria e avaliação deverão aceitar ausência.
- Atualizações serão idempotentes: sincronizar o mesmo payload não pode duplicar registros.
- Operações de escrita deverão evitar estado parcial por meio de transações.
- Token e demais segredos não aparecerão em logs ou exceções.

## 11. Testes esperados

### Unitários

- Leitura e validação das configurações.
- Construção de URL e autenticação simulada.
- Paginação.
- Parsing de chamados.
- Parsing de técnicos e categorias.
- Inserção, atualização e idempotência no repositório.
- Atualização de contadores e estado de `sync_runs`.

### Integração local

- Migração/criação do SQLite em diretório temporário.
- Sincronização simulada completa.
- Sincronização simulada incremental.
- Recuperação após falha entre páginas.
- Consulta dos dados persistidos após reinicialização do processo.

A API real só será usada em testes controlados após a confirmação das credenciais e da documentação dos endpoints.

## 12. Critérios de aceitação

A Sprint 1 será considerada concluída quando:

- O projeto possui estrutura Python executável e configuração documentada.
- A aplicação cria o banco SQLite e o schema sem depender de estado prévio.
- Chamados novos são persistidos.
- Chamados existentes são atualizados sem duplicação.
- Técnicos e categorias são sincronizados e relacionados quando possível.
- Uma execução registra início, sucesso ou falha e contadores básicos.
- Dados opcionais não interrompem a sincronização.
- A sincronização pode ser executada novamente de maneira idempotente.
- Falha de autenticação, rede ou resposta inválida produz erro claro sem vazamento de segredo.
- Os testes automatizados da sprint passam.
- Nenhum componente da Sprint 2 ou posterior foi implementado.

## 13. Entregáveis

- Código da estrutura inicial e integração TomTicket.
- Modelos e repositório SQLite.
- Job de sincronização executável.
- Configuração por variáveis de ambiente.
- Testes automatizados.
- Documento `.env.example`.
- Atualização diretamente relacionada no README, se necessário.

## 14. Decisões pendentes que exigem esclarecimento

Antes da implementação, devem ser confirmados:

1. JSON completo da resposta de `GET /v2.0/ticket/list`, especialmente nomes e tipos dos objetos de cliente, situação, status, categoria, departamento e atendente.
2. Endpoint oficial para sincronização direta de técnicos e categorias/departamentos. Caso não exista endpoint dedicado adequado, os registros serão derivados dos chamados disponíveis.
3. Semântica exata de `ticket_id`, `protocol`, `situation.id`, `status.id`, prioridade e avaliação.
4. Convenção oficial para datas e timezone retornadas pela API.
5. Identificador e convenção de atualização do histórico de chamados.
6. Ambiente Python efetivamente utilizado: a versão mínima será alinhada com o README ou o `pyproject.toml`.

Os itens acima não impedem a aprovação do blueprint; eles serão resolvidos no plano de implementação ou por decisão explícita antes da codificação relacionada.

### Decisão confirmada

Não há fluxo de login separado para as chamadas da API. O token definido em `TOMTICKET_API_TOKEN` no `.env` é enviado em cada requisição no cabeçalho `Authorization: Bearer <token>`.

## 15. Plano de implementação sugerido

A implementação deverá seguir esta ordem após aprovação:

1. Configuração e dependências.
2. Schema e repositório SQLite.
3. Cliente HTTP e contratos da API.
4. Normalização dos dados.
5. Sincronização de categorias e técnicos.
6. Sincronização de chamados.
7. Job de linha de comando.
8. Testes unitários e integração local.
9. Documentação de execução.

## 16. Aprovação

Este documento está aguardando aprovação explícita do responsável pelo projeto.

A aprovação deverá indicar, pelo menos:

- `APROVADO` para iniciar a implementação da Sprint 1.
- Ajustes desejados, se houver.
- Confirmar ou corrigir as decisões pendentes da seção 14.

**Nenhuma alteração de código será feita com base neste blueprint enquanto não houver aprovação explícita.**
