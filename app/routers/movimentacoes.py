from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.database import get_db
from app.models.movimentacao_estoque import MovimentacaoEstoque
from app.models.produto import Produto
from app.schemas.movimentacao_estoque import MovimentacaoCreate, MovimentacaoOut

router = APIRouter(prefix="/movimentacoes", tags=["Movimentações"])


def buscar_movimentacao_ou_404(movimentacao_id: int, db: Session) -> "MovimentacaoEstoque":
    from app.models.movimentacao_estoque import MovimentacaoEstoque

    movimentacao = db.query(MovimentacaoEstoque).filter(MovimentacaoEstoque.id == movimentacao_id).first()
    if not movimentacao:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Movimentação de estoque não encontrada",
        )
    return movimentacao


@router.post("/", response_model=MovimentacaoOut, status_code=status.HTTP_201_CREATED)
def criar_movimentacao(
    dados: MovimentacaoCreate,
    db: Session = Depends(get_db),
):
    from app.services.estoque import registrar_movimentacao

    produto = db.query(Produto).filter(Produto.id == dados.produto_id).first()
    if not produto:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Produto não encontrado",
        )

    movimentacao = registrar_movimentacao(
        db=db,
        produto=produto,
        tipo=dados.tipo,
        quantidade=dados.quantidade,
        motivo=dados.motivo,
        origem=dados.origem,
        origem_id=dados.origem_id,
    )
    db.commit()
    return movimentacao


@router.get("/", response_model=list[MovimentacaoOut])
def listar_movimentacoes(
    db: Session = Depends(get_db),
    produto_id: int | None = Query(None, description="Filtrar por ID do produto"),
    tipo: str | None = Query(None, description="Filtrar por tipo de movimentação (ENTRADA, SAIDA, AJUSTE)"),
):
    query = db.query(MovimentacaoEstoque)
    if produto_id is not None:
        query = query.filter(MovimentacaoEstoque.produto_id == produto_id)
    if tipo is not None:
        query = query.filter(MovimentacaoEstoque.tipo == tipo)
    return query.all()


@router.get("/{movimentacao_id}", response_model=MovimentacaoOut)
def obter_movimentacao(
    movimentacao_id: int,
    db: Session = Depends(get_db),
):
    movimentacao = buscar_movimentacao_ou_404(movimentacao_id, db)
    return movimentacao