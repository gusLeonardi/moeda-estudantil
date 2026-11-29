from fastapi import APIRouter, BackgroundTasks, Depends, Query, Response, status

from app.models import Usuario
from app.routers.deps import Db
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
from app.services.auth import require_role
from app.services.notificacoes import NotificadorEmailSMTP
from app.services.vantagens import CupomService, ResgateService, VantagemService


router = APIRouter()


@router.get("/vantagens/catalogo", response_model=list[VantagemResponse])
def listar_catalogo_vantagens(
    db: Db,
    actor: Usuario = Depends(require_role("ALUNO")),
):
    return VantagemService(db).list(apenas_ativas=True)


@router.get("/vantagens/minhas", response_model=list[VantagemResponse])
def listar_minhas_vantagens(
    db: Db,
    actor: Usuario = Depends(require_role("EMPRESA")),
):
    return VantagemService(db).list(empresa_id=actor.id)


@router.get(
    "/vantagens",
    response_model=list[VantagemResponse],
)
def listar_vantagens(
    db: Db,
    actor: Usuario = Depends(require_role("ALUNO", "EMPRESA")),
    apenas_ativas: bool = Query(False),
    empresa_id: int | None = Query(None, gt=0),
):
    service = VantagemService(db)
    if actor.tipo == "ALUNO":
        return service.list(apenas_ativas=True)
    # empresa_id da query é ignorado deliberadamente; a titularidade vem do JWT.
    return service.list(apenas_ativas=apenas_ativas, empresa_id=actor.id)


@router.get(
    "/vantagens/{entity_id}",
    response_model=VantagemResponse,
)
def obter_vantagem(
    entity_id: int,
    db: Db,
    actor: Usuario = Depends(require_role("ALUNO", "EMPRESA")),
):
    service = VantagemService(db)
    if actor.tipo == "EMPRESA":
        return service.get_for_company(entity_id, actor.id)
    return service.get_for_catalog(entity_id)


@router.post(
    "/vantagens",
    response_model=VantagemResponse,
    status_code=status.HTTP_201_CREATED,
)
def criar_vantagem(
    data: VantagemCreate,
    db: Db,
    actor: Usuario = Depends(require_role("EMPRESA")),
):
    return VantagemService(db).create(data, actor.id)


@router.put(
    "/vantagens/{entity_id}",
    response_model=VantagemResponse,
)
def atualizar_vantagem(
    entity_id: int,
    data: VantagemUpdate,
    db: Db,
    actor: Usuario = Depends(require_role("EMPRESA")),
):
    return VantagemService(db).update(entity_id, data, actor.id)


@router.post(
    "/vantagens/{entity_id}/desativar",
    response_model=VantagemResponse,
)
def desativar_vantagem(
    entity_id: int,
    db: Db,
    actor: Usuario = Depends(require_role("EMPRESA")),
):
    return VantagemService(db).desativar(entity_id, actor.id)


@router.post("/vantagens/{entity_id}/ativar", response_model=VantagemResponse)
def ativar_vantagem(
    entity_id: int,
    db: Db,
    actor: Usuario = Depends(require_role("EMPRESA")),
):
    return VantagemService(db).ativar(entity_id, actor.id)


@router.delete("/vantagens/{entity_id}", status_code=status.HTTP_204_NO_CONTENT)
def excluir_vantagem(
    entity_id: int,
    db: Db,
    actor: Usuario = Depends(require_role("EMPRESA")),
):
    VantagemService(db).delete(entity_id, actor.id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/resgates",
    response_model=ResgateResponse,
    status_code=status.HTTP_201_CREATED,
)
def resgatar_vantagem(
    data: ResgateCreate,
    db: Db,
    background_tasks: BackgroundTasks,
    actor: Usuario = Depends(require_role("ALUNO")),
):
    data.aluno_id = actor.id
    notificador = NotificadorEmailSMTP(despachante=background_tasks.add_task)
    return ResgateService(db, notificador=notificador).create(data)


@router.post(
    "/cupons/consultar",
    response_model=CupomConferenciaResponse,
)
def consultar_cupom(
    data: CupomConferenciaCreate,
    db: Db,
    actor: Usuario = Depends(require_role("EMPRESA")),
):
    return CupomService(db).consultar(data, actor.id)


@router.post(
    "/cupons/validar",
    response_model=CupomValidacaoResponse,
)
def validar_cupom(
    data: CupomConferenciaCreate,
    db: Db,
    actor: Usuario = Depends(require_role("EMPRESA")),
):
    return CupomService(db).validar(data, actor.id)
