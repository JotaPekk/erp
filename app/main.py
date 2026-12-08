from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app import modules  # noqa: F401
from app.database import Base, engine
from app.modules.cadastros.routers import categorias, clientes, fornecedores, produtos
from app.modules.estoque.routers import movimentacoes

app = FastAPI(title="ERP")


@app.get("/health")
def health():
    return {"status": "ok"}


app.include_router(categorias.router)
app.include_router(fornecedores.router)
app.include_router(produtos.router)
app.include_router(clientes.router)
app.include_router(movimentacoes.router)

Base.metadata.create_all(bind=engine)

app.mount("/", StaticFiles(directory="static", html=True), name="static")