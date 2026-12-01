# Controle do ciclo de vida dos resgates — GRASP e State

## 1. Descrição da funcionalidade

A funcionalidade propõe explicitar o ciclo de vida de um resgate de vantagem nos estados `SOLICITADO`, `AGUARDANDO_UTILIZACAO`, `CONFIRMADO`, `CANCELADO` e `EXPIRADO`. O resgate deve aceitar somente transições válidas e executar o comportamento correspondente ao estado atual.

O foco desta análise é a distribuição de responsabilidades pelos padrões GRASP. O padrão State é complementar: ele fornece uma forma GoF de representar o comportamento variável de cada estado.

### Diagramas

![Ciclo de vida dos resgates](diagramas/estados-resgates.png)

![Visão geral de interação dos resgates](diagramas/visao-geral-resgates.png)

Também estão disponíveis as versões vetoriais [estados-resgates.svg](diagramas/estados-resgates.svg) e [visao-geral-resgates.svg](diagramas/visao-geral-resgates.svg).

## 2. Problema de projeto

Na implementação atual, `ResgateVantagem` não possui estado persistido. O registro nasce após o débito e a confirmação da transação; a utilização é representada apenas por `utilizado_em`. `ResgateService` trata criação e idempotência, enquanto `CupomService` marca o cupom como utilizado.

A evolução para cancelamento, expiração e confirmação introduziria comportamentos dependentes do estado. Concentrar todas as combinações em condicionais nos services aumentaria o acoplamento e tornaria transições inválidas mais fáceis de introduzir. O problema é atribuir cada decisão ao componente que possui as informações e proteger o restante da arquitetura contra a variação das regras.

## 3. Análise da implementação atual

O fluxo existente é:

1. `POST /api/resgates` exige perfil `ALUNO` e substitui o `aluno_id` pelo usuário do JWT.
2. `ResgateService` procura a `idempotency_key`; repetição compatível retorna o resgate anterior.
3. O repository verifica vantagem ativa e debita saldo condicionalmente (`saldo >= custo`), criando o resgate e o cupom na mesma transação.
4. Após commit, o service notifica aluno e empresa.
5. `POST /api/cupons/validar` exige a empresa proprietária e atualiza `utilizado_em` uma única vez.

O mapeamento para a proposta é conceitual: a criação bem-sucedida levaria a `AGUARDANDO_UTILIZACAO`; a validação do cupom poderia levar a `CONFIRMADO`. Esses estados ainda não existem no banco.

## 4. Responsabilidades propostas

| Componente proposto | Responsabilidade | Limite da responsabilidade |
|---|---|---|
| `Resgate`/`ResgateVantagem` | Manter identidade, estado atual e invariantes do resgate. | Não trata HTTP nem decide a infraestrutura de persistência. |
| `ResgateState` | Definir operações de transição disponíveis no estado atual. | Não autentica o usuário nem grava diretamente no banco. |
| Estados concretos | Implementar as regras próprias de `SOLICITADO`, `AGUARDANDO_UTILIZACAO`, `CONFIRMADO`, `CANCELADO` e `EXPIRADO`. | Não coordenam o caso de uso inteiro. |
| `ResgateService` | Receber a intenção do caso de uso, verificar pré-condições, coordenar transação e persistir a transição. | Não deve concentrar todos os comportamentos de estado em condicionais. |
| `CupomService` | Coordenar consulta/validação do cupom pela empresa proprietária e solicitar a transição correspondente. | Não substitui o agregado na decisão do estado. |
| `VantagemRepository` | Buscar resgate, vantagem e propriedade; executar atualizações atômicas. | Não define a política de negócio de cancelamento ou expiração. |

## 5. GRASP como eixo da solução

### 5.1 Information Expert

O agregado `Resgate` é o especialista por manter o estado atual e impedir transições incompatíveis com suas invariantes. Cada estado concreto é especialista no comportamento permitido enquanto o resgate estiver naquele estado: por exemplo, `AguardandoUtilizacaoState` pode aceitar confirmação, cancelamento autorizado ou expiração, enquanto estados terminais rejeitam novas transições.

O `VantagemRepository` é especialista em recuperar dados e verificar a propriedade persistida; o `ResgateService` é especialista na coordenação transacional do caso de uso. A atribuição evita que router, repository ou controller decidam sozinhos todas as regras do ciclo de vida.

### 5.2 Polymorphism

O contrato `ResgateState` define operações como confirmar, cancelar e expirar. Estados concretos implementam essas operações de acordo com o estado atual. Assim, o contexto delega o comportamento sem uma sequência extensa de `if/elif` para cada combinação.

Polymorphism é GRASP porque a variação de comportamento é distribuída por implementações de uma mesma interface. State é o padrão GoF complementar que organiza essa delegação e a troca do estado atual.

### 5.3 Protected Variations

A interface `ResgateState` protege `ResgateService`, `CupomService` e os routers contra mudanças nas regras de transição. Uma nova regra, como uma janela de cancelamento ou uma política adicional de expiração, pode ser incorporada ao comportamento do estado e ao contrato do agregado sem espalhar condicionais por toda a aplicação.

A representação persistida também deve proteger a integração: uma enumeração/coluna de estado estável no banco deve ser traduzida pelos objetos de estado, sem obrigar o restante do sistema a conhecer detalhes da implementação interna.

### 5.4 Controller

