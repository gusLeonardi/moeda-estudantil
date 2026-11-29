from fastapi import APIRouter, BackgroundTasks, Depends, status

from app.models import Usuario
from app.routers.deps import Db, ensure_self, require_cron_token
from app.schemas.professor import (
    ExtratoAlunoResponse,
    ExtratoProfessorResponse,
    TransferenciaCreate,
    TransferenciaResponse,
)
from app.services.auth import require_role
from app.services.creditos import CreditoSemestralService
from app.services.moedas import MoedasService
from app.services.notificacoes import NotificadorEmailSMTP


router = APIRouter()


@router.post(
    "/moedas/transferencias",
    response_model=TransferenciaResponse,
    status_code=status.HTTP_201_CREATED,
)
def transferir_moedas(
    data: TransferenciaCreate,
    db: Db,
    background_tasks: BackgroundTasks,
    actor: Usuario = Depends(require_role("PROFESSOR")),
):
    data.professor_id = actor.id
    notificador = NotificadorEmailSMTP(despachante=background_tasks.add_task)
    return MoedasService(db, notificador=notificador).transferir(data)


@router.get(
    "/professores/{professor_id}/extrato",
    response_model=ExtratoProfessorResponse,
)
def extrato_professor(
    professor_id: int,
    db: Db,
    actor: Usuario = Depends(require_role("PROFESSOR")),
):
    ensure_self(actor, professor_id, "PROFESSOR")
    return MoedasService(db).extrato_professor(actor.id)


@router.get(
    "/alunos/{aluno_id}/extrato",
    response_model=ExtratoAlunoResponse,
)
def extrato_aluno(
    aluno_id: int,
    db: Db,
    actor: Usuario = Depends(require_role("ALUNO")),
):
    ensure_self(actor, aluno_id, "ALUNO")
    return MoedasService(db).extrato_aluno(actor.id)


@router.post("/moedas/creditos-semestrais")
def executar_creditos_semestrais(
    db: Db,
    _: None = Depends(require_cron_token),
):
    return CreditoSemestralService(db).executar()


@router.get("/professores/{professor_id}/creditos-semestrais")
def historico_creditos_semestrais(
    professor_id: int,
    db: Db,
    actor: Usuario = Depends(require_role("PROFESSOR")),
):
    ensure_self(actor, professor_id, "PROFESSOR")
    return CreditoSemestralService(db).historico(professor_id)
