# ERP

ERP simples feito com FastAPI para praticar modelagem de dados, regras de negócio e testes automatizados. Projeto de portfólio, em desenvolvimento.

## Stack

- Python, FastAPI, SQLAlchemy, Pydantic
- SQLite no desenvolvimento (PostgreSQL previsto para o deploy)
- pytest para os testes
- Front-end simples em HTML, CSS e JavaScript (previsto)

## Como rodar

```powershell
git clone https://github.com/JotaPekk/erp
cd erp-portfolio
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python -m uvicorn app.main:app --reload
```

Documentação interativa em `http://127.0.0.1:8000/docs`.

## Testes

```powershell
pytest
```

Os testes usam um banco SQLite em memória, separado do banco de desenvolvimento.

## Estrutura

```
app/
  models/      tabelas (SQLAlchemy)
  schemas/     validação de entrada e saída (Pydantic)
  routers/     rotas HTTP
  services/    regras de negócio
static/        front-end
tests/         testes automatizados
```

## Regras de negócio já implementadas

- Nada é apagado: `DELETE` apenas inativa o registro, preservando o histórico.
- CNPJ de fornecedor e CPF/CNPJ de cliente são únicos e guardados só com números.
- SKU de produto é único e normalizado (sem espaços, em maiúsculas).
- Preços usam `Decimal` e não aceitam valor negativo.
- O saldo de estoque não é editável diretamente em produtos.
- Produto só pode usar categoria e fornecedor ativos.
- Categoria ou fornecedor com produtos ativos não pode ser inativado (409).
- Produto inativo só volta a ficar ativo se a categoria e o fornecedor também estiverem ativos.
- O saldo de estoque só muda por movimentações (ENTRADA, SAIDA ou AJUSTE), nunca por edição direta do produto.
- Saída maior que o saldo retorna 409 e não grava nada.
- Cada movimentação guarda o saldo anterior e o posterior, tornando o histórico auditável.
- Movimentações são imutáveis: erro de lançamento se corrige com um ajuste.
- Saldo e movimentação são gravados na mesma transação.
- A origem da movimentação (manual, venda ou compra) é definida pelo servidor, não pelo cliente.

## Roadmap

- [x] Estrutura do projeto e testes
- [x] Cadastros: fornecedores, categorias, produtos e clientes
- [x] Estoque: movimentações, saldo e histórico
- [ ] Vendas
- [ ] Compras
- [ ] Financeiro: contas a pagar e a receber
- [ ] Front-end
- [ ] Dashboard, deploy e diagrama do banco