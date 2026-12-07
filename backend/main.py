from fastapi import FastAPI
app = FastAPI(title="KVITOK API")

@app.get("/health")
def health():
    return {"status": "ok", "message": "Hello, KVITOK!"}
