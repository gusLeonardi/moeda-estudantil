
from decimal import Decimal
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import BackgroundTasks
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Vantagem
from app.repositories.moedas import MoedasRepository
from app.repositories.vantagens import VantagemRepository
from app.schemas.vantagem import (
    CupomConferenciaCreate,
    CupomConferenciaResponse,
    CupomValidacaoResponse,
    ResgateCreate,
    ResgateResponse,
    VantagemCreate,
    VantagemResponse,
    VantagemUpdate,
)

from .email_service import notificar_resgate
from .errors import ConflictError, NotFoundError
from .configuracoes import ConfiguracaoManager
from .resgate_state import ResgateContext, ResgateStateError


def vantagem_response(item: Vantagem) -> VantagemResponse:
    return VantagemResponse(
        id=item.id,
        empresa_id=item.empresa_id,
        empresa_nome=item.empresa.usuario.nome,
        nome=item.nome,
        descricao=item.descricao,
        custo=Decimal(item.custo).quantize(Decimal("0.01")),
        imagem_url=item.imagem_url,
        ativa=item.ativa,
    )


def resgate_response(item) -> ResgateResponse:
    return ResgateResponse(
        id=item.id,
        aluno_id=item.aluno_id,
        vantagem_id=item.vantagem_id,
        vantagem_nome=item.vantagem.nome,
        empresa_id=item.empresa_id,
        empresa_nome=item.empresa.usuario.nome,
        custo=Decimal(item.custo).quantize(Decimal("0.01")),
        codigo_cupom=item.codigo_cupom,
        criado_em=item.criado_em,
        utilizado_em=item.utilizado_em,
        estado=item.estado,
        expira_em=item.expira_em,
    )


def cupom_response(item) -> CupomConferenciaResponse:
    return CupomConferenciaResponse(
        id=item.id,
        codigo_cupom=item.codigo_cupom,
        empresa_id=item.empresa_id,
        aluno_id=item.aluno_id,
        vantagem_id=item.vantagem_id,
        vantagem_nome=item.vantagem.nome,
        custo=Decimal(item.custo).quantize(Decimal("0.01")),
        criado_em=item.criado_em,
        utilizado_em=item.utilizado_em,
        utilizado=item.utilizado_em is not None,
        estado=item.estado,
        expira_em=item.expira_em,
    )


class VantagemService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = VantagemRepository(db)

    def list(
        self,
        apenas_ativas: bool = False,
        empresa_id: int | None = None,
    ) -> list[VantagemResponse]:
        return [
            vantagem_response(item)
            for item in self.repo.list(
                apenas_ativas,
                empresa_id,
            )
        ]

    def get(self, entity_id: int) -> VantagemResponse:
        item = self.repo.get(entity_id)

        if not item:
            raise NotFoundError("Vantagem não encontrada")

        return vantagem_response(item)

    def get_for_company(self, entity_id: int, empresa_id: int) -> VantagemResponse:
        item = self.repo.get_owned(entity_id, empresa_id)
        if not item:
            raise NotFoundError("Vantagem não encontrada")
        return vantagem_response(item)

    def get_for_catalog(self, entity_id: int) -> VantagemResponse:
        item = self.repo.get_active(entity_id)
        if not item:
            raise NotFoundError("Vantagem não encontrada")
        return vantagem_response(item)

    def create(self, data: VantagemCreate, empresa_id: int) -> VantagemResponse:
        if not self.repo.empresa_exists(empresa_id):
            raise NotFoundError(
                "Empresa parceira não encontrada"
            )

        item = Vantagem(
            empresa_id=empresa_id,
            nome=data.nome.strip(),
            descricao=data.descricao.strip(),
            custo=Decimal(data.custo),
            imagem_url=(
                data.imagem_url.strip()
                if data.imagem_url
                else None
            ),
            ativa=data.ativa,
        )

        self.repo.add(item)
        self._commit()

        return self.get(item.id)

    def update(
        self,
        entity_id: int,
        data: VantagemUpdate,
        empresa_id: int,
    ) -> VantagemResponse:
        item = self.repo.get_owned(entity_id, empresa_id)

        if not item:
            raise NotFoundError("Vantagem não encontrada")

        item.nome = data.nome.strip()
        item.descricao = data.descricao.strip()
        item.custo = Decimal(data.custo)

        item.imagem_url = (
            data.imagem_url.strip()
            if data.imagem_url
            else None
        )

        item.ativa = data.ativa

        self._commit()

        return self.get_for_company(entity_id, empresa_id)

    def ativar(self, entity_id: int, empresa_id: int) -> VantagemResponse:
        return self._set_status(entity_id, empresa_id, True)

    def desativar(self, entity_id: int, empresa_id: int) -> VantagemResponse:
        return self._set_status(entity_id, empresa_id, False)

    def _set_status(self, entity_id: int, empresa_id: int, active: bool) -> VantagemResponse:
        item = self.repo.get_owned(entity_id, empresa_id)

        if not item:
            raise NotFoundError("Vantagem não encontrada")

        item.ativa = active
        self._commit()

        return self.get_for_company(entity_id, empresa_id)

    def delete(self, entity_id: int, empresa_id: int) -> None:
        item = self.repo.get_owned(entity_id, empresa_id)
        if not item:
            raise NotFoundError("Vantagem não encontrada")
        if self.repo.has_resgates(entity_id):
            raise ConflictError("Vantagens com resgates não podem ser excluídas; desative-a para preservar o histórico.")
        self.db.delete(item)
        self._commit()

    def _commit(self) -> None:
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise ConflictError(
                "Não foi possível salvar a vantagem"
            ) from exc


