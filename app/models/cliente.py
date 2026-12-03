from sqlalchemy import Boolean, Column, Integer, String
from app.database import Base


class Cliente(Base):
    __tablename__ = "clientes"

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String, index=True, nullable=False)
    cpf_cnpj = Column(String(14), unique=True, index=True, nullable=False)
    email = Column(String)
    telefone = Column(String)
    endereco = Column(String)
    ativo = Column(Boolean, default=True, nullable=False)