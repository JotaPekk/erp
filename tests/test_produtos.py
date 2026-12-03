from decimal import Decimal

import pytest


def produto_payload(categoria_id, **extra):
    dados = {
        "sku": "ref-001",
        "nome": "Refrigerante 2L",
        "preco_custo": "5.00",
        "preco_venda": "9.50",
        "categoria_id": categoria_id,
    }
    dados.update(extra)
    return dados


# ---------- criação ----------

def test_criar_produto(client, categoria_id):
    resposta = client.post("/produtos/", json=produto_payload(categoria_id))
    assert resposta.status_code == 201
    corpo = resposta.json()
    assert corpo["sku"] == "REF-001"
    assert corpo["estoque_atual"] == 0
    assert corpo["ativo"] is True
    assert corpo["fornecedor_id"] is None
    assert Decimal(corpo["preco_custo"]) == Decimal("5.00")
    assert Decimal(corpo["preco_venda"]) == Decimal("9.50")


def test_criar_produto_com_fornecedor(client, categoria_id, fornecedor_id):
    resposta = client.post(
        "/produtos/",
        json=produto_payload(categoria_id, fornecedor_id=fornecedor_id),
    )
    assert resposta.status_code == 201
    assert resposta.json()["fornecedor_id"] == fornecedor_id


def test_sku_e_normalizado(client, categoria_id):
    resposta = client.post(
        "/produtos/", json=produto_payload(categoria_id, sku="  abc-1 ")
    )
    assert resposta.status_code == 201
    assert resposta.json()["sku"] == "ABC-1"


def test_sku_duplicado(client, categoria_id):
    client.post("/produtos/", json=produto_payload(categoria_id))
    resposta = client.post(
        "/produtos/", json=produto_payload(categoria_id, sku="REF-001")
    )
    assert resposta.status_code == 409
    assert resposta.json() == {"detail": "Já existe um produto com esse SKU (pode estar inativo)"}


def test_sku_vazio(client, categoria_id):
    resposta = client.post("/produtos/", json=produto_payload(categoria_id, sku="   "))
    assert resposta.status_code == 422


# ---------- validações ----------

def test_categoria_inexistente(client):
    resposta = client.post("/produtos/", json=produto_payload(999))
    assert resposta.status_code == 422
    assert resposta.json() == {"detail": "Categoria não encontrada ou inativa"}


def test_categoria_inativa(client, categoria_id):
    client.delete(f"/categorias/{categoria_id}")
    resposta = client.post("/produtos/", json=produto_payload(categoria_id))
    assert resposta.status_code == 422
    assert resposta.json() == {"detail": "Categoria não encontrada ou inativa"}


def test_fornecedor_inexistente(client, categoria_id):
    resposta = client.post(
        "/produtos/", json=produto_payload(categoria_id, fornecedor_id=999)
    )
    assert resposta.status_code == 422
    assert resposta.json() == {"detail": "Fornecedor não encontrado ou inativo"}


def test_fornecedor_inativo(client, categoria_id, fornecedor_id):
    client.delete(f"/fornecedores/{fornecedor_id}")
    resposta = client.post(
        "/produtos/",
        json=produto_payload(categoria_id, fornecedor_id=fornecedor_id),
    )
    assert resposta.status_code == 422


def test_sem_categoria(client, categoria_id):
    dados = produto_payload(categoria_id)
    del dados["categoria_id"]
    resposta = client.post("/produtos/", json=dados)
    assert resposta.status_code == 422


def test_preco_negativo(client, categoria_id):
    resposta = client.post(
        "/produtos/", json=produto_payload(categoria_id, preco_venda="-1.00")
    )
    assert resposta.status_code == 422


def test_preco_com_tres_casas_decimais(client, categoria_id):
    resposta = client.post(
        "/produtos/", json=produto_payload(categoria_id, preco_venda="9.999")
    )
    assert resposta.status_code == 422


