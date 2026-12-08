from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.modules.cadastros.models.produto import Produto


def garantir_categoria_sem_produtos_ativos(db: Session, categoria_id: int) -> None:
    total = (
        db.query(Produto)
        .filter(Produto.categoria_id == categoria_id, Produto.ativo.is_(True))
        .count()
    )
    if total > 0:
        raise HTTPException(
            status_code=409,
            detail=f"Categoria possui {total} produto(s) ativo(s). Inative ou mova os produtos antes.",
        )


def garantir_fornecedor_sem_produtos_ativos(db: Session, fornecedor_id: int) -> None:
    total = (
        db.query(Produto)
        .filter(Produto.fornecedor_id == fornecedor_id, Produto.ativo.is_(True))
        .count()
    )
    if total > 0:
        raise HTTPException(
            status_code=409,
            detail=f"Fornecedor possui {total} produto(s) ativo(s). Inative ou desvincule os produtos antes.",
        )