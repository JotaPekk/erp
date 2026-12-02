from pydantic import BaseModel, ConfigDict, Field, field_validator


class CategoriaBase(BaseModel):
    nome: str = Field(min_length=2)
    descricao: str | None = None


class CategoriaCreate(CategoriaBase):
    pass


class CategoriaUpdate(BaseModel):
    nome: str | None = Field(default=None, min_length=2)
    descricao: str | None = None
    ativo: bool | None = None

    @field_validator("nome", "ativo")
    @classmethod
    def campo_nao_pode_ser_nulo(cls, valor, info):
        if valor is None:
            raise ValueError(f"O campo {info.field_name} não pode ser nulo")
        return valor


class CategoriaOut(CategoriaBase):
    id: int
    ativo: bool

    model_config = ConfigDict(from_attributes=True)