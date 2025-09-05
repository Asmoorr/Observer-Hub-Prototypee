import uvicorn
from fastapi import FastAPI, Request, Header, HTTPException

from src.observerhub.app.api.github_webhook import handle_github_webhook

app = FastAPI()


@app.post("/webhook/github")
async def github_webhook(request: Request, x_hub_signature_256: str | None = Header(None)):
    raw = await request.body()
    headers = {"X-Hub-Signature-256": x_hub_signature_256}
    ok, info = await handle_github_webhook(raw, headers)
    if not ok:
        raise HTTPException(status_code=400, detail=info)
    return {"status": "ok", "info": info}


if __name__ == "__main__":
    uvicorn.run("main:app", host="localhost", port=8000, reload=True)
