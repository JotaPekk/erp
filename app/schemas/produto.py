from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ProdutoBase(BaseModel):
    nome: str = Field(min_length=2)
    descricao: str | None = None
    preco_custo: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    preco_venda: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    estoque_minimo: int = Field(default=0, ge=0)
    categoria_id: int
    fornecedor_id: int | None = None


class ProdutoCreate(ProdutoBase):
    sku: str = Field(max_length=50)

    @field_validator("sku")
    @classmethod
    def validar_sku(cls, v: str) -> str:
        v = v.strip().upper()
        if not v:
            raise ValueError("SKU não pode ser vazio")
        return v


class ProdutoUpdate(BaseModel):
    nome: str | None = Field(default=None, min_length=2)
    descricao: str | None = None
    preco_custo: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    preco_venda: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    estoque_minimo: int | None = Field(default=None, ge=0)
    categoria_id: int | None = None
    fornecedor_id: int | None = None
    ativo: bool | None = None

    @field_validator("nome", "preco_custo", "preco_venda", "estoque_minimo", "categoria_id", "ativo")
    @classmethod
    def campo_nao_pode_ser_nulo(cls, valor, info):
        if valor is None:
            raise ValueError(f"O campo {info.field_name} não pode ser nulo")
        return valor


class ProdutoOut(ProdutoBase):
    id: int
    sku: str
    estoque_atual: int
    ativo: bool

    model_config = ConfigDict(from_attributes=True)