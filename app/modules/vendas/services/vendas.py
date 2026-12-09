from datetime import datetime, timezone
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.modules.cadastros.models.cliente import Cliente
from app.modules.cadastros.models.produto import Produto
from app.modules.estoque.services.estoque import registrar_movimentacao
from app.modules.vendas.models.item_venda import ItemVenda
from app.modules.vendas.models.pedido_venda import PedidoVenda
from app.modules.vendas.schemas.venda import VendaCreate


def criar_venda(db: Session, dados: VendaCreate) -> PedidoVenda:
    if dados.cliente_id is not None:
        cliente = db.query(Cliente).filter(Cliente.id == dados.cliente_id).first()
        if not cliente or not cliente.ativo:
            raise HTTPException(
                status_code=422, detail="Cliente não encontrado ou inativo"
            )

    venda = PedidoVenda(cliente_id=dados.cliente_id, observacao=dados.observacao)
    total = Decimal("0")
    for item in dados.itens:
        produto = db.query(Produto).filter(Produto.id == item.produto_id).first()
        if not produto or not produto.ativo:
            raise HTTPException(
                status_code=422,
                detail=f"Produto {item.produto_id} não encontrado ou inativo",
            )
        item_venda = ItemVenda(
            produto_id=item.produto_id,
            quantidade=item.quantidade,
            preco_unit=produto.preco_venda,
        )
        venda.itens.append(item_venda)
        total += item.quantidade * produto.preco_venda

    venda.total = total
    db.add(venda)
    db.flush()
    return venda


def confirmar_venda(db: Session, venda: PedidoVenda) -> PedidoVenda:
    if venda.status != "ABERTO":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Só é possível confirmar uma venda aberta")
    for item in venda.itens:
        produto = db.query(Produto).filter(Produto.id == item.produto_id).first()
        if not produto or not produto.ativo:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Produto {item.produto_id} não encontrado ou inativo",
            )
        registrar_movimentacao(db, produto, "SAIDA", item.quantidade,
            motivo=f"Venda #{venda.id}", origem="VENDA", origem_id=venda.id)

    venda.status = "CONFIRMADO"
    venda.data_confirmacao = datetime.now(timezone.utc)
    db.flush()
    return venda


def cancelar_venda(db: Session, venda: PedidoVenda) -> PedidoVenda:
    if venda.status == "CANCELADO":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Venda já está cancelada",
        )

    if venda.status == "CONFIRMADO":
        for item in venda.itens:
            produto = db.query(Produto).filter(Produto.id == item.produto_id).first()
            registrar_movimentacao(
                db, produto, "ENTRADA", item.quantidade,
                motivo=f"Cancelamento da venda #{venda.id}",
                origem="VENDA",
                origem_id=venda.id,
            )

    venda.status = "CANCELADO"
    venda.data_cancelamento = datetime.now(timezone.utc)
    db.flush()
    return venda