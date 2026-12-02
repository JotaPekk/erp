from pydantic import BaseModel, ConfigDict, Field, field_validator


class FornecedorBase(BaseModel):
    nome: str = Field(min_length=2)
    email: str | None = None
    telefone: str | None = None
    endereco: str | None = None


class FornecedorCreate(FornecedorBase):
    cnpj: str

    @field_validator("cnpj")
    @classmethod
    def validar_cnpj(cls, v: str) -> str:
        digitos = "".join(c for c in v if c.isdigit())
        if len(digitos) != 14:
            raise ValueError("CNPJ deve ter 14 dígitos")
        return digitos


class FornecedorUpdate(BaseModel):
    nome: str | None = Field(default=None, min_length=2)
    email: str | None = None
    telefone: str | None = None
    endereco: str | None = None
    ativo: bool | None = None
    
    @field_validator("nome","ativo")
    @classmethod
    def campo_nao_pode_ser_nulo(cls, valor, info):
        if valor is None:
            raise ValueError(f"O campo {info.field_name} não pode ser nulo")
        return valor


class FornecedorOut(FornecedorBase):
    id: int
    cnpj: str
    ativo: bool

    model_config = ConfigDict(from_attributes=True)