# ---------- leitura ----------

def test_buscar_produto_inexistente(client):
    resposta = client.get("/produtos/999")
    assert resposta.status_code == 404
    assert resposta.json() == {"detail": "Produto não encontrado"}


def test_filtro_por_categoria(client, categoria_id):
    outra = client.post("/categorias/", json={"nome": "Limpeza"}).json()["id"]
    client.post("/produtos/", json=produto_payload(categoria_id))
    client.post(
        "/produtos/",
        json=produto_payload(outra, sku="LMP-001", nome="Detergente"),
    )

    resposta = client.get(f"/produtos/?categoria_id={categoria_id}")
    assert resposta.status_code == 200
    skus = [p["sku"] for p in resposta.json()]
    assert skus == ["REF-001"]


def test_busca_por_nome_ignora_maiusculas(client, categoria_id):
    client.post("/produtos/", json=produto_payload(categoria_id))
    resposta = client.get("/produtos/?nome=refri")
    assert len(resposta.json()) == 1


# ---------- atualização ----------

def test_patch_altera_so_o_campo_enviado(client, categoria_id):
    produto_id = client.post("/produtos/", json=produto_payload(categoria_id)).json()["id"]

    resposta = client.patch(f"/produtos/{produto_id}", json={"preco_venda": "12.00"})
    assert resposta.status_code == 200
    corpo = resposta.json()
    assert Decimal(corpo["preco_venda"]) == Decimal("12.00")
    assert corpo["nome"] == "Refrigerante 2L"
    assert Decimal(corpo["preco_custo"]) == Decimal("5.00")


def test_patch_nao_altera_estoque_atual(client, categoria_id):
    produto_id = client.post("/produtos/", json=produto_payload(categoria_id)).json()["id"]

    resposta = client.patch(f"/produtos/{produto_id}", json={"estoque_atual": 99})
    assert resposta.status_code == 200
    assert resposta.json()["estoque_atual"] == 0


def test_patch_nao_altera_sku(client, categoria_id):
    produto_id = client.post("/produtos/", json=produto_payload(categoria_id)).json()["id"]

    resposta = client.patch(f"/produtos/{produto_id}", json={"sku": "OUTRO"})
    assert resposta.status_code == 200
    assert resposta.json()["sku"] == "REF-001"


def test_patch_desvincula_fornecedor(client, categoria_id, fornecedor_id):
    produto_id = client.post(
        "/produtos/",
        json=produto_payload(categoria_id, fornecedor_id=fornecedor_id),
    ).json()["id"]

    resposta = client.patch(f"/produtos/{produto_id}", json={"fornecedor_id": None})
    assert resposta.status_code == 200
    assert resposta.json()["fornecedor_id"] is None


def test_patch_preco_nulo(client, categoria_id):
    produto_id = client.post("/produtos/", json=produto_payload(categoria_id)).json()["id"]

    resposta = client.patch(f"/produtos/{produto_id}", json={"preco_custo": None})
    assert resposta.status_code == 422


def test_patch_categoria_inexistente(client, categoria_id):
    produto_id = client.post("/produtos/", json=produto_payload(categoria_id)).json()["id"]

    resposta = client.patch(f"/produtos/{produto_id}", json={"categoria_id": 999})
    assert resposta.status_code == 422


# ---------- inativação ----------

def test_delete_inativa_e_reativa(client, categoria_id):
    produto_id = client.post("/produtos/", json=produto_payload(categoria_id)).json()["id"]

    resposta = client.delete(f"/produtos/{produto_id}")
    assert resposta.status_code == 204
    assert client.get("/produtos/").json() == []

    resposta = client.get(f"/produtos/{produto_id}")
    assert resposta.status_code == 200
    assert resposta.json()["ativo"] is False

    resposta = client.patch(f"/produtos/{produto_id}", json={"ativo": True})
    assert resposta.status_code == 200
    assert len(client.get("/produtos/").json()) == 1


