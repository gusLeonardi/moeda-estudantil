# Release 3 — Lab05S01

## Conquista — Sistema de Moeda Estudantil

Esta entrega analisa duas funcionalidades selecionadas para a Release 3, com foco principal nos padrões GRASP, nas responsabilidades atribuídas aos componentes e na integração com a arquitetura existente:

1. gerenciamento centralizado das configurações do sistema;
2. controle do ciclo de vida dos resgates.

Singleton e State aparecem como padrões GoF complementares. Eles apoiam a solução, mas não substituem a análise de responsabilidades feita pelos padrões GRASP.

Esta pasta registra a análise e a implementação da Release 3. A implementação concreta está em [implementacao.md](implementacao.md), integrada à arquitetura existente.

## 1. Base de análise

A arquitetura atual é:

```text
React/Vite → FastAPI Router → Services → Repositories → SQLAlchemy → PostgreSQL
```

Os routers tratam HTTP e dependências; os services coordenam casos de uso, regras e transações; os repositories concentram consultas e persistência; e as entidades SQLAlchemy representam o modelo persistido. A autenticação usa JWT e a autorização é conferida no back-end por perfil e, quando pertinente, por propriedade do recurso.

### Situação encontrada

- O crédito semestral de professor aparece como `1.000` na regra atual e na migration de `creditos_semestrais`; não há configuração global persistida para esse valor.
- `ResgateVantagem` possui aluno, vantagem, empresa, custo, cupom, chave de idempotência, data de criação e `utilizado_em`, mas não possui estado persistido.
- `ResgateService.create` valida idempotência, aluno, vantagem ativa e saldo; debita atomicamente; grava o resgate e o cupom; confirma a transação; e dispara notificações.
- `CupomService.consultar` e `CupomService.validar` restringem o acesso à empresa proprietária. A validação atual grava `utilizado_em` uma única vez.
- Não há regra implementada para expiração automática, cancelamento do resgate ou restituição das moedas.
- As rotas atuais de resgate são `POST /api/resgates`, `POST /api/cupons/consultar` e `POST /api/cupons/validar`.

## 2. Decisões de escopo e padrões

| Funcionalidade | Padrões GRASP priorizados | GoF complementar | Decisão arquitetural |
|---|---|---|---|
| Configurações centralizadas | Information Expert, Pure Fabrication, Low Coupling e High Cohesion | Singleton | `ConfiguracaoSistema`, service e repository propostos como responsabilidades separadas, com PostgreSQL como fonte de verdade. |
| Ciclo de vida dos resgates | Information Expert, Polymorphism, Protected Variations e Controller | State | `Resgate` delega o comportamento ao estado atual; `ResgateService` coordena o caso de uso; a transição deve ser persistida de forma atômica. |

Os padrões foram selecionados por responsabilidades concretas, e não apenas por associação nominal às classes. Singleton não representa o ciclo de vida da configuração, e State não é tratado como padrão GRASP.

## 3. Critérios transversais de aceitação

- A documentação distingue a implementação atual da arquitetura proposta.
- Cada padrão GRASP prioritário é relacionado a uma responsabilidade real e possui justificativa técnica.
- Singleton e State são apresentados somente como mecanismos GoF complementares.
- Os services continuam como coordenadores de casos de uso, sem absorver responsabilidades de persistência ou transporte HTTP.
- Os diagramas de estados e de visão geral são coerentes com a documentação e com o código existente.
- As visões gerais usam nós `<<InteractionUse>>`, decisões, fluxos alternativos e nós inicial/final, caracterizando Interaction Overview Diagrams.
- As alterações de frontend, backend, banco e migration estão descritas em [implementacao.md](implementacao.md).

## 4. Artefatos

- [Configurações — GRASP e Singleton](configuracoes-singleton.md)
- [Resgates — GRASP e State](resgates-state.md)
- [Estados das configurações](diagramas/estados-configuracoes.puml)
- [PNG — estados das configurações](diagramas/estados-configuracoes.png) · [SVG](diagramas/estados-configuracoes.svg)
- [Visão geral de interação das configurações](diagramas/visao-geral-configuracoes.puml)
- [PNG — visão geral das configurações](diagramas/visao-geral-configuracoes.png) · [SVG](diagramas/visao-geral-configuracoes.svg)
- [Estados dos resgates](diagramas/estados-resgates.puml)
- [PNG — estados dos resgates](diagramas/estados-resgates.png) · [SVG](diagramas/estados-resgates.svg)
- [Visão geral de interação dos resgates](diagramas/visao-geral-resgates.puml)
- [PNG — visão geral dos resgates](diagramas/visao-geral-resgates.png) · [SVG](diagramas/visao-geral-resgates.svg)

## 5. Pendências para implementação

Antes da implementação, a equipe deverá confirmar o responsável por alterar configurações, a política de versionamento/auditoria, os prazos efetivos de validade, os gatilhos de expiração, a autoridade para cancelamento, o significado operacional de confirmação e se o cancelamento ou a expiração restituem moedas.

## 6. Checklist da Lab05S01

- [x] Duas funcionalidades selecionadas e mantidas no escopo.
- [x] Problema de projeto e responsabilidades identificados para cada funcionalidade.
- [x] Padrões GRASP priorizados e justificados individualmente.
- [x] Padrões GoF complementares identificados sem confundi-los com GRASP.
- [x] Integração proposta com routers, services, repositories, entidades e PostgreSQL.
- [x] Diagrama de estados para cada funcionalidade.
- [x] Diagrama de visão geral para cada funcionalidade.
- [x] Fontes PlantUML, PNG e SVG disponíveis.
- [x] Regras atuais, regras propostas e pendências diferenciadas.
