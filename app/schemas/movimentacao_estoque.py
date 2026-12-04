from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

TipoMovimentacao = Literal["ENTRADA", "SAIDA", "AJUSTE"]


class MovimentacaoCreate(BaseModel):
    produto_id: int
    tipo: TipoMovimentacao
    quantidade: int = Field(ge=0)
    motivo: str | None = Field(default=None, max_length=255)

    @model_validator(mode="after")
    def validar_regras(self):
        if self.tipo != "AJUSTE" and self.quantidade < 1:
            raise ValueError("A quantidade deve ser maior que zero para ENTRADA e SAIDA")
        if self.tipo == "AJUSTE" and not (self.motivo and self.motivo.strip()):
            raise ValueError("O motivo é obrigatório para movimentações do tipo AJUSTE")
        return self


class MovimentacaoOut(BaseModel):
    id: int
    produto_id: int
    tipo: TipoMovimentacao
    quantidade: int
    saldo_anterior: int
    saldo_posterior: int
    motivo: str | None = None
    origem: str
    origem_id: int | None = None
    data_movimentacao: datetime

    model_config = ConfigDict(from_attributes=True)