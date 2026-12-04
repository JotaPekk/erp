from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.movimentacao_estoque import MovimentacaoEstoque
from app.models.produto import Produto


def registrar_movimentacao(
    db: Session,
    produto: Produto,
    tipo: str,
    quantidade: int,
    motivo: str | None = None,
    origem: str = "MANUAL",
    origem_id: int | None = None,
) -> MovimentacaoEstoque:
        saldo_anterior = produto.estoque_atual

        if tipo == "ENTRADA":
            saldo_posterior = saldo_anterior + quantidade
        elif tipo == "SAIDA":
            if quantidade > saldo_anterior:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Saldo insuficiente: disponível {saldo_anterior}, solicitado {quantidade}",
                )
            saldo_posterior = saldo_anterior - quantidade
        elif tipo == "AJUSTE":
            saldo_posterior = quantidade
        else:
            raise ValueError(f"Tipo de movimentação inválido: {tipo}")

        produto.estoque_atual = saldo_posterior

        movimentacao = MovimentacaoEstoque(
            produto_id=produto.id,
            tipo=tipo,
            quantidade=quantidade,
            saldo_anterior=saldo_anterior,
            saldo_posterior=saldo_posterior,
            motivo=motivo,
            origem=origem,
            origem_id=origem_id
        )
        db.add(movimentacao)
        db.flush()

        return movimentacao