from sqlalchemy.orm import Session

from src.models.maquina_model import Maquina

ID_MAQUINA = 1


class MaquinaRepository:
    def __init__(self, db: Session):
        self.db = db

    def obter(self) -> Maquina:
        maquina = self.db.get(Maquina, ID_MAQUINA)
        if maquina is None:
            raise RuntimeError("Máquina não inicializada. Execute o init_db.")
        return maquina
