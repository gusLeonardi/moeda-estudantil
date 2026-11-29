from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status

from app.models import Usuario
from app.routers.deps import Db, ensure_self, request_ip, require_cron_token
from app.schemas.admin import AdminProfessorCreateResponse, AdminProfessorResponse
from app.schemas.professor import (
    ProfessorCreate,
    ProfessorProvisionCreate,
    ProfessorResponse,
    ProfessorUpdate,
)
from app.services.auth import request_activation, require_admin, require_role
from app.services.moedas import ProfessorService
from app.services.rate_limit import enforce_auth_limits


router = APIRouter()


@router.get(
    "/professores",
    response_model=list[ProfessorResponse],
)
def listar_professores(
    db: Db,
    actor: Usuario = Depends(require_role("PROFESSOR")),
    busca: str | None = Query(None, max_length=100),
):
    return [ProfessorService(db).get(actor.id)]


@router.get(
    "/professores/{entity_id}",
    response_model=ProfessorResponse,
)
def obter_professor(
    entity_id: int,
    db: Db,
    actor: Usuario = Depends(require_role("PROFESSOR")),
):
    ensure_self(actor, entity_id, "PROFESSOR")
    return ProfessorService(db).get(entity_id)


@router.get("/admin/professores", response_model=list[AdminProfessorResponse])
def listar_professores_admin(
    db: Db,
    _: str = Depends(require_admin),
    busca: str | None = Query(None, max_length=100),
):
    return ProfessorService(db).list_admin(busca)


@router.get("/admin/professores/{entity_id}", response_model=AdminProfessorResponse)
def obter_professor_admin(
    entity_id: int,
    db: Db,
    _: str = Depends(require_admin),
):
    return ProfessorService(db).get_admin(entity_id)


@router.post(
    "/admin/professores",
    status_code=status.HTTP_201_CREATED,
    response_model=AdminProfessorCreateResponse,
)
def provisionar_professor_admin(
    data: ProfessorProvisionCreate,
    db: Db,
    request: Request,
    _: str = Depends(require_admin),
):
    enforce_auth_limits(
        db,
        "admin-professor-provision",
        [("ip", request_ip(request), 20), ("email", str(data.email), 3)],
        60 * 60,
    )
    professor = ProfessorService(db).create_unactivated(data)
    try:
        activation_sent = request_activation(professor.email, db)
    except HTTPException:
        # Mantém a conta provisionada para que o administrador possa reenviar depois.
        activation_sent = False
    admin_professor = AdminProfessorResponse(**professor.model_dump(), conta_ativada=False)
    return {"professor": admin_professor, "activation_sent": activation_sent}


@router.post("/admin/professores/{entity_id}/ativacao", status_code=202)
def reenviar_ativacao_professor_admin(
    entity_id: int,
    db: Db,
    request: Request,
    _: str = Depends(require_admin),
):
    professor = ProfessorService(db).get_admin(entity_id)
    if professor.conta_ativada:
        return {"accepted": False, "delivered": False, "detail": "A conta já foi ativada."}
    enforce_auth_limits(
        db,
        "admin-activation",
        [("ip", request_ip(request), 10), ("email", professor.email, 3)],
        60 * 60,
    )
    try:
        sent = request_activation(professor.email, db)
    except HTTPException:
        sent = False
    return {"accepted": True, "delivered": sent}


@router.put("/admin/professores/{entity_id}", response_model=AdminProfessorResponse)
def atualizar_professor_admin(
    entity_id: int,
    data: ProfessorUpdate,
    db: Db,
    _: str = Depends(require_admin),
):
    return ProfessorService(db).update_admin(entity_id, data)


@router.post(
    "/professores",
    response_model=ProfessorResponse,
    status_code=status.HTTP_201_CREATED,
)
def criar_professor(
    data: ProfessorCreate,
    db: Db,
    _: None = Depends(require_cron_token),
):
    return ProfessorService(db).create(data)


@router.put(
    "/professores/{entity_id}",
    response_model=ProfessorResponse,
)
def atualizar_professor(
    entity_id: int,
    data: ProfessorUpdate,
    db: Db,
    actor: Usuario = Depends(require_role("PROFESSOR")),
):
    ensure_self(actor, entity_id, "PROFESSOR")
    return ProfessorService(db).update(entity_id, data)


@router.delete(
    "/professores/{entity_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def excluir_professor(
    entity_id: int,
    db: Db,
    actor: Usuario = Depends(require_role("PROFESSOR")),
):
    ensure_self(actor, entity_id, "PROFESSOR")
    ProfessorService(db).delete(entity_id)
    return Response(status_code=204)
