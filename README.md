# ERP

ERP simples feito com FastAPI para praticar modelagem de dados, regras de negócio e testes automatizados. Projeto de portfólio, em desenvolvimento.

## Stack

- Python, FastAPI, SQLAlchemy, Pydantic
- SQLite no desenvolvimento (PostgreSQL previsto para o deploy)
- pytest para os testes
- Front-end simples em HTML, CSS e JavaScript (previsto)

## Como rodar

```powershell
git clone https://github.com/JotaPekk/erp.git
cd erp
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python -m uvicorn app.main:app --reload
```

Documentação interativa em `http://127.0.0.1:8000/docs`.

## Testes

```powershell
python -m pytest
```

Os testes usam um banco SQLite em memória, separado do banco de desenvolvimento.

## Arquitetura em módulos

Cada área do ERP é um módulo em `app/modules/`, com a mesma organização interna:

```
app/
  modules/
    cadastros/   fornecedores, clientes, categorias e produtos
    estoque/     movimentações e saldo
    vendas/      pedidos, confirmação e cancelamento
      models/      tabelas (SQLAlchemy)
      schemas/     validação de entrada e saída (Pydantic)
      routers/     rotas HTTP
      services/    regras de negócio
  config.py        configuração (variáveis de ambiente)
  database.py      conexão com o banco
  main.py          criação do app
static/            front-end
tests/             testes automatizados
```

Regras da arquitetura:

- A dependência só vai para baixo: estoque usa cadastros, vendas usa cadastros e estoque, e nunca o contrário.
- Um módulo usa apenas os `services` (e os models) de outro, nunca os routers.
- Cada tabela tem um módulo dono. O saldo do produto só é alterado pelo módulo de estoque.
- Os routers são finos: validam a entrada, chamam o service e fecham a transação.

## Endpoints

| Módulo | Rotas | Observações |
|---|---|---|
| Sistema | `GET /health` | verificação de funcionamento |
| Cadastros | `/fornecedores`, `/clientes`, `/categorias`, `/produtos` | CRUD com inativação, listagem paginada e filtros |
| Estoque | `POST /movimentacoes`, `GET /movimentacoes`, `GET /movimentacoes/{id}` | histórico filtrável por produto e tipo; sem edição nem exclusão |
| Vendas | `POST /vendas`, `GET /vendas`, `GET /vendas/{id}`, `POST /vendas/{id}/confirmar`, `POST /vendas/{id}/cancelar` | pedido com itens; listagem paginada filtrável por status e cliente |

## Regras de negócio já implementadas

**Cadastros**

- Nada é apagado: `DELETE` apenas inativa o registro, preservando o histórico.
- CNPJ de fornecedor e CPF/CNPJ de cliente são únicos e guardados só com números.
- SKU de produto é único e normalizado (sem espaços, em maiúsculas).
- Preços usam `Decimal` e não aceitam valor negativo.
- Produto só pode usar categoria e fornecedor ativos.
- Categoria ou fornecedor com produtos ativos não pode ser inativado (409).
- Produto inativo só volta a ficar ativo se a categoria e o fornecedor também estiverem ativos.

**Estoque**

- O saldo do produto só muda por movimentações (ENTRADA, SAIDA ou AJUSTE), nunca por edição direta.
- Saída maior que o saldo retorna 409 e não grava nada.
- AJUSTE define o saldo e exige um motivo.
- Cada movimentação guarda o saldo anterior e o posterior, tornando o histórico auditável.
- Movimentações são imutáveis: erro de lançamento se corrige com um ajuste.
- Saldo e movimentação são gravados na mesma transação.
- A origem da movimentação (manual, venda ou compra) é definida pelo servidor, não pelo cliente.

**Vendas**

- O pedido nasce ABERTO e não mexe no estoque.
- O preço de cada item é copiado do produto na criação do pedido e não muda depois.
- O total é calculado pelo servidor.
- Cliente é opcional; se informado, precisa estar ativo. Produtos do pedido precisam estar ativos e não podem se repetir.
- Confirmar dá baixa no estoque de todos os itens, com origem VENDA, na mesma transação. Se um item não tem saldo, nada é gravado (409).
- Cancelar um pedido ABERTO não mexe no estoque; cancelar um CONFIRMADO estorna todos os itens com uma ENTRADA.
- Pedido já confirmado não pode ser confirmado de novo, e pedido cancelado não pode ser confirmado nem cancelado de novo (409).
- O estorno do cancelamento funciona mesmo que o produto tenha sido inativado depois da venda.

## Roadmap

- [x] Estrutura do projeto e testes
- [x] Cadastros: fornecedores, categorias, produtos e clientes
- [x] Estoque: movimentações, saldo e histórico
- [x] Organização em módulos
- [x] Vendas: pedido, confirmação com baixa de estoque e cancelamento com estorno
- [ ] Compras: pedido ao fornecedor com entrada de estoque
- [ ] Financeiro: contas a pagar e a receber
- [ ] PDV: venda rápida reaproveitando o módulo de vendas
- [ ] Front-end
- [ ] Dashboard, deploy com PostgreSQL e diagrama do banco