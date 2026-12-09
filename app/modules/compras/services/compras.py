from datetime import datetime, timezone
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.modules.cadastros.models.fornecedor import Fornecedor
from app.modules.cadastros.models.produto import Produto
from app.modules.compras.models.item_compra import ItemCompra
from app.modules.compras.models.pedido_compra import PedidoCompra
from app.modules.compras.schemas.compra import CompraCreate
from app.modules.estoque.services.estoque import registrar_movimentacao


def criar_compra(db: Session, dados: CompraCreate) -> PedidoCompra:
    fornecedor = db.query(Fornecedor).filter(Fornecedor.id == dados.fornecedor_id).first()
    if not fornecedor or not fornecedor.ativo:
        raise HTTPException(
            status_code=422, detail="Fornecedor não encontrado ou inativo"
        )

    compra = PedidoCompra(fornecedor_id=dados.fornecedor_id, observacao=dados.observacao)
    total = Decimal("0")
    for item in dados.itens:
        produto = db.query(Produto).filter(Produto.id == item.produto_id).first()
        if not produto or not produto.ativo:
            raise HTTPException(
                status_code=422,
                detail=f"Produto {item.produto_id} não encontrado ou inativo",
            )
        item_compra = ItemCompra(
            produto_id=item.produto_id,
            quantidade=item.quantidade,
            preco_unit=item.preco_unit,
        )
        compra.itens.append(item_compra)
        total += item.quantidade * item.preco_unit

    compra.total = total
    db.add(compra)
    db.flush()
    return compra


def receber_compra(db: Session, compra: PedidoCompra) -> PedidoCompra:
    if compra.status != "ABERTO":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Só é possível receber uma compra aberta",
        )
    for item in compra.itens:
        produto = db.query(Produto).filter(Produto.id == item.produto_id).first()
        if not produto or not produto.ativo:
            raise HTTPException(
                status_code=422,
                detail=f"Produto {item.produto_id} não encontrado ou inativo",
            )
        registrar_movimentacao(
            db, produto, "ENTRADA", item.quantidade,
            motivo=f"Compra #{compra.id}",
            origem="COMPRA",
            origem_id=compra.id,
        )

    compra.status = "RECEBIDO"
    compra.data_recebimento = datetime.now(timezone.utc)
    db.flush()
    return compra


def cancelar_compra(db: Session, compra: PedidoCompra) -> PedidoCompra:
    if compra.status == "CANCELADO":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Compra já está cancelada",
        )

    if compra.status == "RECEBIDO":
        for item in compra.itens:
            produto = db.query(Produto).filter(Produto.id == item.produto_id).first()
            registrar_movimentacao(
                db, produto, "SAIDA", item.quantidade,
                motivo=f"Cancelamento da compra #{compra.id}",
                origem="COMPRA",
                origem_id=compra.id,
            )

    compra.status = "CANCELADO"
    compra.data_cancelamento = datetime.now(timezone.utc)
    db.flush()
    return compra