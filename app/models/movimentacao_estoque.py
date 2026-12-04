from datetime import datetime, timezone

from sqlalchemy import CheckConstraint, Column, DateTime, ForeignKey, Integer, String
from app.database import Base


class MovimentacaoEstoque(Base):
    __tablename__ = "movimentacoes_estoque"
    __table_args__ = (
        CheckConstraint("saldo_posterior >= 0", name="ck_movimentacoes_saldo_posterior"),
        CheckConstraint(
            "tipo IN ('ENTRADA', 'SAIDA', 'AJUSTE')", name="ck_movimentacoes_tipo"
        ),
    )

    id = Column(Integer, primary_key=True, index=True)
    produto_id = Column(Integer, ForeignKey("produtos.id"), nullable=False, index=True)
    tipo = Column(String(10), nullable=False)
    quantidade = Column(Integer, nullable=False)
    saldo_anterior = Column(Integer, nullable=False)
    saldo_posterior = Column(Integer, nullable=False)
    motivo = Column(String(255))
    origem = Column(String(20), nullable=False, default="MANUAL")
    origem_id = Column(Integer)
    data_movimentacao = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )