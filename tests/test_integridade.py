def criar_produto(client, categoria_id, fornecedor_id=None):
    dados = {
        "sku": "REF-001",
        "nome": "Refrigerante 2L",
        "preco_custo": "5.00",
        "preco_venda": "9.50",
        "categoria_id": categoria_id,
    }
    if fornecedor_id is not None:
        dados["fornecedor_id"] = fornecedor_id
    resposta = client.post("/produtos/", json=dados)
    assert resposta.status_code == 201
    return resposta.json()["id"]


# ---------- Testes - Categorias ----------

def test_delete_categoria_com_produto_ativo(client, categoria_id):
    criar_produto(client, categoria_id)

    resposta = client.delete(f"/categorias/{categoria_id}")
    assert resposta.status_code == 409
    assert "1 produto(s) ativo(s)" in resposta.json()["detail"]

    assert client.get(f"/categorias/{categoria_id}").json()["ativo"] is True


def test_patch_categoria_com_produto_ativo(client, categoria_id):
    criar_produto(client, categoria_id)

    resposta = client.patch(f"/categorias/{categoria_id}", json={"ativo": False})
    assert resposta.status_code == 409
    assert "1 produto(s) ativo(s)" in resposta.json()["detail"]

    assert client.get(f"/categorias/{categoria_id}").json()["ativo"] is True


def test_inativar_produto_depois_inativar_categoria(client, categoria_id):
    produto_id = criar_produto(client, categoria_id)

    resposta = client.patch(f"/categorias/{categoria_id}", json={"ativo": False})
    assert resposta.status_code == 409

    resposta = client.delete(f"/produtos/{produto_id}")
    assert resposta.status_code == 204

    resposta = client.patch(f"/categorias/{categoria_id}", json={"ativo": False})
    assert resposta.status_code == 200
    assert client.get(f"/categorias/{categoria_id}").json()["ativo"] is False


def test_patch_descricao_categoria_com_produto_ativo(client, categoria_id):
    criar_produto(client, categoria_id)

    resposta = client.patch(f"/categorias/{categoria_id}", json={"descricao": "Nova descrição"})
    assert resposta.status_code == 200
    assert client.get(f"/categorias/{categoria_id}").json()["descricao"] == "Nova descrição"


# ---------- Testes - Fornecedores ----------
def test_delete_fornecedor_com_produto_ativo(client, categoria_id, fornecedor_id):
    criar_produto(client, categoria_id, fornecedor_id=fornecedor_id)

    resposta = client.delete(f"/fornecedores/{fornecedor_id}")
    assert resposta.status_code == 409
    assert "1 produto(s) ativo(s)" in resposta.json()["detail"]

    assert client.get(f"/fornecedores/{fornecedor_id}").json()["ativo"] is True


def test_patch_fornecedor_com_produto_ativo(client, categoria_id, fornecedor_id):
    criar_produto(client, categoria_id, fornecedor_id=fornecedor_id)

    resposta = client.patch(f"/fornecedores/{fornecedor_id}", json={"ativo": False})
    assert resposta.status_code == 409
    assert "1 produto(s) ativo(s)" in resposta.json()["detail"]

    assert client.get(f"/fornecedores/{fornecedor_id}").json()["ativo"] is True


def test_inativar_produto_depois_inativar_fornecedor(client, categoria_id, fornecedor_id):
    produto_id = criar_produto(client, categoria_id, fornecedor_id=fornecedor_id)

    resposta = client.patch(f"/fornecedores/{fornecedor_id}", json={"ativo": False})
    assert resposta.status_code == 409

    resposta = client.delete(f"/produtos/{produto_id}")
    assert resposta.status_code == 204

    resposta = client.patch(f"/fornecedores/{fornecedor_id}", json={"ativo": False})
    assert resposta.status_code == 200
    assert client.get(f"/fornecedores/{fornecedor_id}").json()["ativo"] is False


def test_patch_telefone_fornecedor_com_produto_ativo(client, categoria_id, fornecedor_id):
    criar_produto(client, categoria_id, fornecedor_id=fornecedor_id)

    resposta = client.patch(f"/fornecedores/{fornecedor_id}", json={"telefone": "1234"})
    assert resposta.status_code == 200
    assert client.get(f"/fornecedores/{fornecedor_id}").json()["telefone"] == "1234"