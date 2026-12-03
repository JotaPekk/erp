from pydantic import BaseModel, ConfigDict, Field, field_validator


class ClienteBase(BaseModel):
    nome: str = Field(min_length=2)
    email: str | None = None
    telefone: str | None = None
    endereco: str | None = None


class ClienteCreate(ClienteBase):
    cpf_cnpj: str

    @field_validator("cpf_cnpj")
    @classmethod
    def validar_cpf_cnpj(cls, v: str) -> str:
        digitos = "".join(c for c in v if c.isdigit())
        if len(digitos) not in (11, 14):
            raise ValueError("CPF deve ter 11 dígitos ou CNPJ deve ter 14 dígitos")
        return digitos


class ClienteUpdate(BaseModel):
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


class ClienteOut(ClienteBase):
    id: int
    cpf_cnpj: str
    ativo: bool

    model_config = ConfigDict(from_attributes=True)