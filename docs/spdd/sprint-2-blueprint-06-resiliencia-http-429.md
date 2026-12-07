# Blueprint 06 - Resiliência HTTP para limite de requisições 429

> Status: **Aguardando aprovação**  
> Escopo: integração TomTicket - tratamento de rate limit e HTTP 429  
> Dependência: cliente HTTP da Sprint 1 e sincronização incremental/completa já implementados  
> Regra SPDD: nenhuma implementação deste escopo deve começar antes da aprovação explícita deste blueprint.

## 1. Contexto

Uma nova requisição à API TomTicket retornou HTTP `429 Too Many Requests`. O cliente atual (`services/tomticket.py`) aplica uma pausa fixa de aproximadamente 333 ms entre requisições feitas pela mesma instância, o que busca respeitar o limite documentado de 3 requisições por segundo.

Entretanto, quando a API responde com HTTP 429, o cliente encerra a chamada imediatamente com `TomTicketError`. Não interpreta `Retry-After`, não realiza novas tentativas e não diferencia o rate limit de outros erros HTTP.

O limitador atual também mantém o horário da última chamada no objeto de cliente. Ele não coordena chamadas concorrentes vindas de instâncias diferentes no mesmo processo, nem processos independentes.

## 2. Objetivo

Aumentar a resiliência da integração TomTicket para que respostas HTTP 429 transitórias sejam tratadas por espera e retentativa limitada, sem:

- exceder indefinidamente o tempo de uma sincronização;
- repetir uma chamada indefinidamente;
- ignorar o intervalo indicado pela API;
- mascarar outros erros HTTP como se fossem rate limit;
- marcar uma sincronização como sucesso quando a chamada continuar falhando.

## 3. Escopo proposto

1. Interpretar a resposta HTTP 429 como rate limit transitório.
2. Respeitar o cabeçalho `Retry-After` quando presente e válido.
3. Usar espera exponencial limitada com jitter quando o cabeçalho não estiver presente ou não puder ser interpretado.
4. Permitir configurar o número máximo de retentativas e os limites de espera.
5. Preservar o espaçamento preventivo entre requisições.
6. Manter o tratamento de timeout, falha de transporte, autenticação e outros status HTTP.
7. Cobrir listagem, detalhe e catálogo com a mesma política de retentativa.
8. Expor erro final sanitizado quando o limite de tentativas for excedido.
9. Registrar a sincronização como `failed` quando a API continuar retornando 429 após as tentativas permitidas.

## 4. Fora do escopo

- Retentar automaticamente todos os códigos HTTP 4xx ou 5xx.
- Retentar erros de autenticação 401 ou 403.
- Alterar filtros ou paginação da API.
- Aumentar a taxa de requisições acima do limite documentado.
- Repetir operações de escrita. O cliente atual usa GET para os endpoints cobertos.
- Implementar fila distribuída ou coordenação de rate limit entre múltiplas máquinas/processos.
- Alterar schema do banco ou criar tabelas para métricas de transporte.
- Reduzir volume de chamadas de detalhe, alterar janela incremental ou fazer consultas em lote.
- Registrar token, cabeçalho Authorization, payload de chamado ou dados pessoais nos logs.

## 5. Política de chamadas

### Limite preventivo

- Manter o limite documentado de, no máximo, 3 requisições por segundo.
- Preservar a espera preventiva entre chamadas sucessivas.
- Quando várias chamadas concorrentes ocorrerem na mesma instância do processo, serializá-las pelo mesmo limitador compartilhado.
- A coordenação entre processos independentes não será garantida nesta revisão; a documentação deverá deixar essa limitação explícita.

### Tratamento de HTTP 429

Para cada chamada GET:

1. Enviar a requisição normalmente após o limitador preventivo.
2. Se a resposta não for 429, seguir o tratamento atual.
3. Se a resposta for 429 e houver tentativas restantes:
   - ler `Retry-After`;
   - aceitar valor em segundos;
   - aceitar data HTTP válida, calculando o intervalo até esse instante;
   - validar a espera contra o teto configurado;
   - esperar e repetir a mesma chamada com os mesmos parâmetros.
4. Se `Retry-After` estiver ausente ou inválido, usar backoff exponencial com jitter e teto configurado.
5. Se o limite de tentativas for esgotado, lançar erro tipado/sanitizado indicando rate limit e número de tentativas, sem incluir token nem conteúdo sensível.

A contagem deverá diferenciar chamada inicial e tentativas adicionais. A configuração recomendada é `5` retentativas além da primeira tentativa; esse valor deverá ser confirmável no código de configuração e coberto por teste.

### Backoff sem Retry-After

Proposta de cálculo:

```text
espera = min(base * 2^(n-1) + jitter, teto)
```

Valores iniciais recomendados:

- base: 1 segundo;
- jitter: aleatório uniforme de 0 a 250 ms;
- teto: 30 segundos;
- retentativas adicionais: 5.

A espera fornecida por `Retry-After` também não poderá ultrapassar o teto configurado. Caso a API peça espera superior ao teto, abortar com erro explícito, sem retentar antes da hora indicada pelo servidor.

## 6. Configuração

Adicionar configurações tipadas com defaults documentados:

