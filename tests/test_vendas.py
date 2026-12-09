from decimal import Decimal

import pytest


# ---------- auxiliares ----------

def criar_produto(client, categoria_id, sku, preco_venda="10.00", estoque=0):
    resposta = client.post(
        "/produtos/",
        json={
            "sku": sku,
            "nome": f"Produto {sku}",
            "preco_custo": "1.00",
            "preco_venda": preco_venda,
            "categoria_id": categoria_id,
        },
    )
    produto_id = resposta.json()["id"]
    if estoque > 0:
        client.post(
            "/movimentacoes/",
            json={"produto_id": produto_id, "tipo": "ENTRADA", "quantidade": estoque},
        )
    return produto_id


@pytest.fixture
def produto_id(client, categoria_id):
    return criar_produto(client, categoria_id, "REF-001", "10.00", estoque=10)


@pytest.fixture
def outro_produto_id(client, categoria_id):
    return criar_produto(client, categoria_id, "LMP-001", "4.00", estoque=5)


@pytest.fixture
def cliente_id(client):
    resposta = client.post(
        "/clientes/", json={"nome": "Daniel Bueno", "cpf_cnpj": "12345678909"}
    )
    return resposta.json()["id"]


def criar_venda(client, itens, cliente_id=None):
    # itens: lista de tuplas (produto_id, quantidade)
    dados = {"itens": [{"produto_id": p, "quantidade": q} for p, q in itens]}
    if cliente_id is not None:
        dados["cliente_id"] = cliente_id
    return client.post("/vendas/", json=dados)


def confirmar(client, venda_id):
    return client.post(f"/vendas/{venda_id}/confirmar")


def cancelar(client, venda_id):
    return client.post(f"/vendas/{venda_id}/cancelar")



def saldo(client, produto_id):
    return client.get(f"/produtos/{produto_id}").json()["estoque_atual"]


# ---------- criação ----------

def test_criar_venda(client, produto_id, outro_produto_id, cliente_id):
    resposta = criar_venda(
        client,
        [(produto_id, 2), (outro_produto_id, 3)],
        cliente_id=cliente_id,
    )
    assert resposta.status_code == 201
    corpo = resposta.json()
    assert corpo["status"] == "ABERTO"
    assert corpo["cliente_id"] == cliente_id
    assert Decimal(corpo["total"]) == Decimal("32.00")  # 2 * 10.00 + 3 * 4.00
    assert corpo["data_confirmacao"] is None
    assert corpo["data_cancelamento"] is None
    assert saldo(client, produto_id) == 10
    assert saldo(client, outro_produto_id) == 5


def test_venda_sem_cliente(client, produto_id):
    resposta = criar_venda(client, [(produto_id, 2)])
    assert resposta.status_code == 201
    corpo = resposta.json()
    assert corpo["cliente_id"] is None


def test_preco_da_venda_fica_congelado(client, produto_id):
    venda = criar_venda(client, [(produto_id, 2)]).json()

    resposta = client.patch(f"/produtos/{produto_id}", json={"preco_venda": "99.00"})
    assert resposta.status_code == 200

    corpo = client.get(f"/vendas/{venda['id']}").json()
    assert Decimal(corpo["itens"][0]["preco_unit"]) == Decimal("10.00")
    assert Decimal(corpo["total"]) == Decimal("20.00")


def test_cliente_inexistente(client, produto_id):
    resposta = criar_venda(
        client,
        [(produto_id, 2)],
        cliente_id=9999
    )
    assert resposta.status_code == 422
    assert "Cliente não encontrado ou inativo" in resposta.json()["detail"]
    resposta = client.get("/vendas/").json()
    assert len(resposta) == 0


def test_cliente_inativo(client, produto_id, cliente_id):
    assert client.delete(f"/clientes/{cliente_id}").status_code == 204

    resposta = criar_venda(client, [(produto_id, 2)], cliente_id=cliente_id)
    assert resposta.status_code == 422
    assert "Cliente não encontrado ou inativo" in resposta.json()["detail"]


