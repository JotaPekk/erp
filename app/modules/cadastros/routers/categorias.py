from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.database import get_db
from app.modules.cadastros.models.categoria import Categoria
from app.modules.cadastros.schemas.categoria import CategoriaCreate, CategoriaOut, CategoriaUpdate
from app.modules.cadastros.services.integridade import garantir_categoria_sem_produtos_ativos

router = APIRouter(prefix="/categorias", tags=["Categorias"])


def buscar_categoria_ou_404(categoria_id: int, db: Session) -> Categoria:
    categoria = db.query(Categoria).filter(Categoria.id == categoria_id).first()
    if not categoria:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Categoria não encontrada",
        )
    return categoria


@router.post("/", response_model=CategoriaOut, status_code=status.HTTP_201_CREATED)
def criar_categoria(dados: CategoriaCreate, db: Session = Depends(get_db)):
    if db.query(Categoria).filter(Categoria.nome == dados.nome).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Já existe uma categoria com esse nome (pode estar inativa)",
        )

    categoria = Categoria(**dados.model_dump())
    db.add(categoria)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Já existe uma categoria com esse nome (pode estar inativa)",
        )
    db.refresh(categoria)
    return categoria


@router.get("/", response_model=list[CategoriaOut])
def listar_categorias(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    nome: str | None = None,
    db: Session = Depends(get_db),
):
    query = db.query(Categoria).filter(Categoria.ativo.is_(True))
    if nome:
        query = query.filter(Categoria.nome.ilike(f"%{nome}%"))
    return query.order_by(Categoria.nome).offset(skip).limit(limit).all()


@router.get("/{categoria_id}", response_model=CategoriaOut)
def obter_categoria(categoria_id: int, db: Session = Depends(get_db)):
    return buscar_categoria_ou_404(categoria_id, db)
 

@router.patch("/{categoria_id}", response_model=CategoriaOut)
def atualizar_categoria(categoria_id: int, dados: CategoriaUpdate, db: Session = Depends(get_db)):
    categoria = buscar_categoria_ou_404(categoria_id, db)
    if dados.ativo is False:
        garantir_categoria_sem_produtos_ativos(db, categoria.id)
    if dados.nome and dados.nome != categoria.nome:
        if db.query(Categoria).filter(Categoria.nome == dados.nome).first():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Categoria já cadastrada",
            )
        
    for chave, valor in dados.model_dump(exclude_unset=True).items():
        setattr(categoria, chave, valor)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Categoria já cadastrada",
        )
    db.refresh(categoria)
    return categoria


@router.delete("/{categoria_id}", status_code=status.HTTP_204_NO_CONTENT)
def deletar_categoria(categoria_id: int, db: Session = Depends(get_db)):
    categoria = buscar_categoria_ou_404(categoria_id, db)
    garantir_categoria_sem_produtos_ativos(db, categoria_id)
    categoria.ativo = False
    db.commit()
    return None