# Implementação da Release 3

As duas funcionalidades escolhidas no Lab05S01 foram implementadas sobre a arquitetura existente (`Router → Service → Repository → SQLAlchemy`).

## Configurações centralizadas

`configuracoes_sistema` mantém uma única linha com crédito semestral, validade de cupom, limite geral e versão. `ConfiguracaoRepository` concentra a persistência; `ConfiguracaoService` valida e coordena o caso de uso; `ConfiguracaoManager` é a fachada Singleton de processo, sem manter uma sessão aberta. A fonte de verdade continua sendo o banco.

Somente o token administrativo acessa `GET/PUT /api/admin/configuracoes`. O serviço de crédito semestral consulta o valor persistido, e novos resgates consultam a validade do cupom. A migration cria os valores iniciais de 1.000 moedas, 30 dias e limite de 100%.

## Ciclo de vida dos resgates

`ResgateVantagem.estado` usa `AGUARDANDO_UTILIZACAO`, `CONFIRMADO`, `CANCELADO` e `EXPIRADO`. `ResgateContext` delega as transições aos estados concretos; estados terminais rejeitam novas transições. A criação inicia em `AGUARDANDO_UTILIZACAO`, a validação empresarial confirma, o aluno pode cancelar enquanto pendente e o endpoint interno de expiração processa cupons vencidos.

Cancelamento e expiração devolvem o custo ao saldo do aluno uma única vez (`estorno_em`). A confirmação grava `utilizado_em` e `confirmado_em` na mesma transação. O job interno é `POST /api/moedas/resgates/expirar` com `X-Admin-Token`.

## Decisões adotadas

- Administração das configurações: perfil administrativo.
- Validade padrão: 30 dias a partir da criação do resgate.
- Cancelamento: permitido ao aluno enquanto o cupom aguarda utilização.
- Estorno: automático e idempotente em cancelamento ou expiração.
- A interface reutiliza os cartões, campos, alertas, navegação e paleta existentes.
