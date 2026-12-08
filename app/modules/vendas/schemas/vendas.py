from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, computed_field, field_validator

StatusVenda = Literal["ABERTO", "CONFIRMADO", "CANCELADO"]


class ItemVendaCreate(BaseModel):
    produto_id: int
    quantidade: int = Field(ge=1)


class VendaCreate(BaseModel):
    cliente_id: int | None = None
    observacao: str | None = Field(default=None, max_length=255)
    itens: list[ItemVendaCreate] = Field(min_length=1)

    @field_validator("itens")
    @classmethod
    def sem_produto_repetido(cls, itens):
        ids = [item.produto_id for item in itens]
        if len(ids) != len(set(ids)):
            raise ValueError("O mesmo produto não pode aparecer duas vezes no pedido")
        return itens


class ItemVendaOut(BaseModel):
    id: int
    produto_id: int
    quantidade: int
    preco_unit: Decimal

    @computed_field
    @property
    def subtotal(self) -> Decimal:
        return self.quantidade * self.preco_unit

    model_config = ConfigDict(from_attributes=True)


class VendaOut(BaseModel):
    id: int
    cliente_id: int | None
    status: StatusVenda
    total: Decimal
    observacao: str | None
    data_criacao: datetime
    data_confirmacao: datetime | None
    data_cancelamento: datetime | None
    itens: list[ItemVendaOut]

    model_config = ConfigDict(from_attributes=True)