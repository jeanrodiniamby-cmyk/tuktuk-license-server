import os, json, time, base64
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding

APP_ID = os.getenv("APP_ID", "TukTukManager")

def load_private_key_pem() -> bytes:
    # 1) essaie variable d’environnement (Render plus tard)
    env = os.getenv("PRIVATE_KEY_PEM", "")
    if env.strip():
        return env.encode("utf-8")

    # 2) sinon lit le fichier local (pour tests en CMD)
    path = os.path.join(os.path.dirname(__file__), "private_key.pem")
    if os.path.exists(path):
        with open(path, "rb") as f:
            return f.read()

    return b""


app = FastAPI()


class IssueReq(BaseModel):
    pc_id: str
    # plus tard: on ajoutera ici transaction_id MVola ou ref
    # tx_ref: str


def sign_payload(payload: dict) -> str:
    private_pem = load_private_key_pem()
    if not private_pem.strip():
        raise RuntimeError("Clé privée manquante (PRIVATE_KEY_PEM ou private_key.pem)")

    private_key = serialization.load_pem_private_key(private_pem, password=None)


    data = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    signature = private_key.sign(
        data,
        padding.PKCS1v15(),
        hashes.SHA256()
    )
    return base64.b64encode(signature).decode("utf-8")


@app.get("/health")
def health():
    return {"ok": True, "app": APP_ID}


@app.post("/license/issue")
def issue_license(req: IssueReq):
    pc_id = (req.pc_id or "").strip().upper()
    if not pc_id:
        raise HTTPException(status_code=400, detail="pc_id manquant")

    lic = {
        "app": APP_ID,
        "pc_id": pc_id,
        "plan": "PRO_LIFETIME",
        "issued_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    lic["signature"] = sign_payload(lic)
    return lic
