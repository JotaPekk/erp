from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.database import get_db
from app.modules.cadastros.models.categoria import Categoria
from app.modules.cadastros.models.fornecedor import Fornecedor
from app.modules.cadastros.models.produto import Produto
from app.modules.cadastros.schemas.produto import ProdutoCreate, ProdutoOut, ProdutoUpdate

router = APIRouter(prefix="/produtos", tags=["Produtos"])


def validar_referencias(
    db: Session,
    categoria_id: int | None = None,
    fornecedor_id: int | None = None,
) -> None:
    if categoria_id is not None:
        categoria = db.query(Categoria).filter(Categoria.id == categoria_id).first()
        if not categoria or not categoria.ativo:
            raise HTTPException(
                status_code=422,
                detail="Categoria não encontrada ou inativa",
            )
    if fornecedor_id is not None:
        fornecedor = db.query(Fornecedor).filter(Fornecedor.id == fornecedor_id).first()
        if not fornecedor or not fornecedor.ativo:
            raise HTTPException(
                status_code=422,
                detail="Fornecedor não encontrado ou inativo",
            )


def buscar_produto_ou_404(produto_id: int, db: Session) -> Produto:
    produto = db.query(Produto).filter(Produto.id == produto_id).first()
    if not produto:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Produto não encontrado",
        )
    return produto


@router.post("/", response_model=ProdutoOut, status_code=status.HTTP_201_CREATED)
def criar_produto(dados: ProdutoCreate, db: Session = Depends(get_db)):
    validar_referencias(db, dados.categoria_id, dados.fornecedor_id)
    existente = db.query(Produto).filter(Produto.sku == dados.sku).first()
    if existente:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Já existe um produto com esse SKU (pode estar inativo)",
        )
    produto = Produto(**dados.model_dump())
    db.add(produto)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Já existe um produto com esse SKU (pode estar inativo)",
        )
    db.refresh(produto)
    return produto


@router.get("/", response_model=list[ProdutoOut])
def listar_produtos(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    nome: str | None = None,
    categoria_id: int | None = None,
    fornecedor_id: int | None = None,
    estoque_baixo: bool = False,
    db: Session = Depends(get_db),
):
    query = db.query(Produto).filter(Produto.ativo.is_(True))
    if nome:
        query = query.filter(Produto.nome.ilike(f"%{nome}%"))
    if categoria_id is not None:
        query = query.filter(Produto.categoria_id == categoria_id)
    if fornecedor_id is not None:
        query = query.filter(Produto.fornecedor_id == fornecedor_id)
    if estoque_baixo:
        query = query.filter(Produto.estoque_atual <= Produto.estoque_minimo)
    return query.order_by(Produto.nome).offset(skip).limit(limit).all()


@router.get("/{produto_id}", response_model=ProdutoOut)
def obter_produto(produto_id: int, db: Session = Depends(get_db)):
    return buscar_produto_ou_404(produto_id, db)


@router.patch("/{produto_id}", response_model=ProdutoOut)
def atualizar_produto(produto_id: int, dados: ProdutoUpdate, db: Session = Depends(get_db)):
    produto = buscar_produto_ou_404(produto_id, db)
    campos = dados.model_dump(exclude_unset=True)

    validar_referencias(db, campos.get("categoria_id"), campos.get("fornecedor_id"))

    if dados.ativo is True:
        validar_referencias(
            db,
            campos.get("categoria_id", produto.categoria_id),
            campos["fornecedor_id"] if "fornecedor_id" in campos else produto.fornecedor_id,
        )

    for key, value in campos.items():
        setattr(produto, key, value)
    db.commit()
    db.refresh(produto)
    return produto


@router.delete("/{produto_id}", status_code=status.HTTP_204_NO_CONTENT)
def inativar_produto(produto_id: int, db: Session = Depends(get_db)):
    produto = buscar_produto_ou_404(produto_id, db)
    produto.ativo = False
    db.commit()