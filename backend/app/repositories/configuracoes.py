from sqlalchemy import select, update
from sqlalchemy.orm import Session
from app.models import ConfiguracaoSistema


class ConfiguracaoRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self) -> ConfiguracaoSistema | None:
        return self.db.scalar(select(ConfiguracaoSistema).where(ConfiguracaoSistema.id == 1))

    def update(self, values: dict) -> ConfiguracaoSistema:
        item = self.get()
        if item is None:
            item = ConfiguracaoSistema(id=1, credito_semestral=1000, validade_cupom_dias=30, limite_beneficio_percentual=100, versao=1)
            self.db.add(item)
        for key, value in values.items():
            setattr(item, key, value)
        item.versao += 1
        self.db.flush()
        return item
