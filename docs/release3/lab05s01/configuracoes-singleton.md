# Gerenciamento centralizado das configurações — GRASP e Singleton

## 1. Descrição da funcionalidade

A funcionalidade propõe centralizar parâmetros globais do Conquista, como a quantidade de moedas concedida a professores a cada semestre, a validade dos cupons, limites gerais de benefícios e parâmetros das regras de utilização. O objetivo é evitar valores duplicados em routers, services, scripts ou migrations e permitir consulta e atualização controladas.

O valor atual identificado para o crédito semestral é `1.000` moedas. Esse valor está associado à regra de crédito e à migration existente, não a uma configuração global editável.

### Diagramas

![Ciclo de vida da configuração global](diagramas/estados-configuracoes.png)

![Visão geral de interação das configurações](diagramas/visao-geral-configuracoes.png)

Também estão disponíveis as versões vetoriais [estados-configuracoes.svg](diagramas/estados-configuracoes.svg) e [visao-geral-configuracoes.svg](diagramas/visao-geral-configuracoes.svg).

## 2. Problema de projeto

Os parâmetros globais tendem a ficar espalhados por constantes, valores literais e regras específicas de cada fluxo. Isso produz divergência entre crédito semestral, validação de cupons e futuras regras de benefícios. Também não existe hoje um ponto único para validar limites, autorizar alterações ou registrar a origem de uma mudança.

O problema de projeto é distribuir as responsabilidades de modo que a regra permaneça coesa, o transporte HTTP e a persistência permaneçam desacoplados e os diferentes módulos consultem a mesma política de configuração.

## 3. Análise da implementação atual

Hoje, a arquitetura separa HTTP, negócio e persistência. A autorização usa `require_admin` para a conta administrativa e `require_role` para os perfis de usuário. A migration `20261109_0005_creditos_semestrais.py` cria o histórico de créditos e usa `1000.00` na carga inicial; o service de créditos aplica a regra do período.

Não há:

- entidade/tabela `configuracoes_sistema`;
- schema de consulta ou atualização;
- `ConfiguracaoRepository`;
- `ConfiguracaoService`;
- rota administrativa de consulta ou alteração;
- versionamento, auditoria ou cache compartilhado.

Os componentes descritos a seguir são, portanto, proposta da Release 3.

## 4. Responsabilidades propostas

| Componente proposto | Responsabilidade | Limite da responsabilidade |
|---|---|---|
| `ConfiguracaoSistema` | Representar parâmetros globais, valores vigentes e, se aprovado, versão e vigência. | Não trata HTTP nem abre transações. |
| `ConfiguracaoService` | Aplicar regras de domínio, validar valores e coordenar consulta/atualização. | Não conhece detalhes de rota ou SQL específico. |
| `ConfiguracaoRepository` | Consultar e persistir a configuração no PostgreSQL, com transação e concorrência. | Não decide permissões nem regras de negócio. |
| Router administrativo | Receber a requisição, exigir perfil autorizado e delegar ao service. | Não valida regras de domínio extensas. |
| Schemas | Validar formato de entrada e saída da API. | Não substituem a validação do domínio. |
| `ConfiguracaoManager` | Oferecer fachada única no processo e coordenar recarga/invalidação local. | Não é fonte de verdade nem mantém `Session` longa. |

## 5. GRASP como eixo da solução

### 5.1 Information Expert

O princípio atribui uma responsabilidade a quem possui as informações necessárias para executá-la. Na proposta, `ConfiguracaoSistema` é o especialista pelos próprios invariantes e pela validade dos seus valores; `ConfiguracaoService` é o especialista pelas regras de atualização que envolvem o conjunto de parâmetros; e `ConfiguracaoRepository` é o especialista no mapeamento e na persistência.

Essa divisão evita colocar regras no router ou no Singleton. O service não deve duplicar detalhes SQL, e o repository não deve decidir se um prazo ou limite é permitido pelo negócio.

### 5.2 Pure Fabrication

`ConfiguracaoRepository` e `ConfiguracaoService` são componentes de serviço criados para organizar responsabilidades que não pertencem naturalmente à entidade persistida nem ao router. O repository encapsula acesso ao PostgreSQL; o service coordena validação, transação e auditoria.

Essa fabricação é justificável porque reduz o acoplamento entre o domínio, FastAPI e SQLAlchemy. Ela não transforma esses componentes em entidades de negócio: sua existência é arquitetural e orientada à coesão e à manutenção.

### 5.3 Low Coupling

