from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.modules.vendas.models.pedido_venda import PedidoVenda
from app.modules.vendas.schemas.venda import StatusVenda, VendaCreate, VendaOut
from app.modules.vendas.services.vendas import (
    cancelar_venda,
    confirmar_venda,
    criar_venda,
)

router = APIRouter(prefix="/vendas", tags=["Vendas"])


def buscar_venda_ou_404(venda_id: int, db: Session) -> PedidoVenda:
    venda = db.query(PedidoVenda).filter(PedidoVenda.id == venda_id).first()
    if not venda:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="Venda não encontrada"
        )
    return venda


@router.post("/", response_model=VendaOut, status_code=status.HTTP_201_CREATED)
def criar_nova_venda(dados: VendaCreate, db: Session = Depends(get_db)):
    venda = criar_venda(db, dados)
    db.commit()
    db.refresh(venda)
    return venda


@router.get("/", response_model=list[VendaOut])
def listar_vendas(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    cliente_id: int | None = None,
    status_venda: StatusVenda | None = Query(None, alias="status"),
    db: Session = Depends(get_db),
):
    query = db.query(PedidoVenda).options(selectinload(PedidoVenda.itens))
    if cliente_id is not None:
        query = query.filter(PedidoVenda.cliente_id == cliente_id)
    if status_venda is not None:
        query = query.filter(PedidoVenda.status == status_venda)
    return query.order_by(PedidoVenda.id.desc()).offset(skip).limit(limit).all()


@router.get("/{venda_id}", response_model=VendaOut)
def obter_venda(venda_id: int, db: Session = Depends(get_db)):
    return buscar_venda_ou_404(venda_id, db)


@router.post("/{venda_id}/confirmar", response_model=VendaOut)
def confirmar(venda_id: int, db: Session = Depends(get_db)):
    venda = buscar_venda_ou_404(venda_id, db)
    confirmar_venda(db, venda)
    db.commit()
    db.refresh(venda)
    return venda


@router.post("/{venda_id}/cancelar", response_model=VendaOut)
def cancelar(venda_id: int, db: Session = Depends(get_db)):
    venda = buscar_venda_ou_404(venda_id, db)
    cancelar_venda(db, venda)
    db.commit()
    db.refresh(venda)
    return venda