def test_produto_inexistente_ou_inativo(client, produto_id):
    resposta = criar_venda(client, [(9999, 1)])
    assert resposta.status_code == 422
    assert "não encontrado ou inativo" in resposta.json()["detail"]

    assert client.delete(f"/produtos/{produto_id}").status_code == 204

    resposta = criar_venda(client, [(produto_id, 1)])
    assert resposta.status_code == 422
    assert "não encontrado ou inativo" in resposta.json()["detail"]

    assert client.get("/vendas/").json() == []


@pytest.mark.parametrize("corpo", [{"itens": []}, {}])
def test_venda_sem_itens(client, corpo):
    resposta = client.post("/vendas/", json=corpo)
    assert resposta.status_code == 422
    assert client.get("/vendas/").json() == []


def test_produto_repetido_no_pedido(client, produto_id):
    resposta = criar_venda(client, [(produto_id, 1), (produto_id, 1)])
    assert resposta.status_code == 422
    assert "mesmo produto" in resposta.json()["detail"][0]["msg"]
    assert client.get("/vendas/").json() == []


@pytest.mark.parametrize("quantidade", [0, -1])
def test_quantidade_invalida(client, produto_id, quantidade):
    resposta = criar_venda(client, [(produto_id, quantidade)])
    assert resposta.status_code == 422
    assert client.get("/vendas/").json() == []


# ---------- confirmação ----------

def test_confirmar_baixa_o_estoque(client, produto_id):
    venda = criar_venda(client, [(produto_id, 3)]).json()

    resposta = confirmar(client, venda["id"])
    assert resposta.status_code == 200
    corpo = resposta.json()
    assert corpo["status"] == "CONFIRMADO"
    assert corpo["data_confirmacao"] is not None
    assert saldo(client, produto_id) == 7

    saidas = client.get(
        "/movimentacoes/", params={"produto_id": produto_id, "tipo": "SAIDA"}
    ).json()
    assert len(saidas) == 1
    assert saidas[0]["quantidade"] == 3
    assert saidas[0]["origem"] == "VENDA"
    assert saidas[0]["origem_id"] == venda["id"]


    def test_confirmar_duas_vezes(client, produto_id):
        venda = criar_venda(client, [(produto_id, 3)]).json()
        assert confirmar(client, venda["id"]).status_code == 200

        resposta = confirmar(client, venda["id"])
        assert resposta.status_code == 409
        assert "Só é possível confirmar uma venda aberta" in resposta.json()["detail"]
        assert saldo(client, produto_id) == 7


def test_confirmar_com_saldo_insuficiente(client, produto_id):
    venda = criar_venda(client, [(produto_id, 20)]).json()

    resposta = confirmar(client, venda["id"])
    assert resposta.status_code == 409
    assert "Saldo insuficiente" in resposta.json()["detail"]
    assert saldo(client, produto_id) == 10
    assert client.get(f"/vendas/{venda['id']}").json()["status"] == "ABERTO"


def test_confirmar_nao_grava_nada_se_um_item_falha(client, produto_id, outro_produto_id):
    venda = criar_venda(client, [(produto_id, 3), (outro_produto_id, 99)]).json()

    resposta = confirmar(client, venda["id"])
    assert resposta.status_code == 409
    assert "Saldo insuficiente" in resposta.json()["detail"]

    assert saldo(client, produto_id) == 10
    assert saldo(client, outro_produto_id) == 5
    assert client.get(f"/vendas/{venda['id']}").json()["status"] == "ABERTO"
    assert client.get("/movimentacoes/", params={"tipo": "SAIDA"}).json() == []


def test_confirmar_com_produto_inativado_depois(client, produto_id):
    venda = criar_venda(client, [(produto_id, 3)]).json()
    assert client.delete(f"/produtos/{produto_id}").status_code == 204

    resposta = confirmar(client, venda["id"])
    assert resposta.status_code == 422
    assert "não encontrado ou inativo" in resposta.json()["detail"]
    assert client.get(f"/vendas/{venda['id']}").json()["status"] == "ABERTO"


# ---------- cancelamento ----------

def test_cancelar_venda_aberta(client, produto_id):
    venda = criar_venda(client, [(produto_id, 3)]).json()

    resposta = cancelar(client, venda["id"])
    assert resposta.status_code == 200
    corpo = resposta.json()
    assert corpo["status"] == "CANCELADO"
    assert corpo["data_cancelamento"] is not None
    assert corpo["data_confirmacao"] is None

    assert saldo(client, produto_id) == 10
    historico = client.get("/movimentacoes/", params={"produto_id": produto_id}).json()
    assert [m["origem"] for m in historico] == ["MANUAL"]  # só a ENTRADA do fixture


