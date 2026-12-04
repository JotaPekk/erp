from sqlalchemy import Boolean, Column, Integer, String
from app.database import Base


class Categoria(Base):
    __tablename__ = "categorias"

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(100), unique=True, index=True, nullable=False)
    descricao = Column(String(255))
    ativo = Column(Boolean, default=True, nullable=False)