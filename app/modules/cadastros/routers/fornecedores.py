from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.database import get_db
from app.modules.cadastros.models.fornecedor import Fornecedor
from app.modules.cadastros.schemas.fornecedor import FornecedorCreate, FornecedorOut, FornecedorUpdate
from app.modules.cadastros.services.integridade import garantir_fornecedor_sem_produtos_ativos

router = APIRouter(prefix="/fornecedores", tags=["Fornecedores"])


def buscar_fornecedor_ou_404(fornecedor_id: int, db: Session) -> Fornecedor:
    fornecedor = db.query(Fornecedor).filter(Fornecedor.id == fornecedor_id).first()
    if not fornecedor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Fornecedor não encontrado",
        )
    return fornecedor


@router.post("/", response_model=FornecedorOut, status_code=status.HTTP_201_CREATED)
def criar_fornecedor(dados: FornecedorCreate, db: Session = Depends(get_db)):
    if db.query(Fornecedor).filter(Fornecedor.cnpj == dados.cnpj).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="CNPJ já cadastrado",)

    fornecedor = Fornecedor(**dados.model_dump())
    db.add(fornecedor)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="CNPJ já cadastrado",
            )
    db.refresh(fornecedor)
    return fornecedor


@router.get("/", response_model=list[FornecedorOut])
def listar_fornecedores(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    nome: str | None = None,
    db: Session = Depends(get_db),
):
    query = db.query(Fornecedor).filter(Fornecedor.ativo.is_(True))
    if nome:
        query = query.filter(Fornecedor.nome.ilike(f"%{nome}%"))
    return query.order_by(Fornecedor.nome).offset(skip).limit(limit).all()


@router.get("/{fornecedor_id}", response_model=FornecedorOut)
def obter_fornecedor(fornecedor_id: int, db: Session = Depends(get_db)):
    fornecedor = buscar_fornecedor_ou_404(fornecedor_id, db)
    return fornecedor


@router.patch("/{fornecedor_id}", response_model=FornecedorOut)
def atualizar_fornecedor(fornecedor_id: int, dados: FornecedorUpdate, db: Session = Depends(get_db)):
    fornecedor = buscar_fornecedor_ou_404(fornecedor_id, db)
    if dados.ativo is False:
        garantir_fornecedor_sem_produtos_ativos(db, fornecedor.id)
    for key, value in dados.model_dump(exclude_unset=True).items():
        setattr(fornecedor, key, value)
    db.commit()
    db.refresh(fornecedor)
    return fornecedor


@router.delete("/{fornecedor_id}", status_code=status.HTTP_204_NO_CONTENT)
def deletar_fornecedor(fornecedor_id: int, db: Session = Depends(get_db)):
    fornecedor = buscar_fornecedor_ou_404(fornecedor_id, db)
    garantir_fornecedor_sem_produtos_ativos(db, fornecedor.id)
    fornecedor.ativo = False
    db.commit()
    return None