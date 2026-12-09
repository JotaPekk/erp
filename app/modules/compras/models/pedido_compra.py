from datetime import datetime, timezone

from sqlalchemy import CheckConstraint, Column, DateTime, ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import relationship

from app.database import Base


class PedidoCompra(Base):
    __tablename__ = "pedidos_compra"
    __table_args__ = (
        CheckConstraint(
            "status IN ('ABERTO', 'RECEBIDO', 'CANCELADO')",
            name="ck_pedidos_compra_status",
        ),
        CheckConstraint("total >= 0", name="ck_pedidos_compra_total"),
    )

    id = Column(Integer, primary_key=True, index=True)
    fornecedor_id = Column(Integer, ForeignKey("fornecedores.id"), nullable=False, index=True)
    status = Column(String(12), nullable=False, default="ABERTO")
    total = Column(Numeric(10, 2), nullable=False, default=0)
    observacao = Column(String(255))
    data_criacao = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    data_recebimento = Column(DateTime(timezone=True))
    data_cancelamento = Column(DateTime(timezone=True))

    itens = relationship(
        "ItemCompra", back_populates="pedido", cascade="all, delete-orphan"
    )