class ResgateService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = VantagemRepository(db)
        self.moedas = MoedasRepository(db)

    def create(
        self,
        data: ResgateCreate,
        background_tasks: BackgroundTasks | None = None,
    ) -> ResgateResponse:
        existing = self.repo.resgate_by_key(
            data.idempotency_key
        )

        if existing:
            if (
                existing.aluno_id != data.aluno_id
                or existing.vantagem_id != data.vantagem_id
            ):
                raise ConflictError(
                    "Chave de idempotência já utilizada em outro pedido"
                )

            return resgate_response(existing)

        aluno = self.moedas.get_aluno_user(data.aluno_id)

        if not aluno:
            raise NotFoundError("Aluno não encontrado")

        vantagem = self.repo.get(data.vantagem_id)

        if not vantagem:
            raise NotFoundError("Vantagem não encontrada")

        if not vantagem.ativa:
            raise ConflictError("Vantagem inativa")

        codigo = uuid4().hex[:12].upper()
        validade = ConfiguracaoManager().get(self.db).validade_cupom_dias

        try:
            item = self.repo.resgatar(
                data.aluno_id,
                vantagem,
                data.idempotency_key,
                codigo,
                validade,
            )

            if item is None:
                self.db.rollback()
                raise ConflictError("Saldo insuficiente")

            item_id = item.id
            self.db.commit()

        except IntegrityError as exc:
            self.db.rollback()

            existing = self.repo.resgate_by_key(
                data.idempotency_key
            )

            if existing:
                if (
                    existing.aluno_id != data.aluno_id
                    or existing.vantagem_id != data.vantagem_id
                ):
                    raise ConflictError(
                        "Chave de idempotência já utilizada em outro pedido"
                    )

                return resgate_response(existing)

            raise ConflictError(
                "Não foi possível concluir o resgate"
            ) from exc

        persisted = self.repo.get_resgate(item_id)
        resposta = resgate_response(persisted)

        # Envia o mesmo cupom ao aluno e à empresa.
        # O resgate já está confirmado no banco.
        notificacao = dict(
            email_aluno=persisted.aluno.usuario.email,
            nome_aluno=persisted.aluno.usuario.nome,
            email_empresa=persisted.empresa.usuario.email,
            nome_empresa=persisted.empresa.usuario.nome,
            nome_vantagem=persisted.vantagem.nome,
            codigo_cupom=persisted.codigo_cupom,
            custo=Decimal(persisted.custo),
        )
        if background_tasks is None:
            notificar_resgate(**notificacao)
        else:
            background_tasks.add_task(notificar_resgate, **notificacao)

        return resposta


class CupomService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = VantagemRepository(db)

    def consultar(
        self,
        data: CupomConferenciaCreate,
        empresa_id: int,
    ) -> CupomConferenciaResponse:
        item = self.repo.get_cupom(
            data.codigo_cupom,
            empresa_id,
        )

        if not item:
            raise NotFoundError(
                "Cupom não encontrado para esta empresa"
            )

        return cupom_response(item)

    def validar(
        self,
        data: CupomConferenciaCreate,
        empresa_id: int,
    ) -> CupomValidacaoResponse:
        item = self.repo.get_cupom(
            data.codigo_cupom,
            empresa_id,
        )

        if not item:
            raise NotFoundError(
                "Cupom não encontrado para esta empresa"
            )

        if item.utilizado_em is not None:
            raise ConflictError(
                "Este cupom já foi utilizado"
            )

        if not item.estado and item.utilizado_em is None:
            item.estado = "AGUARDANDO_UTILIZACAO"
        try:
            context = ResgateContext(item)
            context.confirmar()
            resgate_id = self.repo.marcar_cupom_utilizado(
                data.codigo_cupom,
                empresa_id,
            )

            if resgate_id is None:
                self.db.rollback()
                raise ConflictError(
                    "Este cupom já foi utilizado"
                )

            item.confirmado_em = datetime.now(timezone.utc)
            context.persist()
            self.db.commit()

        except ResgateStateError as exc:
            self.db.rollback()
            raise ConflictError(str(exc)) from exc
        except Exception:
            self.db.rollback()
            raise

        persisted = self.repo.get_resgate(resgate_id)

        if persisted is None:
            raise NotFoundError(
                "Cupom não encontrado após a validação"
            )

        resultado = cupom_response(persisted)

        return CupomValidacaoResponse(
            **resultado.model_dump(),
            mensagem="Cupom validado e utilizado com sucesso",
        )


class ResgateLifecycleService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = VantagemRepository(db)

    def cancelar(self, resgate_id: int, aluno_id: int):
        item = self.repo.get_resgate(resgate_id)
        if not item or item.aluno_id != aluno_id:
            raise NotFoundError("Resgate não encontrado")
        if item.utilizado_em is not None:
            raise ConflictError("Cupons já utilizados não podem ser cancelados")
        if not item.estado and item.utilizado_em is None:
            item.estado = "AGUARDANDO_UTILIZACAO"
        try:
            context = ResgateContext(item)
            context.cancelar()
            context.persist()
            self.repo.cancelar_e_estornar(item)
            self.db.commit()
        except ResgateStateError as exc:
            self.db.rollback()
            raise ConflictError(str(exc)) from exc
        return resgate_response(self.repo.get_resgate(resgate_id))

    def expirar_pendentes(self) -> dict:
        expirados = 0
        for item in self.repo.list_expiraveis(datetime.now(timezone.utc)):
            try:
                context = ResgateContext(item)
                context.expirar()
                context.persist()
                self.repo.cancelar_e_estornar(item)
                expirados += 1
            except ResgateStateError:
                continue
        self.db.commit()
        return {"expirados": expirados}
