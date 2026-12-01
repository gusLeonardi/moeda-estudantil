# Gerenciamento centralizado das configurações — Singleton

## 1. Descrição

A funcionalidade propõe centralizar parâmetros globais do Conquista, como a quantidade de moedas concedida a professores a cada semestre, a validade dos cupons, limites gerais de benefícios e parâmetros das regras de utilização. O objetivo é evitar que esses valores sejam duplicados em routers, services, scripts ou migrations e permitir consulta e atualização controladas.

O valor atual identificado para o crédito semestral é `1.000` moedas. Esse valor está associado à regra de crédito e à migration existente, não a uma configuração global editável.

### Diagramas

![Ciclo de vida da configuração global](diagramas/estados-configuracoes.png)

![Visão geral de interação das configurações](diagramas/visao-geral-configuracoes.png)

Também estão disponíveis as versões vetoriais [estados-configuracoes.svg](diagramas/estados-configuracoes.svg) e [visao-geral-configuracoes.svg](diagramas/visao-geral-configuracoes.svg).

## 2. Problema de projeto

Os parâmetros globais tendem a ficar espalhados por constantes, valores literais e regras específicas de cada fluxo. Isso produz divergência entre crédito semestral, validação de cupons e futuras regras de benefícios. Também não existe hoje um ponto único para autorizar alterações, validar limites ou registrar a origem de uma mudança.

O problema não é apenas “obter uma instância”. É garantir uma política única de leitura, validação, atualização e persistência de valores que são globais ao sistema.

## 3. Análise da implementação atual

Hoje, a arquitetura já separa HTTP, negócio e persistência. A autorização usa `require_admin` para a conta administrativa e `require_role` para os perfis de usuário. A migration `20261109_0005_creditos_semestrais.py` cria o histórico de créditos e usa `1000.00` na carga inicial; o service de créditos aplica a regra do período. Não há:

- entidade/tabela `configuracoes_sistema`;
- schema de consulta ou atualização de configurações;
- repository de configurações;
- service de configurações;
- rota administrativa de consulta ou alteração;
- versionamento, auditoria ou cache compartilhado de configuração.

Portanto, os elementos abaixo são proposta da Release 3 e não descrição de classes existentes.

## 4. Responsabilidades propostas

| Componente proposto | Responsabilidade |
|---|---|
| `ConfiguracaoSistema` | Representar o conjunto de parâmetros globais, seus valores, vigência e metadados de auditoria. |
| `ConfiguracaoRepository` | Ler e atualizar a configuração no PostgreSQL, usando transação e controle de concorrência. |
| `ConfiguracaoService` | Validar valores, aplicar política de atualização e coordenar repository e auditoria. |
| `ConfiguracaoManager` | Ponto único de acesso no processo; entregar uma configuração carregada e coordenar invalidação/recarregamento. |
| Router administrativo | Expor consulta e atualização, delegando autenticação/autorização e regras ao service. |
| Schemas de configuração | Validar formato de entrada e saída da API sem substituir a validação de domínio. |
| Auditoria | Registrar ator, horário, valores anterior/novo e motivo, caso a equipe confirme essa exigência. |

## 5. Singleton GoF

O `ConfiguracaoManager` pode aplicar Singleton GoF para garantir uma única fachada de gerenciamento dentro de um processo do backend. Isso é útil para concentrar cache, política de recarga e acesso ao service, reduzindo a possibilidade de componentes criarem gerenciadores com políticas diferentes.

O Singleton não deve ser confundido com a entidade persistida. A tabela continua sendo a fonte de verdade e deve possuir uma chave estável ou uma regra que impeça múltiplas configurações globais ativas. O Singleton também não deve guardar uma `Session` SQLAlchemy de longa duração; cada operação deve usar a sessão/transação do request.

### Limitações

- Um Singleton Python é único apenas no processo. Workers Uvicorn/Gunicorn, réplicas no Render ou instâncias diferentes terão objetos distintos.
- Cache em memória pode ficar desatualizado após alteração feita em outro processo.
- Reinício do processo elimina o estado em memória.
- Testes podem sofrer com estado global se o ciclo de vida não permitir reset/injeção controlada.

Por isso, a proposta usa o Singleton somente como fachada/cache de processo. PostgreSQL, transações, bloqueio/versão da linha e eventual invalidação distribuída permanecem responsáveis pela consistência entre instâncias. Se a operação for pequena e a consulta ao banco for barata, a equipe pode manter o Singleton sem cache, preservando apenas o ponto central de acesso.

## 6. GRASP aplicável

- **Information Expert:** `ConfiguracaoService` conhece as regras de validação dos parâmetros; `ConfiguracaoRepository` conhece a persistência. A responsabilidade não é atribuída ao router, que não conhece o domínio.
- **Controller:** uma rota administrativa ou um controller de configuração recebe a requisição e delega ao service. Não deve conter validações de negócio extensas.
- **High Cohesion:** o service concentra consulta, validação e atualização de configurações; o repository concentra acesso a dados. Cada classe tem responsabilidade relacionada.
- **Low Coupling:** o router depende do contrato do service, e o service depende do repository, sem acoplar a regra a detalhes de FastAPI ou SQLAlchemy além da fronteira necessária.
- **Protected Variations:** interfaces/contratos de repository e service protegem o domínio contra mudanças de PostgreSQL, cache ou mecanismo de auditoria. A variação entre processo único e múltiplos workers é protegida pela fonte persistente, não pelo Singleton.

Não se atribui Creator ao router nem ao Singleton: a criação da entidade persistida depende do repository/service e a existência de uma instância única não torna o manager responsável por todos os objetos do domínio.

## 7. Integração arquitetural futura

O fluxo proposto é `Router → ConfiguracaoService → ConfiguracaoManager/Repository → PostgreSQL`. O service de créditos semestrais e os futuros serviços de cupom/benefício consultariam o mesmo contrato de configuração, sem ler literais próprios. A autorização deve ser administrativa, com identidade derivada do JWT, e não deve aceitar um perfil ou ator informado pelo navegador.

Uma futura migration deverá criar a tabela e suas restrições. A decisão entre uma linha com colunas tipadas e uma tabela chave/valor deve considerar validação, auditoria, evolução de schema e consultas. Nesta entrega não se escolhe uma implementação física definitiva.

## 8. Regras de negócio e critérios de aceitação

1. Somente o perfil autorizado pela instituição consulta ou altera configurações globais.
2. O crédito semestral deve aceitar somente quantidade positiva e respeitar a política de período e idempotência já existente.
3. O prazo de cupom deve ser positivo e não pode ser reduzido de forma que invalide cupons existentes sem uma política explícita.
4. Limites de benefício e parâmetros de utilização devem ser validados no domínio antes do commit.
5. Uma atualização inválida não altera a configuração persistida.
6. Atualizações concorrentes não podem perder silenciosamente uma alteração; deve haver versão, bloqueio ou outra política acordada.
7. A consulta retorna a versão vigente e, se adotada, metadados de atualização.
8. Cada alteração autorizada deve ser auditável, caso a equipe confirme auditoria como requisito.
9. O mecanismo de instanciação do Singleton não representa estado de negócio e não aparece como estado no diagrama de ciclo de vida.

## 9. Decisões pendentes

Confirmar: administrador institucional ou outro perfil responsável; parâmetros exatos e unidades; validade atual e tratamento de cupons emitidos antes de uma alteração; versionamento/auditoria; atualização imediata ou agendada; e estratégia de sincronização entre instâncias.
