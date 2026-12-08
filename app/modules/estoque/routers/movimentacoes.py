from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.modules.estoque.models.movimentacao_estoque import MovimentacaoEstoque
from app.modules.cadastros.models.produto import Produto
from app.modules.estoque.schemas.movimentacao_estoque import (
    MovimentacaoCreate,
    MovimentacaoOut,
    TipoMovimentacao,
)
from app.modules.estoque.services.estoque import registrar_movimentacao

router = APIRouter(prefix="/movimentacoes", tags=["Movimentações"])


def buscar_movimentacao_ou_404(movimentacao_id: int, db: Session) -> MovimentacaoEstoque:
    movimentacao = (
        db.query(MovimentacaoEstoque)
        .filter(MovimentacaoEstoque.id == movimentacao_id)
        .first()
    )
    if not movimentacao:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Movimentação não encontrada",
        )
    return movimentacao


@router.post("/", response_model=MovimentacaoOut, status_code=status.HTTP_201_CREATED)
def criar_movimentacao(dados: MovimentacaoCreate, db: Session = Depends(get_db)):
    produto = db.query(Produto).filter(Produto.id == dados.produto_id).first()
    if not produto or not produto.ativo:
        raise HTTPException(
            status_code=422,
            detail="Produto não encontrado ou inativo",
        )

    movimentacao = registrar_movimentacao(
        db=db,
        produto=produto,
        tipo=dados.tipo,
        quantidade=dados.quantidade,
        motivo=dados.motivo,
    )
    db.commit()
    db.refresh(movimentacao)
    return movimentacao


@router.get("/", response_model=list[MovimentacaoOut])
def listar_movimentacoes(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    produto_id: int | None = None,
    tipo: TipoMovimentacao | None = None,
    db: Session = Depends(get_db),
):
    query = db.query(MovimentacaoEstoque)
    if produto_id is not None:
        query = query.filter(MovimentacaoEstoque.produto_id == produto_id)
    if tipo is not None:
        query = query.filter(MovimentacaoEstoque.tipo == tipo)
    return (
        query.order_by(
            MovimentacaoEstoque.data_movimentacao.desc(),
            MovimentacaoEstoque.id.desc(),
        )
        .offset(skip)
        .limit(limit)
        .all()
    )


@router.get("/{movimentacao_id}", response_model=MovimentacaoOut)
def obter_movimentacao(movimentacao_id: int, db: Session = Depends(get_db)):
    return buscar_movimentacao_ou_404(movimentacao_id, db)