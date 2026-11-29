from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from app.models import ResgateVantagem, TransferenciaMoedas
from app.schemas.professor import ExtratoAlunoResponse, MovimentoAlunoResponse


@dataclass(frozen=True)
class _ItemMovimentoOrdenavel:
    data: datetime
    prioridade: int
    registro_id: int
    movimento: MovimentoAlunoResponse

    @property
    def chave_ordenacao(self) -> tuple[datetime, int, int]:
        return (self.data, self.prioridade, self.registro_id)


class MontadorExtratoAluno:
    PRIORIDADE_RECEBIMENTO = 0
    PRIORIDADE_RESGATE = 1

    def montar(
        self,
        *,
        aluno_id: int,
        saldo: Decimal,
        transferencias: Sequence[TransferenciaMoedas],
        resgates: Sequence[ResgateVantagem],
    ) -> ExtratoAlunoResponse:
        itens: list[_ItemMovimentoOrdenavel] = [
            _ItemMovimentoOrdenavel(
                data=item.criado_em,
                prioridade=self.PRIORIDADE_RECEBIMENTO,
                registro_id=item.id,
                movimento=MovimentoAlunoResponse(
                    tipo="RECEBIMENTO",
                    data=item.criado_em,
                    quantidade=item.quantidade,
                    descricao=item.justificativa,
                    professor_nome=item.professor.usuario.nome,
                ),
            )
            for item in transferencias
        ]

        itens.extend(
            _ItemMovimentoOrdenavel(
                data=item.criado_em,
                prioridade=self.PRIORIDADE_RESGATE,
                registro_id=item.id,
                movimento=MovimentoAlunoResponse(
                    tipo="RESGATE",
                    data=item.criado_em,
                    quantidade=item.custo,
                    descricao=f"Resgate: {item.vantagem.nome}",
                    vantagem_nome=item.vantagem.nome,
                    codigo_cupom=item.codigo_cupom,
                    utilizado_em=item.utilizado_em,
                ),
            )
            for item in resgates
        )

        # Em empates de timestamp, resgates precedem recebimentos após ordenação decrescente.
        itens.sort(key=lambda entry: entry.chave_ordenacao, reverse=True)

        return ExtratoAlunoResponse(
            aluno_id=aluno_id,
            saldo=saldo,
            movimentos=[entry.movimento for entry in itens],
        )
