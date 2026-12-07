import pytest


@pytest.fixture
def produto_id(client, categoria_id):
    resposta = client.post(
        "/produtos/",
        json={
            "sku": "REF-001",
            "nome": "Refrigerante 2L",
            "preco_custo": "5.00",
            "preco_venda": "9.50",
            "categoria_id": categoria_id,
            "estoque_minimo": 5,
        },
    )
    return resposta.json()["id"]


def movimentar(client, produto_id, tipo, quantidade, motivo=None):
    dados = {"produto_id": produto_id, "tipo": tipo, "quantidade": quantidade}
    if motivo:
        dados["motivo"] = motivo
    return client.post("/movimentacoes/", json=dados)


def saldo(client, produto_id):
    return client.get(f"/produtos/{produto_id}").json()["estoque_atual"]


def test_entrada_aumenta_o_saldo(client, produto_id):
    resposta = movimentar(client, produto_id, "ENTRADA", 10)
    assert resposta.status_code == 201
    corpo = resposta.json()
    assert corpo["saldo_anterior"] == 0
    assert corpo["saldo_posterior"] == 10
    assert corpo["origem"] == "MANUAL"
    assert saldo(client, produto_id) == 10


def test_saida_maior_que_o_saldo_nao_grava_nada(client, produto_id):
    movimentar(client, produto_id, "ENTRADA", 10)

    resposta = movimentar(client, produto_id, "SAIDA", 20)
    assert resposta.status_code == 409
    assert "Saldo insuficiente" in resposta.json()["detail"]

    assert saldo(client, produto_id) == 10
    historico = client.get("/movimentacoes/", params={"produto_id": produto_id}).json()
    assert len(historico) == 1


def test_saida_diminui_o_saldo(client, produto_id):
    movimentar(client, produto_id, "ENTRADA", 10)

    resposta = movimentar(client, produto_id, "SAIDA", 3)
    assert resposta.status_code == 201
    corpo = resposta.json()
    assert corpo["saldo_anterior"] == 10
    assert corpo["saldo_posterior"] == 7
    assert corpo["origem"] == "MANUAL"
    assert saldo(client, produto_id) == 7


def test_saida_igual_ao_saldo_zera_o_estoque(client, produto_id):
    movimentar(client, produto_id, "ENTRADA", 5)

    resposta = movimentar(client, produto_id, "SAIDA", 5)
    assert resposta.status_code == 201
    corpo = resposta.json()
    assert corpo["saldo_anterior"] == 5
    assert corpo["saldo_posterior"] == 0
    assert corpo["origem"] == "MANUAL"
    assert saldo(client, produto_id) == 0


def test_quantidade_um_e_aceita(client, produto_id):
    resposta = movimentar(client, produto_id, "ENTRADA", 1)
    assert resposta.status_code == 201
    assert saldo(client, produto_id) == 1


def test_ajuste_define_o_saldo(client, produto_id):
    movimentar(client, produto_id, "ENTRADA", 10)

    resposta = movimentar(client, produto_id, "AJUSTE", 4, motivo="Inventário")
    assert resposta.status_code == 201
    corpo = resposta.json()
    assert corpo["saldo_anterior"] == 10
    assert corpo["saldo_posterior"] == 4
    assert corpo["motivo"] == "Inventário"
    assert corpo["tipo"] == "AJUSTE"
    assert saldo(client, produto_id) == 4

    resposta = movimentar(client, produto_id, "AJUSTE", 2, motivo="Correção de erro")
    assert resposta.status_code == 201
    corpo = resposta.json()
    assert corpo["saldo_anterior"] == 4
    assert corpo["saldo_posterior"] == 2
    assert corpo["motivo"] == "Correção de erro"
    assert corpo["tipo"] == "AJUSTE"
    assert saldo(client, produto_id) == 2


@pytest.mark.parametrize("motivo", [None, "   "])
def test_ajuste_sem_motivo_rejeita(client, produto_id, motivo):
    movimentar(client, produto_id, "ENTRADA", 5)

    resposta = movimentar(client, produto_id, "AJUSTE", 5, motivo=motivo)
    assert resposta.status_code == 422
    assert "motivo" in resposta.json()["detail"][0]["msg"]
    assert saldo(client, produto_id) == 5


@pytest.mark.parametrize("tipo", ["ENTRADA", "SAIDA"])
@pytest.mark.parametrize("quantidade", [0, -5, 1.5, "dez"])
def test_quantidade_invalida_em_entrada_e_saida(client, produto_id, tipo, quantidade):
    resposta = movimentar(client, produto_id, tipo, quantidade)
    assert resposta.status_code == 422
    assert client.get("/movimentacoes/").json() == []


def test_tipo_invalido_rejeita(client, produto_id):
    resposta = movimentar(client, produto_id, "TRANSFERENCIA", 5)
    assert resposta.status_code == 422
    assert "tipo" in resposta.json()["detail"][0]["loc"]


