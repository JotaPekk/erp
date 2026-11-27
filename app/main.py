from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

app = FastAPI(title="ERP")

@app.get("/health")
def health():
    return {"status": "ok"}

app.mount("/", StaticFiles(directory="static", html=True), name="static")