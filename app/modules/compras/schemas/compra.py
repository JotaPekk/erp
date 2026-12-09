from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, computed_field, field_validator

StatusCompra = Literal["ABERTO", "RECEBIDO", "CANCELADO"]


class ItemCompraCreate(BaseModel):
    produto_id: int
    quantidade: int = Field(ge=1)
    preco_unit: Decimal = Field(ge=0, max_digits=10, decimal_places=2)


class CompraCreate(BaseModel):
    fornecedor_id: int 
    observacao: str | None = Field(max_length=255, default=None)
    itens: list[ItemCompraCreate] = Field(min_length=1)

    @field_validator("itens")
    @classmethod
    def sem_produto_repetido(cls, itens):
        ids = [item.produto_id for item in itens]
        if len(ids) != len(set(ids)):
            raise ValueError("O mesmo produto não pode aparecer duas vezes no pedido")
        return itens


class ItemCompraOut(BaseModel):
    id: int
    produto_id: int
    quantidade: int
    preco_unit: Decimal

    @computed_field
    @property
    def subtotal(self) -> Decimal:
        return self.quantidade * self.preco_unit

    model_config = ConfigDict(from_attributes=True)


class CompraOut(BaseModel):
    id: int
    fornecedor_id: int
    status: StatusCompra
    total: Decimal
    observacao: str | None
    data_criacao: datetime
    data_recebimento: datetime | None
    data_cancelamento: datetime | None
    itens: list[ItemCompraOut]

    model_config = ConfigDict(from_attributes=True)