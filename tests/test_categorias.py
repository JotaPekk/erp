CATEGORIA = {"nome": "Eletrônicos", "descricao": "Produtos eletrônicos diversos"}


def test_criar_categoria(client):
    resposta = client.post("/categorias/", json=CATEGORIA)
    assert resposta.status_code == 201
    assert resposta.json()["nome"] == "Eletrônicos"
    assert resposta.json()["ativo"] is True


def test_nome_unico(client):
    client.post("/categorias/", json=CATEGORIA)
    resposta = client.post("/categorias/", json=CATEGORIA)
    assert resposta.status_code == 409
    assert resposta.json() == {"detail": "Já existe uma categoria com esse nome (pode estar inativa)"}


def test_buscar_categoria_inexistente(client):
    resposta = client.get("/categorias/999")
    assert resposta.status_code == 404
    assert resposta.json() == {"detail": "Categoria não encontrada"}


def test_delete_inativar_categoria(client):
    resposta = client.post("/categorias/", json=CATEGORIA)
    categoria_id = resposta.json()["id"]

    resposta = client.delete(f"/categorias/{categoria_id}")
    assert resposta.status_code == 204

    assert client.get("/categorias/").json() == []

    resposta = client.get(f"/categorias/{categoria_id}")
    assert resposta.status_code == 200
    assert resposta.json()["ativo"] is False


def test_patch_atualizar_categoria(client):
    resposta = client.post("/categorias/", json=CATEGORIA)
    categoria_id = resposta.json()["id"]

    resposta = client.patch(f"/categorias/{categoria_id}", json={"descricao": "Novas descrições"})
    assert resposta.status_code == 200
    assert resposta.json()["descricao"] == "Novas descrições"
    assert resposta.json()["nome"] == "Eletrônicos"


def test_patch_atualizar_categoria_nome_existente(client):
    client.post("/categorias/", json=CATEGORIA)
    resposta = client.post("/categorias/", json={"nome": "Móveis", "descricao": "Produtos de mobiliário"})
    categoria_id = resposta.json()["id"]

    resposta = client.patch(f"/categorias/{categoria_id}", json={"nome": "Eletrônicos"})
    assert resposta.status_code == 409


def test_patch_mesmo_nome_nao_da_conflito(client):
    resposta = client.post("/categorias/", json=CATEGORIA)
    categoria_id = resposta.json()["id"]

    resposta = client.patch(f"/categorias/{categoria_id}", json={"nome": "Eletrônicos"})
    assert resposta.status_code == 200
    assert resposta.json()["nome"] == "Eletrônicos"