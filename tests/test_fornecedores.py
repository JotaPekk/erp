FORNECEDOR = {"nome": "Distribuidora Alfa", "cnpj": "12345678000190"}


def test_criar_fornecedor(client):
    resposta = client.post("/fornecedores/", json=FORNECEDOR)
    assert resposta.status_code == 201
    assert resposta.json()["nome"] == "Distribuidora Alfa"
    assert resposta.json()["ativo"] is True


def test_cnpj_unico(client):
    client.post("/fornecedores/", json=FORNECEDOR)
    resposta = client.post("/fornecedores/", json=FORNECEDOR)
    assert resposta.status_code == 409
    assert resposta.json() == {"detail": "CNPJ já cadastrado"}


def test_buscar_fornecedor(client):
    resposta = client.post("/fornecedores/", json=FORNECEDOR)
    fornecedor_id = resposta.json()["id"]
    resposta = client.get(f"/fornecedores/{fornecedor_id}")
    assert resposta.status_code == 200
    assert resposta.json()["nome"] == "Distribuidora Alfa"


def test_buscar_fornecedor_inexistente(client):
    resposta = client.get("/fornecedores/999")
    assert resposta.status_code == 404
    assert resposta.json() == {"detail": "Fornecedor não encontrado"}



def test_delete_inativar_fornecedor(client):
    resposta = client.post("/fornecedores/", json=FORNECEDOR)
    fornecedor_id = resposta.json()["id"]

    resposta = client.delete(f"/fornecedores/{fornecedor_id}")
    assert resposta.status_code == 204

    assert client.get("/fornecedores/").json() == []

    resposta = client.get(f"/fornecedores/{fornecedor_id}")
    assert resposta.status_code == 200
    assert resposta.json()["ativo"] is False


def test_patch_atualizar_fornecedor(client):
    resposta = client.post("/fornecedores/", json=FORNECEDOR)
    fornecedor_id = resposta.json()["id"]

    resposta = client.patch(f"/fornecedores/{fornecedor_id}", json={"telefone": "1234"})
    assert resposta.status_code == 200
    assert resposta.json()["telefone"] == "1234"
    assert resposta.json()["nome"] == "Distribuidora Alfa"