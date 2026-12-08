from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.database import get_db
from app.modules.cadastros.models.cliente import Cliente
from app.modules.cadastros.schemas.cliente import ClienteCreate, ClienteOut, ClienteUpdate

router = APIRouter(prefix="/clientes", tags=["Clientes"])


def buscar_cliente_ou_404(cliente_id: int, db: Session) -> Cliente:
    cliente = db.query(Cliente).filter(Cliente.id == cliente_id).first()
    if not cliente:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cliente não encontrado",
        )
    return cliente


@router.post("/", response_model=ClienteOut, status_code=status.HTTP_201_CREATED)
def criar_cliente(dados: ClienteCreate, db: Session = Depends(get_db)):
    if db.query(Cliente).filter(Cliente.cpf_cnpj == dados.cpf_cnpj).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="CPF/CNPJ já cadastrado",
        )

    cliente = Cliente(**dados.model_dump())
    db.add(cliente)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="CPF/CNPJ já cadastrado",
        )
    db.refresh(cliente)
    return cliente


@router.get("/", response_model=list[ClienteOut])
def listar_clientes(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    nome: str | None = None,
    db: Session = Depends(get_db),
):
    query = db.query(Cliente).filter(Cliente.ativo.is_(True))
    if nome:
        query = query.filter(Cliente.nome.ilike(f"%{nome}%"))
    return query.order_by(Cliente.nome).offset(skip).limit(limit).all()


@router.get("/{cliente_id}", response_model=ClienteOut)
def obter_cliente(cliente_id: int, db: Session = Depends(get_db)):
    return buscar_cliente_ou_404(cliente_id, db)


@router.patch("/{cliente_id}", response_model=ClienteOut)
def atualizar_cliente(cliente_id: int, dados: ClienteUpdate, db: Session = Depends(get_db)):
    cliente = buscar_cliente_ou_404(cliente_id, db)
    for key, value in dados.model_dump(exclude_unset=True).items():
        setattr(cliente, key, value)
    db.commit()
    db.refresh(cliente)
    return cliente

@router.delete("/{cliente_id}", status_code=status.HTTP_204_NO_CONTENT)
def deletar_cliente(cliente_id: int, db: Session = Depends(get_db)):
    cliente = buscar_cliente_ou_404(cliente_id, db)
    cliente.ativo = False
    db.commit()
    return None