def test_produto_inexistente_rejeita(client):
    resposta = movimentar(client, 9999, "ENTRADA", 5)
    assert resposta.status_code == 422
    assert "Produto não encontrado" in resposta.json()["detail"]


def test_produto_inativo(client, produto_id):
    client.patch(f"/produtos/{produto_id}", json={"ativo": False})

    resposta = movimentar(client, produto_id, "ENTRADA", 5)
    assert resposta.status_code == 422
    assert "inativo" in resposta.json()["detail"]


def test_historico_filtrado_e_ordenado(client, produto_id, categoria_id):
    outro_id = client.post(
        "/produtos/",
        json={
            "sku": "LMP-001",
            "nome": "Detergente",
            "preco_custo": "2.00",
            "preco_venda": "4.00",
            "categoria_id": categoria_id,
        },
    ).json()["id"]

    movimentar(client, produto_id, "ENTRADA", 10)
    movimentar(client, outro_id, "ENTRADA", 7)
    movimentar(client, produto_id, "SAIDA", 3)
    movimentar(client, produto_id, "AJUSTE", 5, motivo="Inventário")

    resposta = client.get("/movimentacoes/", params={"produto_id": produto_id})
    historico = resposta.json()
    assert [m["tipo"] for m in historico] == ["AJUSTE", "SAIDA", "ENTRADA"]
    assert all(m["produto_id"] == produto_id for m in historico)


def test_filtro_por_tipo(client, produto_id):
    movimentar(client, produto_id, "ENTRADA", 10)
    movimentar(client, produto_id, "SAIDA", 3)
    movimentar(client, produto_id, "AJUSTE", 5, motivo="Inventário")

    resposta = client.get(
        "/movimentacoes/", params={"produto_id": produto_id, "tipo": "SAIDA"}
    )
    assert resposta.status_code == 200
    historico = resposta.json()
    assert len(historico) == 1
    assert historico[0]["tipo"] == "SAIDA"


def test_buscar_movimentacao(client, produto_id):
    criada = movimentar(client, produto_id, "ENTRADA", 10).json()

    resposta = client.get(f"/movimentacoes/{criada['id']}")
    assert resposta.status_code == 200
    corpo = resposta.json()
    assert corpo["id"] == criada["id"]
    assert corpo["tipo"] == "ENTRADA"
    assert corpo["saldo_posterior"] == 10


def test_buscar_movimentacao_inexistente(client):
    resposta = client.get("/movimentacoes/9999")
    assert resposta.status_code == 404
    assert "Movimentação não encontrada" in resposta.json()["detail"]


@pytest.mark.parametrize("metodo", ["put", "patch", "delete"])
def test_movimentacao_e_imutavel(client, produto_id, metodo):
    movimentacao_id = movimentar(client, produto_id, "ENTRADA", 10).json()["id"]

    resposta = client.request(metodo, f"/movimentacoes/{movimentacao_id}")
    assert resposta.status_code == 405
    assert saldo(client, produto_id) == 10


def test_origem_nao_pode_ser_forjada(client, produto_id):
    resposta = client.post(
        "/movimentacoes/",
        json={
            "produto_id": produto_id,
            "tipo": "ENTRADA",
            "quantidade": 5,
            "origem": "VENDA",
            "origem_id": 1,
        },
    )
    assert resposta.status_code == 201
    assert resposta.json()["origem"] == "MANUAL"
    assert resposta.json()["origem_id"] is None



def test_saldo_bate_com_o_historico(client, produto_id):
    movimentar(client, produto_id, "ENTRADA", 20)
    movimentar(client, produto_id, "SAIDA", 5)
    movimentar(client, produto_id, "ENTRADA", 3)
    movimentar(client, produto_id, "SAIDA", 8)

    historico = client.get("/movimentacoes/", params={"produto_id": produto_id}).json()
    historico.reverse()  # da mais antiga para a mais recente

    entradas = sum(m["quantidade"] for m in historico if m["tipo"] == "ENTRADA")
    saidas = sum(m["quantidade"] for m in historico if m["tipo"] == "SAIDA")
    assert entradas - saidas == 10
    assert saldo(client, produto_id) == 10

    assert historico[0]["saldo_anterior"] == 0
    for anterior, atual in zip(historico, historico[1:]):
        assert atual["saldo_anterior"] == anterior["saldo_posterior"]


def skus_com_estoque_baixo(client):
    resposta = client.get("/produtos/", params={"estoque_baixo": True})
    return [p["sku"] for p in resposta.json()]


def test_estoque_baixo_acompanha_o_saldo(client, produto_id):
    assert skus_com_estoque_baixo(client) == ["REF-001"]  # saldo 0, mínimo 5

    movimentar(client, produto_id, "ENTRADA", 10)
    assert skus_com_estoque_baixo(client) == []

    movimentar(client, produto_id, "SAIDA", 6)
    assert skus_com_estoque_baixo(client) == ["REF-001"]  # saldo 4, mínimo 5