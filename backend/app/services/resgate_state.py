class ResgateStateError(ValueError):
    pass


class ResgateState:
    def confirmar(self, context):
        raise ResgateStateError("Este resgate não pode ser confirmado no estado atual")
    def cancelar(self, context):
        raise ResgateStateError("Este resgate não pode ser cancelado no estado atual")
    def expirar(self, context):
        raise ResgateStateError("Este resgate não pode ser expirado no estado atual")


class AguardandoUtilizacaoState(ResgateState):
    def confirmar(self, context): context.estado = "CONFIRMADO"
    def cancelar(self, context): context.estado = "CANCELADO"
    def expirar(self, context): context.estado = "EXPIRADO"


class SolicitadoState(AguardandoUtilizacaoState):
    """Pedido validado; the normal creation flow immediately advances it."""


class TerminalState(ResgateState):
    pass


class ConfirmadoState(TerminalState): pass
class CanceladoState(TerminalState): pass
class ExpiradoState(TerminalState): pass


def state_for(value: str) -> ResgateState:
    return {
        "SOLICITADO": SolicitadoState,
        "AGUARDANDO_UTILIZACAO": AguardandoUtilizacaoState,
        "CONFIRMADO": ConfirmadoState,
        "CANCELADO": CanceladoState,
        "EXPIRADO": ExpiradoState,
    }[value]()


class ResgateContext:
    def __init__(self, entity):
        self.entity = entity
        self.estado = entity.estado
        self._state = state_for(entity.estado)

    def confirmar(self): self._state.confirmar(self)
    def cancelar(self): self._state.cancelar(self)
    def expirar(self): self._state.expirar(self)

    def persist(self):
        self.entity.estado = self.estado
