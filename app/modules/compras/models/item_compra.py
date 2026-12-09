from sqlalchemy import CheckConstraint, Column, ForeignKey, Integer, Numeric, UniqueConstraint
from sqlalchemy.orm import relationship

from app.database import Base


class ItemCompra(Base):
    __tablename__ = "itens_compra"
    __table_args__ = (
        UniqueConstraint("pedido_id", "produto_id", name="uq_itens_compra_pedido_produto"),
        CheckConstraint("quantidade >= 1", name="ck_itens_compra_quantidade"),
        CheckConstraint("preco_unit >= 0", name="ck_itens_compra_preco_unit"),
    )

    id = Column(Integer, primary_key=True, index=True)
    pedido_id = Column(Integer, ForeignKey("pedidos_compra.id"), nullable=False, index=True)
    produto_id = Column(Integer, ForeignKey("produtos.id"), nullable=False)
    quantidade = Column(Integer, nullable=False)
    preco_unit = Column(Numeric(10, 2), nullable=False)

    pedido = relationship("PedidoCompra", back_populates="itens")