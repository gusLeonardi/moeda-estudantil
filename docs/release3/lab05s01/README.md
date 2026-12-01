# Release 3 — Lab05S01

## Conquista — Sistema de Moeda Estudantil

Este documento consolida a análise e a modelagem preliminar de duas funcionalidades selecionadas para a Release 3 da atividade Lab05S01:

1. gerenciamento centralizado das configurações do sistema, com aplicação do padrão GoF Singleton;
2. controle do ciclo de vida dos resgates, com aplicação do padrão GoF State.

O escopo desta entrega é exclusivamente analítico e de modelagem. Não foram criadas entidades, rotas, serviços, repositories ou migrations para implementar as funcionalidades.

## 1. Base de análise

A análise foi feita sobre o código e a documentação existentes no repositório. A arquitetura atual é:

```text
React/Vite → FastAPI Router → Services → Repositories → SQLAlchemy → PostgreSQL
```

Os routers tratam HTTP e dependências; os services coordenam regras de negócio e transações; os repositories concentram consultas e persistência; as entidades SQLAlchemy representam o modelo persistido. A autenticação usa JWT e a autorização é conferida no back-end por perfil e, quando pertinente, por propriedade do recurso.

### Situação encontrada

- O valor de crédito semestral de professor aparece como `1.000` na regra atual e na migration de `creditos_semestrais`; não há configuração global persistida para esse valor.
- `ResgateVantagem` possui aluno, vantagem, empresa, custo, cupom, chave de idempotência, data de criação e `utilizado_em`. Não possui campo de estado.
- `ResgateService.create` valida idempotência, aluno, vantagem ativa e saldo; debita atomicamente; grava o resgate e o cupom; confirma a transação; e dispara notificações.
- `CupomService.consultar` e `CupomService.validar` restringem o acesso à empresa proprietária. A validação atual grava `utilizado_em` uma única vez.
- Não há regra implementada para expiração automática, cancelamento do resgate ou restituição das moedas.
- As rotas atuais de resgate são `POST /api/resgates`, `POST /api/cupons/consultar` e `POST /api/cupons/validar`. As duas últimas representam a interação da empresa com o cupom, não um estado explícito do resgate.
- A documentação anterior mantém fontes PlantUML em `docs/modelagem` e usa diagramas de sequência e de visão geral de interação.

## 2. Decisões de escopo

| Item | Decisão para a Release 3 |
|---|---|
| Configurações | Modelar um agregado lógico `ConfiguracaoSistema`, persistido em PostgreSQL e acessado por um serviço centralizado. O Singleton é tratado como ponto único de acesso no processo, não como mecanismo de persistência. |
| Concorrência | A persistência e as restrições transacionais do PostgreSQL são a fonte de verdade. Um Singleton em memória não sincroniza múltiplos workers ou instâncias. |
| Resgates | Modelar explicitamente os cinco estados pedidos: `SOLICITADO`, `AGUARDANDO_UTILIZACAO`, `CONFIRMADO`, `CANCELADO` e `EXPIRADO`. |
| Regras ausentes | Cancelamento, expiração, confirmação pela empresa e restituição de moedas ficam identificados como decisões pendentes, sem serem afirmados como regras atuais. |
| Artefatos | Os quatro fontes PlantUML e suas versões PNG/SVG renderizadas estão no diretório `diagramas/`. |

## 3. Critérios transversais de aceitação

- A documentação diferencia arquitetura atual de arquitetura proposta.
- Cada padrão GoF é justificado pelo problema que resolve, incluindo seus limites.
- Os padrões GRASP são atribuídos apenas quando correspondem a uma responsabilidade concreta.
- Os diagramas usam estados e interações coerentes com os textos e com o código existente.
- Nenhuma alteração de frontend, backend, banco ou migration faz parte desta entrega.

## 4. Artefatos

- [Configurações — Singleton](configuracoes-singleton.md)
- [Resgates — State](resgates-state.md)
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
