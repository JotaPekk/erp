from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.modules.compras.models.pedido_compra import PedidoCompra
from app.modules.compras.schemas.compra import CompraCreate, CompraOut, StatusCompra
from app.modules.compras.services.compras import (
    cancelar_compra,
    criar_compra,
    receber_compra,
)

router = APIRouter(prefix="/compras", tags=["Compras"])


def buscar_compra_ou_404(compra_id: int, db: Session) -> PedidoCompra:
    compra = db.query(PedidoCompra).filter(PedidoCompra.id == compra_id).first()
    if not compra:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="Compra não encontrada"
        )
    return compra


@router.post("/", response_model=CompraOut, status_code=status.HTTP_201_CREATED)
def criar_nova_compra(dados: CompraCreate, db: Session = Depends(get_db)):
    compra = criar_compra(db, dados)
    db.commit()
    db.refresh(compra)
    return compra


@router.get("/", response_model=list[CompraOut])
def listar_compras(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    fornecedor_id: int | None = None,
    status_compra: StatusCompra | None = Query(None, alias="status"),
    db: Session = Depends(get_db),
):
    query = db.query(PedidoCompra).options(selectinload(PedidoCompra.itens))
    if fornecedor_id is not None:
        query = query.filter(PedidoCompra.fornecedor_id == fornecedor_id)
    if status_compra is not None:
        query = query.filter(PedidoCompra.status == status_compra)
    return query.order_by(PedidoCompra.id.desc()).offset(skip).limit(limit).all()


@router.get("/{compra_id}", response_model=CompraOut)
def obter_compra(compra_id: int, db: Session = Depends(get_db)):
    return buscar_compra_ou_404(compra_id, db)


@router.post("/{compra_id}/receber", response_model=CompraOut)
def receber(compra_id: int, db: Session = Depends(get_db)):
    compra = buscar_compra_ou_404(compra_id, db)
    receber_compra(db, compra)
    db.commit()
    db.refresh(compra)
    return compra


@router.post("/{compra_id}/cancelar", response_model=CompraOut)
def cancelar(compra_id: int, db: Session = Depends(get_db)):
    compra = buscar_compra_ou_404(compra_id, db)
    cancelar_compra(db, compra)
    db.commit()
    db.refresh(compra)
    return compra