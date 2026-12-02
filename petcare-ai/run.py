"""Local launcher. Demo and regular databases are deliberately separate."""
import argparse, os
from pathlib import Path
def load_env():
    for line in Path(__file__).with_name(".env").read_text(encoding="utf-8-sig").splitlines() if Path(__file__).with_name(".env").exists() else []:
        line=line.strip()
        if not line or line.startswith("#") or "=" not in line:continue
        key,val=line.split("=",1)
        os.environ.setdefault(key.strip(),val.strip().strip('"').strip("'"))
def main():
    load_env()
    p=argparse.ArgumentParser(description="PetCare AI 2.0")
    p.add_argument("--demo",action="store_true",help="Banco sintético, troca de perfis local.")
    p.add_argument("--port",type=int,default=8000)
    args=p.parse_args()
    os.environ["PETCARE_DEMO"]="1" if args.demo else "0"
    if args.demo:
        if os.getenv("VERCEL") == "1" or os.getenv("PETCARE_ENV", "").strip().lower() == "production":
            p.error("O modo de demonstração só pode ser iniciado no ambiente local.")
        os.environ.pop("DATABASE_URL", None)
        os.environ["PETCARE_DB"]=str(Path(__file__).parent/"data"/"demo.sqlite3")
    else:
        os.environ.setdefault("PETCARE_DB",str(Path(__file__).parent/"data"/"petcare.sqlite3"))
    print("PetCare AI — "+("demonstração sintética" if args.demo else "site local")+" — http://127.0.0.1:"+str(args.port))
    import uvicorn
    uvicorn.run("app:app",host="127.0.0.1",port=args.port,log_level="info",access_log=False)
if __name__=="__main__":main()