`ResgateService` é o controller de aplicação dos casos de uso de solicitar, confirmar, cancelar e expirar resgate. Ele recebe a intenção do router, coordena autenticação/autorização já fornecida pelas dependências, chama o agregado e organiza commit/rollback.

O controller não deve conter a regra detalhada de cada estado nem realizar consultas SQL diretamente. No fluxo de cupom, `CupomService` atua como controller específico da interação de consulta/validação e delega a mudança de estado ao agregado/serviço de resgate.

### Síntese da distribuição GRASP

| Padrão | Responsável principal | Justificativa |
|---|---|---|
| Information Expert | `Resgate` e estados concretos | Possuem o estado atual e as informações para aceitar ou rejeitar transições. |
| Polymorphism | Interface `ResgateState` e estados concretos | Distribui comportamentos variáveis por estado, evitando condicionais extensas. |
| Protected Variations | Contrato `ResgateState` e tradução da coluna persistida | Isola mudanças nas regras de transição e na representação interna. |
| Controller | `ResgateService` e, no fluxo de cupom, `CupomService` | Coordena casos de uso sem absorver regras de entidade, estado ou persistência. |

## 6. State GoF como mecanismo complementar

O contexto `Resgate` mantém uma referência para um objeto de estado. Cada estado (`SolicitadoState`, `AguardandoUtilizacaoState`, `ConfirmadoState`, `CanceladoState`, `ExpiradoState`) conhece os eventos permitidos e rejeita os demais.

O padrão é adequado porque o comportamento depende do estado atual e porque há transições com regras diferentes. Ele não elimina a necessidade de uma coluna persistida, autorização, transação ou controle de concorrência. Em uma aplicação stateless, os objetos de estado devem ser leves e reconstruídos a partir do estado persistido a cada operação.

## 7. Transições propostas

| Origem | Evento | Destino | Situação |
|---|---|---|---|
| `SOLICITADO` | validação do pedido, saldo e disponibilidade aprovadas | `AGUARDANDO_UTILIZACAO` | Parte da proposta; o débito e a criação transacional já existem. |
| `SOLICITADO` | rejeição antes do débito | `CANCELADO` ou nenhum registro | Definir se pedidos rejeitados serão persistidos. |
| `AGUARDANDO_UTILIZACAO` | empresa confirma cupom válido e não utilizado | `CONFIRMADO` | Proposto; hoje apenas `utilizado_em` é gravado. |
| `AGUARDANDO_UTILIZACAO` | cancelamento autorizado | `CANCELADO` | Regra ainda não implementada. |
| `AGUARDANDO_UTILIZACAO` | prazo vencido | `EXPIRADO` | Regra ainda não implementada. |
| `CONFIRMADO` | qualquer nova utilização | rejeição | O cupom atual já impede segunda utilização. |
| `CANCELADO`/`EXPIRADO` | confirmação ou cancelamento novamente | rejeição | Regra de imutabilidade terminal proposta. |

Restituição de moedas não é inferida. Se aprovada, deverá ser uma operação idempotente, registrada no extrato e vinculada ao resgate, para impedir restituição duplicada.

## 8. Integração com a arquitetura existente

O fluxo futuro será `Router → ResgateService/CupomService → Resgate + ResgateState → VantagemRepository/MoedasRepository → PostgreSQL`. A autenticação e a propriedade da empresa continuam sendo verificadas no back-end a partir do JWT e dos relacionamentos persistidos.

Serão necessários, após aprovação:

- um campo `estado` ou equivalente em `resgates_vantagens`, com valor padrão e restrição de domínio;
- possivelmente `expira_em`, `confirmado_em`, `cancelado_em`, motivo e ator da transição;
- o contrato e as implementações de `ResgateState`;
- métodos no `ResgateService` para confirmar, cancelar e expirar;
- operações atômicas no repository para impedir corrida entre confirmações, cancelamentos e expirações;
- política para restituição e seu registro no extrato;
- rotas e schemas autorizados para empresa, aluno, administração ou job, conforme decisão de negócio;
- migration e testes de transição, concorrência, idempotência e autorização.

## 9. Regras de negócio e critérios de aceitação

1. Um resgate só entra em `AGUARDANDO_UTILIZACAO` após validação de aluno, vantagem ativa, saldo suficiente, débito e gravação do cupom na mesma transação.
2. A mesma chave de idempotência não pode gerar novo débito nem novo cupom.
3. Apenas a empresa proprietária pode confirmar a utilização, salvo autoridade administrativa explicitamente definida.
4. Um cupom confirmado não pode ser utilizado novamente.
5. Cancelamento e expiração devem ser idempotentes e não podem reabrir um estado terminal.
6. A expiração deve ser avaliada com base em data de validade persistida ou derivada de configuração versionada.
7. Qualquer restituição deve ocorrer no máximo uma vez, com registro auditável e decisão explícita sobre o momento em que é permitida.
8. A API não deve aceitar `aluno_id` ou `empresa_id` como autoridade; deve derivar identidade e propriedade da sessão e do banco.
9. Transições inválidas devem produzir erro de domínio consistente e não alterar o resgate.

## 10. Decisões pendentes

Confirmar se `CONFIRMADO` significa apenas cupom utilizado pela empresa; prazo e relógio de expiração; quem pode cancelar e até quando; se a empresa pode cancelar; se expiração/cancelamento restituem moedas; como tratar uma vantagem desativada após resgates; e se pedidos recusados serão persistidos como `CANCELADO`.