O router depende do contrato do `ConfiguracaoService`, e o service depende do contrato do repository. A entidade não depende de FastAPI, e o restante do sistema não precisa conhecer detalhes de SQLAlchemy, cache ou auditoria.

O baixo acoplamento também orienta o uso do Singleton: a fachada não deve ser usada por todos os componentes como um depósito global de sessões ou regras. A leitura e a atualização passam por contratos e pela persistência transacional.

### 5.4 High Cohesion

Cada componente mantém responsabilidades relacionadas:

- a entidade representa e valida invariantes da configuração;
- o service coordena regras e o caso de uso;
- o repository persiste;
- o router trata HTTP e autorização;
- o manager coordena acesso local e recarga.

Essa separação evita uma classe central que leia banco, valide payload, autorize usuário, controle HTTP e mantenha cache ao mesmo tempo.

### Síntese da distribuição GRASP

| Padrão | Responsável principal | Decisão |
|---|---|---|
| Information Expert | `ConfiguracaoSistema`, `ConfiguracaoService` e `ConfiguracaoRepository`, cada qual dentro do seu conhecimento | A informação não é deslocada para router ou manager sem necessidade. |
| Pure Fabrication | `ConfiguracaoService` e `ConfiguracaoRepository` | Serviços artificiais organizam o caso de uso e a persistência sem poluir a entidade. |
| Low Coupling | Contratos entre router, service e repository | Mudanças em FastAPI, PostgreSQL, cache ou auditoria têm impacto localizado. |
| High Cohesion | Separação de entidade, service, repository e router | Cada componente possui uma razão principal para mudar. |

## 6. Singleton GoF como mecanismo complementar

O `ConfiguracaoManager` pode aplicar Singleton GoF para oferecer uma única fachada de gerenciamento dentro de um processo do backend. Esse padrão apoia a centralização do acesso, mas não é a justificativa principal da distribuição de responsabilidades.

O Singleton não deve ser confundido com a entidade persistida nem com o ciclo de vida da configuração. A tabela PostgreSQL continua sendo a fonte de verdade e deve possuir uma chave estável ou uma regra que impeça múltiplas configurações globais ativas.

### Limitações

- Um Singleton Python é único apenas no processo. Workers Uvicorn/Gunicorn, réplicas no Render ou instâncias diferentes terão objetos distintos.
- Cache em memória pode ficar desatualizado após alteração feita em outro processo.
- Reinício do processo elimina o estado em memória.
- Testes podem sofrer com estado global se não houver reset ou injeção controlada.

Por isso, o Singleton deve ser uma fachada/cache de processo, sem manter `Session` SQLAlchemy de longa duração. PostgreSQL, transações, versão/bloqueio da linha e eventual invalidação distribuída permanecem responsáveis pela consistência entre instâncias.

## 7. Integração com a arquitetura existente

O fluxo futuro é `Router → ConfiguracaoService → ConfiguracaoRepository → PostgreSQL`, com o `ConfiguracaoManager` como fachada local quando essa decisão for mantida. O service de créditos semestrais e futuros serviços de cupom/benefício consultariam o mesmo contrato, sem ler literais próprios.

A autorização deve continuar administrativa, com identidade derivada do JWT. A futura migration deverá criar a estrutura persistida e suas restrições. A escolha entre uma linha com colunas tipadas e uma tabela chave/valor permanece pendente, pois afeta validação, auditoria e evolução do schema.

## 8. Regras de negócio e critérios de aceitação

1. Somente o perfil autorizado consulta ou altera configurações globais.
2. O crédito semestral aceita apenas quantidade positiva e respeita a idempotência por período já existente.
3. O prazo de cupom é positivo e não invalida cupons existentes sem política explícita.
4. Limites e parâmetros de utilização são validados pelo service antes do commit.
5. Atualização inválida não altera a configuração persistida.
6. Atualizações concorrentes não perdem silenciosamente uma alteração.
7. A consulta retorna a configuração vigente e, se adotada, sua versão.
8. Alterações autorizadas são auditáveis se essa exigência for confirmada.
9. O ciclo de vida mostrado no diagrama é o da configuração como objeto de negócio, não o mecanismo de instanciação do Singleton.

## 9. Decisões pendentes

Confirmar o perfil responsável, os parâmetros e unidades, a validade atual, o tratamento de cupons emitidos antes de uma alteração, o versionamento/auditoria, a atualização imediata ou agendada e a estratégia de sincronização entre instâncias.
