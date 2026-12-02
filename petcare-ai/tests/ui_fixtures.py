"""Generate temporary, synthetic response fixtures for rendering tests."""
import os,sys,tempfile,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
os.environ.update(PETCARE_DEMO="1",AI_ALLOW_CONTEXT="0",LANGFUSE_PUBLIC_KEY="",LANGFUSE_SECRET_KEY="")
import db
from app import app
from fastapi.testclient import TestClient
with tempfile.TemporaryDirectory() as tmp:
    db.DB=Path(tmp)/"fixtures.db"
    with TestClient(app) as c:
        def switch(role): return c.post("/api/auth/demo",json={"role":role}).json()
        def get(path):
            r=c.get("/api"+path);r.raise_for_status();return r.json()
        config=get("/config")
        u=switch("tutor");p=get("/tutor/pets");detail=get("/tutor/pets/"+p[0]["id"])
        r=c.post("/api/ai/tutor",json={"pet_id":p[0]["id"],"message":"Quando foi o último banho?"},headers={"X-CSRF-Token":u["csrf"]});r.raise_for_status()
        tutor={"user":u["user"],"pets":p,"detail":detail}
        u=switch("vet");p=get("/pro/patients");detail=get("/pro/patients/"+p[0]["id"]);vet={"user":u["user"],"patients":p,"detail":detail,"overview":get("/pro/overview")}
        u=switch("admin");admin={"user":u["user"],"requests":get("/admin/requests"),"metrics":get("/admin/metrics")}
        print(json.dumps({"config":config,"tutor":tutor,"vet":vet,"admin":admin},ensure_ascii=False))