def test_cancelar_venda_confirmada_estorna_todos_os_itens(
    client, produto_id, outro_produto_id
):
    venda = criar_venda(client, [(produto_id, 4), (outro_produto_id, 2)]).json()
    assert confirmar(client, venda["id"]).status_code == 200
    assert saldo(client, produto_id) == 6
    assert saldo(client, outro_produto_id) == 3

    resposta = cancelar(client, venda["id"])
    assert resposta.status_code == 200
    assert resposta.json()["status"] == "CANCELADO"

    assert saldo(client, produto_id) == 10
    assert saldo(client, outro_produto_id) == 5

    for pid, quantidade in [(produto_id, 4), (outro_produto_id, 2)]:
        entradas = client.get(
            "/movimentacoes/", params={"produto_id": pid, "tipo": "ENTRADA"}
        ).json()
        estornos = [m for m in entradas if m["origem"] == "VENDA"]
        assert len(estornos) == 1
        assert estornos[0]["origem_id"] == venda["id"]
        assert estornos[0]["quantidade"] == quantidade


def test_cancelar_venda_confirmada_com_produto_inativo(client, produto_id):
    venda = criar_venda(client, [(produto_id, 3)]).json()
    assert confirmar(client, venda["id"]).status_code == 200
    assert saldo(client, produto_id) == 7
    assert client.delete(f"/produtos/{produto_id}").status_code == 204

    resposta = cancelar(client, venda["id"])
    assert resposta.status_code == 200
    assert saldo(client, produto_id) == 10


def test_cancelar_duas_vezes(client, produto_id):
    venda = criar_venda(client, [(produto_id, 3)]).json()
    assert confirmar(client, venda["id"]).status_code == 200
    assert cancelar(client, venda["id"]).status_code == 200

    resposta = cancelar(client, venda["id"])
    assert resposta.status_code == 409
    assert "cancelada" in resposta.json()["detail"]
    assert saldo(client, produto_id) == 10


def test_confirmar_venda_cancelada(client, produto_id):
    venda = criar_venda(client, [(produto_id, 3)]).json()
    assert cancelar(client, venda["id"]).status_code == 200

    resposta = confirmar(client, venda["id"])
    assert resposta.status_code == 409
    assert saldo(client, produto_id) == 10


# ---------- leitura ----------

def test_buscar_venda(client, produto_id, outro_produto_id):
    venda = criar_venda(client, [(produto_id, 2), (outro_produto_id, 1)]).json()

    resposta = client.get(f"/vendas/{venda['id']}")
    assert resposta.status_code == 200
    corpo = resposta.json()
    assert corpo["id"] == venda["id"]
    assert len(corpo["itens"]) == 2
    for item in corpo["itens"]:
        assert Decimal(item["subtotal"]) == item["quantidade"] * Decimal(item["preco_unit"])


def test_buscar_venda_inexistente(client):
    resposta = client.get("/vendas/9999")
    assert resposta.status_code == 404
    assert resposta.json() == {"detail": "Venda não encontrada"}


def test_listar_com_filtros(client, produto_id, cliente_id):
    v1 = criar_venda(client, [(produto_id, 1)]).json()
    v2 = criar_venda(client, [(produto_id, 1)], cliente_id=cliente_id).json()
    v3 = criar_venda(client, [(produto_id, 1)], cliente_id=cliente_id).json()
    assert confirmar(client, v3["id"]).status_code == 200

    confirmadas = client.get("/vendas/", params={"status": "CONFIRMADO"}).json()
    assert [v["id"] for v in confirmadas] == [v3["id"]]

    do_cliente = client.get("/vendas/", params={"cliente_id": cliente_id}).json()
    assert {v["id"] for v in do_cliente} == {v2["id"], v3["id"]}

    assert client.get("/vendas/", params={"status": "INVALIDO"}).status_code == 422

    todas = client.get("/vendas/").json()
    assert [v["id"] for v in todas] == [v3["id"], v2["id"], v1["id"]]