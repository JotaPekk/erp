from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from app.routers import fornecedores
from app.database import Base, engine
from app import models
from app.routers import categorias
from app.routers import produtos
from app.routers import clientes
from app.routers import movimentacoes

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