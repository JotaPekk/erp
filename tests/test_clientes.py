CLIENTE = {"nome": "Daniel Bueno", "cpf_cnpj": "12345678901"}


def test_criar_cliente(client):
    resposta = client.post("/clientes/", json=CLIENTE)
    assert resposta.status_code == 201
    assert resposta.json()["nome"] == "Daniel Bueno"
    assert resposta.json()["ativo"] is True


def test_cpf_cnpj_unico(client):
    client.post("/clientes/", json=CLIENTE)
    resposta = client.post("/clientes/", json=CLIENTE)
    assert resposta.status_code == 409
    assert resposta.json() == {"detail": "CPF/CNPJ já cadastrado"}


def test_buscar_cliente(client):
    resposta = client.post("/clientes/", json=CLIENTE)
    cliente_id = resposta.json()["id"]
    resposta = client.get(f"/clientes/{cliente_id}")
    assert resposta.status_code == 200
    assert resposta.json()["nome"] == "Daniel Bueno"


def test_buscar_cliente_inexistente(client):
    resposta = client.get("/clientes/999")
    assert resposta.status_code == 404
    assert resposta.json() == {"detail": "Cliente não encontrado"}


def test_delete_inativar_cliente(client):
    resposta = client.post("/clientes/", json=CLIENTE)
    cliente_id = resposta.json()["id"]

    resposta = client.delete(f"/clientes/{cliente_id}")
    assert resposta.status_code == 204

    assert client.get("/clientes/").json() == []

    resposta = client.get(f"/clientes/{cliente_id}")
    assert resposta.status_code == 200
    assert resposta.json()["ativo"] is False


def test_patch_atualizar_cliente(client):
    resposta = client.post("/clientes/", json=CLIENTE)
    cliente_id = resposta.json()["id"]

    resposta = client.patch(f"/clientes/{cliente_id}", json={"telefone": "1234"})
    assert resposta.status_code == 200
    assert resposta.json()["telefone"] == "1234"
    assert resposta.json()["nome"] == "Daniel Bueno"


def test_cpf_11_digito_valido(client):
    cliente = {"nome": "Cliente Teste", "cpf_cnpj": "12345678909"}
    resposta = client.post("/clientes/", json=cliente)
    assert resposta.status_code == 201
    assert resposta.json()["cpf_cnpj"] == "12345678909"


def test_cnpj_14_digito_valido(client):
    cliente = {"nome": "Cliente Teste", "cpf_cnpj": "12345678000195"}
    resposta = client.post("/clientes/", json=cliente)
    assert resposta.status_code == 201
    assert resposta.json()["cpf_cnpj"] == "12345678000195"


def test_documento_invalido(client):
    cliente = {"nome": "Cliente Teste", "cpf_cnpj": "123456789000"}
    resposta = client.post("/clientes/", json=cliente)
    assert resposta.status_code == 422
    assert "11 dígitos" in resposta.json()["detail"][0]["msg"]
    assert client.get("/clientes/").json() == []


def test_formatacao_documento(client):
    cliente = {"nome": "Cliente Teste", "cpf_cnpj": "123.456.789-09"}
    resposta = client.post("/clientes/", json=cliente)
    assert resposta.status_code == 201
    assert resposta.json()["cpf_cnpj"] == "12345678909"


def test_patch_nome_null_invalido(client):
    cliente_id = client.post("/clientes/", json=CLIENTE).json()["id"]

    resposta = client.patch(f"/clientes/{cliente_id}", json={"nome": None})
    assert resposta.status_code == 422
    assert "não pode ser nulo" in resposta.json()["detail"][0]["msg"]


def test_encontrar_cliente_ignorando_maiusculas_minusculas(client):
    cliente = {"nome": "Cliente Teste", "cpf_cnpj": "12345678909"}
    client.post("/clientes/", json=cliente)

    resposta = client.get("/clientes/", params={"nome": "cliente teste"})
    assert resposta.status_code == 200
    assert len(resposta.json()) == 1
    assert resposta.json()[0]["nome"] == "Cliente Teste"


def test_cpf_duplicado_com_formatacao_diferente(client):
    client.post("/clientes/", json={"nome": "Cliente A", "cpf_cnpj": "12345678909"})
    resposta = client.post(
        "/clientes/", json={"nome": "Cliente B", "cpf_cnpj": "123.456.789-09"}
    )
    assert resposta.status_code == 409


def test_cpf_e_cnpj_coexistem(client):
    client.post("/clientes/", json={"nome": "Pessoa", "cpf_cnpj": "12345678909"})
    client.post("/clientes/", json={"nome": "Empresa", "cpf_cnpj": "12345678000195"})
    resposta = client.get("/clientes/")
    assert len(resposta.json()) == 2