- `TOMTICKET_MAX_RETRIES=5`;
- `TOMTICKET_RETRY_BASE_SECONDS=1`;
- `TOMTICKET_RETRY_MAX_SECONDS=30`;
- `TOMTICKET_RETRY_JITTER_SECONDS=0.25`;
- `TOMTICKET_REQUESTS_PER_SECOND=3`.

Restrições:

- máximo de retentativas: inteiro não negativo;
- base e teto: positivos;
- jitter: não negativo;
- requests por segundo: positivo e não superior ao limite oficial de 3 sem revisão documental;
- caso `Retry-After` válido seja maior que o teto, a chamada aborta sem retentar antes do tempo indicado.

Se a equipe preferir defaults fixos internos, as configurações de retry poderão ser mantidas no `TomTicketClient`; a escolha deve evitar configuração redundante entre settings e cliente.

## 7. Integração com sincronização

- A política deve estar encapsulada no cliente `TomTicketClient._get`, para ser aplicada uniformemente aos endpoints usados.
- Uma resposta final 429 após retries deve propagar erro ao `SyncJob`.
- O `SyncJob` deve manter comportamento atual: registrar a execução como `failed` e não informar sucesso integral.
- Os dados ainda não commitados da sincronização atual devem continuar sujeitos ao rollback da sessão.
- Snapshots de detalhe já commitados por execuções anteriores não podem ser apagados ou substituídos por uma tentativa que falhou.
- A chamada repetida deve conservar endpoint, query params, cabeçalhos e token sem expor o segredo em exceções ou logs.

## 8. Observabilidade

A informação de diagnóstico poderá incluir:

- endpoint lógico, sem query que contenha dados pessoais;
- número da tentativa;
- duração da espera;
- se a espera veio de `Retry-After` ou backoff;
- status final;
- execução de sincronização associada, quando disponível.

Não incluir:

- token de API;
- cabeçalho Authorization;
- query string completa quando contenha identificadores de cliente/chamado;
- payload de chamado;
- conteúdo de respostas.

Não é necessário criar métricas persistidas no banco nesta revisão. Logs estruturados ou mensagens de diagnóstico existentes são suficientes.

## 9. Robustez e casos especiais

- `Retry-After` pode ser um número inteiro/decimal em segundos ou uma data HTTP.
- Valor negativo, texto arbitrário ou data inválida será tratado como cabeçalho inválido e acionará backoff.
- Um valor de espera que ultrapasse o teto configurado abortará com erro explícito conforme decisão recomendada.
- Uma resposta 429 com corpo não JSON deve continuar sendo tratada como 429 antes da tentativa de decodificar JSON.
- 401/403 não serão repetidos.
- Outros 4xx não serão repetidos.
- Erros 5xx e erros de rede manterão o comportamento atual nesta revisão; retentativas para esses casos exigem decisão separada.
- Cada tentativa, inclusive retries, deverá respeitar o limitador preventivo.
- O teste deverá substituir relógio, espera e jitter por dependências controladas para não atrasar a suíte.

## 10. Testes e critérios de aceitação

### Testes unitários

- 429 seguido de 200 faz uma nova tentativa e retorna o JSON esperado.
- `Retry-After` em segundos controla o intervalo da tentativa seguinte.
- `Retry-After` em data HTTP é interpretado corretamente.
- `Retry-After` inválido usa backoff exponencial limitado.
- espera superior ao teto configurado aborta sem chamada antecipada.
- número máximo de tentativas é respeitado.
- 429 persistente lança erro tipado/sanitizado.
- a resposta 429 não precisa ser JSON válido para acionar retry.
- 401/403 não são repetidos.
- outros 4xx não são repetidos.
- o limitador preventivo é respeitado entre tentativas.
- duas chamadas concorrentes pela mesma instância compartilham o limitador.
- logs/erros não expõem token ou Authorization.

### Testes de integração

- erro 429 durante listagem marca o `SyncRun` como `failed` após esgotar retries;
- erro 429 durante detalhe marca a execução como `failed`;
- dados previamente persistidos permanecem íntegros;
- execução bem-sucedida depois de retry registra `success` e os contadores esperados;
- endpoints de lista, detalhe e catálogo usam a mesma política;
- suíte existente de sincronização continua passando.

### Critérios de aceitação

- HTTP 429 transitório pode ser recuperado sem intervenção manual;
- `Retry-After` é respeitado dentro do teto definido;
- retentativas têm limite, atraso limitado e jitter quando aplicável;
- o cliente não repete erros que não são 429;
- sincronização esgotada permanece `failed`, nunca `success`;
- o limite preventivo documentado de 3 requisições por segundo permanece aplicado;
- nenhuma credencial ou conteúdo sensível aparece em logs/exceções;
- testes automatizados são determinísticos e não esperam em tempo real;
- nenhum schema ou dado histórico precisa ser migrado.

## 11. Aprovação

Este blueprint propõe tratar especificamente HTTP 429 na integração TomTicket, sem iniciar implementação antes da aprovação explícita.

Após aprovação, a implementação poderá alterar `services/tomticket.py`, `config/settings.py`, testes associados e documentação de configuração. Não deverá modificar blueprints anteriores.
