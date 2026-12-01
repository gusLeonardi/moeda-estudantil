# Controle do ciclo de vida dos resgates — State

## 1. Descrição

A funcionalidade propõe explicitar o ciclo de vida de um resgate de vantagem nos estados `SOLICITADO`, `AGUARDANDO_UTILIZACAO`, `CONFIRMADO`, `CANCELADO` e `EXPIRADO`. O objeto de domínio deve aceitar somente transições válidas e delegar o comportamento específico ao estado atual, evitando uma cadeia extensa de `if/elif` espalhada por router, service e repository.

### Diagramas

![Ciclo de vida dos resgates](diagramas/estados-resgates.png)

![Visão geral de interação dos resgates](diagramas/visao-geral-resgates.png)

Também estão disponíveis as versões vetoriais [estados-resgates.svg](diagramas/estados-resgates.svg) e [visao-geral-resgates.svg](diagramas/visao-geral-resgates.svg).

## 2. Problema de projeto

Na implementação atual, `ResgateVantagem` não possui estado persistido. O registro nasce após o débito e a confirmação da transação; a utilização é representada apenas por `utilizado_em`. `ResgateService` trata criação e idempotência, enquanto `CupomService` marca o cupom como utilizado. Isso é suficiente para o fluxo atual, mas não representa cancelamento, expiração ou confirmação como estados distintos.

Adicionar condicionais diretamente aos services para cada combinação de estado e evento aumentaria o acoplamento e tornaria transições inválidas mais fáceis de introduzir.

## 3. Análise da implementação atual

O fluxo existente é:

1. `POST /api/resgates` exige perfil `ALUNO` e substitui o `aluno_id` pelo usuário do JWT.
2. `ResgateService` procura a `idempotency_key`; repetição compatível retorna o resgate anterior.
3. O repository verifica vantagem ativa e debita saldo condicionalmente (`saldo >= custo`), criando o resgate e o cupom na mesma transação.
4. Após commit, o service notifica aluno e empresa.
5. `POST /api/cupons/validar` exige a empresa proprietária e atualiza `utilizado_em` uma única vez.

O mapeamento para a proposta é somente conceitual: a criação bem-sucedida leva o resgate a `AGUARDANDO_UTILIZACAO`; a validação do cupom poderá levar a `CONFIRMADO`. Não se deve afirmar que esses estados já existam no banco.

## 4. State GoF

O contexto `Resgate` mantém a referência para um objeto de estado. Cada estado (`SolicitadoState`, `AguardandoUtilizacaoState`, `ConfirmadoState`, `CanceladoState`, `ExpiradoState`) conhece os eventos permitidos e rejeita os demais. O contexto persiste a transição por meio do service/repository.

O padrão é adequado porque o comportamento depende do estado atual e porque há transições com regras diferentes. Ele não elimina a necessidade de uma coluna persistida nem substitui transação, autorização ou controle de concorrência. Em uma aplicação stateless, os objetos de estado devem ser leves e reconstruídos a partir do estado persistido a cada operação.

## 5. Transições propostas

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

## 6. Responsabilidades e GRASP

- **Information Expert:** o objeto `Resgate` e seus estados conhecem as transições válidas; o repository conhece a persistência; o service conhece a coordenação transacional. Nenhum deles deve assumir a responsabilidade dos demais.
- **Controller:** `ResgateService` é o controller de aplicação dos casos de uso de resgate e confirmação/cancelamento, recebendo a intenção do router e coordenando autorização, domínio e persistência.
- **High Cohesion:** cada classe de estado concentra regras do seu estado; `CupomService` continua responsável pela interação de cupom, delegando a transição ao agregado.
- **Low Coupling:** routers e repositories não precisam conhecer todas as combinações de transição; dependem do contrato do agregado/serviço.
- **Protected Variations:** a interface de estado protege o restante do sistema contra mudanças nas regras de transição; a enumeração persistida protege a integração contra a representação interna dos objetos de estado.

Não se atribui Creator ao router. Também não se atribui Pure Fabrication ao banco: repository é uma fabricação de serviço para reduzir acoplamento e concentrar persistência, não uma entidade do domínio.

## 7. Integração futura

Serão necessários, após aprovação:

- um campo `estado` ou equivalente em `resgates_vantagens`, com valor padrão e restrição de domínio;
- possivelmente `expira_em`, `confirmado_em`, `cancelado_em`, motivo e ator da transição;
- objetos de estado e um contexto/agregado `Resgate`;
- métodos no `ResgateService` para confirmar, cancelar e expirar;
- operações atômicas no `VantagemRepository` para impedir corrida entre confirmação, cancelamento e expiração;
- política para restituição e seu registro no extrato;
- rotas e schemas autorizados para empresa, aluno, administração ou job, conforme decisão de negócio;
- migration e testes de transição, concorrência, idempotência e autorização.

O cupom permanece ligado à vantagem e à empresa proprietária. A consulta e a validação continuam protegidas por propriedade derivada do JWT.

## 8. Regras de negócio e critérios de aceitação

1. Um resgate só entra em `AGUARDANDO_UTILIZACAO` após validação de aluno, vantagem ativa, saldo suficiente, débito e gravação do cupom na mesma transação.
2. A mesma chave de idempotência não pode gerar novo débito nem novo cupom.
3. Apenas a empresa proprietária pode confirmar a utilização, salvo uma autoridade administrativa explicitamente definida.
4. Um cupom confirmado não pode ser utilizado novamente.
5. Cancelamento e expiração devem ser idempotentes e não podem reabrir um estado terminal.
6. A expiração deve ser avaliada com base em uma data de validade persistida ou derivada de configuração versionada.
7. Qualquer restituição deve ocorrer no máximo uma vez, com registro auditável e decisão explícita sobre o momento em que é permitida.
8. A API não deve aceitar `aluno_id` ou `empresa_id` como autoridade; deve derivar identidade e propriedade da sessão e do banco.
9. Transições inválidas devem produzir erro de domínio consistente e não alterar o resgate.

## 9. Decisões pendentes

Confirmar se `CONFIRMADO` significa apenas cupom utilizado pela empresa; prazo e relógio de expiração; quem pode cancelar e até quando; se a empresa pode cancelar; se expiração/cancelamento restituem moedas; como tratar uma vantagem desativada após resgates; e se pedidos recusados serão persistidos como `CANCELADO`.