# ---------- reativação segura ----------

def test_reativar_produto_com_categoria_inativa(client, categoria_id):
    produto_id = client.post("/produtos/", json=produto_payload(categoria_id)).json()["id"]
    assert client.delete(f"/produtos/{produto_id}").status_code == 204
    assert client.delete(f"/categorias/{categoria_id}").status_code == 204

    resposta = client.patch(f"/produtos/{produto_id}", json={"ativo": True})
    assert resposta.status_code == 422
    assert resposta.json() == {"detail": "Categoria não encontrada ou inativa"}
    assert client.get(f"/produtos/{produto_id}").json()["ativo"] is False

    client.patch(f"/categorias/{categoria_id}", json={"ativo": True})
    resposta = client.patch(f"/produtos/{produto_id}", json={"ativo": True})
    assert resposta.status_code == 200
    assert resposta.json()["ativo"] is True


def test_reativar_produto_com_fornecedor_inativo(client, categoria_id, fornecedor_id):
    produto_id = client.post(
        "/produtos/",
        json=produto_payload(categoria_id, fornecedor_id=fornecedor_id),
    ).json()["id"]
    assert client.delete(f"/produtos/{produto_id}").status_code == 204
    assert client.delete(f"/fornecedores/{fornecedor_id}").status_code == 204

    resposta = client.patch(f"/produtos/{produto_id}", json={"ativo": True})
    assert resposta.status_code == 422
    assert resposta.json() == {"detail": "Fornecedor não encontrado ou inativo"}
    assert client.get(f"/produtos/{produto_id}").json()["ativo"] is False

    client.patch(f"/fornecedores/{fornecedor_id}", json={"ativo": True})
    resposta = client.patch(f"/produtos/{produto_id}", json={"ativo": True})
    assert resposta.status_code == 200
    assert resposta.json()["ativo"] is True


def test_reativar_produto_trocando_a_categoria(client, categoria_id):
    nova_categoria = client.post("/categorias/", json={"nome": "Limpeza"}).json()["id"]
    produto_id = client.post("/produtos/", json=produto_payload(categoria_id)).json()["id"]
    assert client.delete(f"/produtos/{produto_id}").status_code == 204
    assert client.delete(f"/categorias/{categoria_id}").status_code == 204

    resposta = client.patch(
        f"/produtos/{produto_id}",
        json={"ativo": True, "categoria_id": nova_categoria},
    )
    assert resposta.status_code == 200
    assert resposta.json()["ativo"] is True
    assert resposta.json()["categoria_id"] == nova_categoria


def test_reativar_produto_desvinculando_o_fornecedor(client, categoria_id, fornecedor_id):
    produto_id = client.post(
        "/produtos/",
        json=produto_payload(categoria_id, fornecedor_id=fornecedor_id),
    ).json()["id"]
    assert client.delete(f"/produtos/{produto_id}").status_code == 204
    assert client.delete(f"/fornecedores/{fornecedor_id}").status_code == 204

    resposta = client.patch(
        f"/produtos/{produto_id}",
        json={"ativo": True, "fornecedor_id": None},
    )
    assert resposta.status_code == 200
    assert resposta.json()["ativo"] is True
    assert resposta.json()["fornecedor_id"] is None


def test_editar_produto_inativo_nao_exige_referencias_ativas(client, categoria_id):
    produto_id = client.post("/produtos/", json=produto_payload(categoria_id)).json()["id"]
    assert client.delete(f"/produtos/{produto_id}").status_code == 204
    assert client.delete(f"/categorias/{categoria_id}").status_code == 204

    resposta = client.patch(f"/produtos/{produto_id}", json={"nome": "Refrigerante 1L"})
    assert resposta.status_code == 200
    assert resposta.json()["nome"] == "Refrigerante 1L"
    assert resposta.json()["ativo"] is False