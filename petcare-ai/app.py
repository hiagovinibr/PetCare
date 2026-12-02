"""PetCare AI web application and API."""
from fastapi import FastAPI, Request, Response, HTTPException
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.exceptions import RequestValidationError
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field
from pathlib import Path
from datetime import date, datetime, timedelta, timezone
from contextlib import asynccontextmanager
from collections import defaultdict, deque
from threading import Lock
import os, re, secrets, hashlib, hmac, time, base64, binascii, struct, json, smtplib, io, zipfile
from email.message import EmailMessage
from ssl import create_default_context
from typing import Literal
import logging
import httpx
import db as store
from db import db,row,rows,uid,now,today,days_from,audit,password_hash,verify_password,token_hash
import ai

ROOT=Path(__file__).parent
LOG = logging.getLogger(__name__)
def hosted():
    return os.getenv("VERCEL") == "1" or os.getenv("PETCARE_ENV", "").strip().lower() == "production"

def DEMO():
    return os.getenv("PETCARE_DEMO") == "1" and not hosted() and not store.using_postgres()

def secure_cookies():
    return hosted() or os.getenv("PETCARE_SECURE_COOKIE") == "1"

def max_pdf_mb():
    return 3 if hosted() else 4

COOKIE="petcare_session"
DUMMY_HASH=password_hash(secrets.token_urlsafe(24))
UFS=set("AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO".split())
@asynccontextmanager
async def life(app):
    store.init()
    if DEMO():store.seed_demo()
    yield
    lf=ai.client()
    if lf:
        try:lf.flush()
        except Exception:pass
app=FastAPI(title="PetCare AI",version="2.1.0",docs_url=None,redoc_url=None,openapi_url=None,lifespan=life)
@app.exception_handler(RequestValidationError)
async def safe_validation(request, exc):
    return JSONResponse({"detail":[{"loc":e["loc"],"msg":e["msg"]} for e in exc.errors()]},422)
app.mount("/static",StaticFiles(directory=ROOT/"static"),name="static")

limits=defaultdict(deque); limit_lock=Lock()
def throttle(key,max_count=10,seconds=60):
    if store.using_postgres():
        timestamp = int(time.time())
        with db(True) as con:
            con.execute("DELETE FROM request_limits WHERE expires<=?", (timestamp,))
            limit = row(con, """
                INSERT INTO request_limits(key,count,expires) VALUES(?,1,?)
                ON CONFLICT(key) DO UPDATE SET count=request_limits.count+1
                RETURNING count
            """, (token_hash(key), timestamp + seconds))
            if limit["count"] > max_count:
                err(429, "Muitas tentativas. Aguarde um pouco.")
        return
    t=time.monotonic()
    with limit_lock:
        if len(limits)>5000:
            for k in list(limits):
                if not limits[k] or t-limits[k][-1]>86400:limits.pop(k,None)
            if len(limits)>5000:raise HTTPException(429,"Aguarde antes de tentar novamente.")
        q=limits[key]
        while q and q[0]<t-seconds:q.popleft()
        if len(q)>=max_count:raise HTTPException(429,"Muitas tentativas. Aguarde um pouco.")
        q.append(t)
def ip(req):
    if os.getenv("VERCEL") == "1":
        forwarded = req.headers.get("x-vercel-forwarded-for", "").split(",")[0].strip()
        if forwarded:
            return forwarded
    return req.client.host if req.client else "local"
def err(code,msg):raise HTTPException(code,msg)
@app.middleware("http")
async def protections(request, call_next):
    path=request.url.path
    if request.method not in ("GET","HEAD","OPTIONS"):
        origin=request.headers.get("origin")
        if origin:
            # Browser cross-site mutations are rejected; explicit reverse-proxy origin supported.
            fallback = f"https://{request.url.netloc}" if secure_cookies() else str(request.base_url)
            allowed=os.getenv("PETCARE_ORIGIN") or fallback
            if origin.rstrip("/")!=allowed.rstrip("/"):return JSONResponse({"detail":"Origem não autorizada."},403)
        if path.startswith("/api/") and "application/json" not in request.headers.get("content-type",""):
            return JSONResponse({"detail":"Envie JSON."},415)
        try:
            if request.headers.get("content-length") is None:return JSONResponse({"detail":"Tamanho do conteúdo obrigatório."},411)
            length=int(request.headers.get("content-length","0"))
            if length>6_100_000:return JSONResponse({"detail":"Arquivo muito grande."},413)
        except ValueError:return JSONResponse({"detail":"Tamanho inválido."},400)
        # Read and cap body even if Transfer-Encoding is chunked.
        body=await request.body()
        if len(body)>6_100_000:return JSONResponse({"detail":"Arquivo muito grande."},413)
    response=await call_next(request)
    response.headers["X-Content-Type-Options"]="nosniff"
    response.headers["X-Frame-Options"]="DENY"
    response.headers["Referrer-Policy"]="no-referrer"
    response.headers["Permissions-Policy"]="camera=(), microphone=(), geolocation=()"
    response.headers["Content-Security-Policy"]="default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"
    if path.startswith("/api/"):response.headers["Cache-Control"]="no-store"
    if secure_cookies():response.headers["Strict-Transport-Security"]="max-age=31536000"
    return response
@app.get("/")
def home():return FileResponse(ROOT/"static/index.html",headers={"Cache-Control":"no-cache"})

class Strict(BaseModel):
    model_config=ConfigDict(extra="forbid",str_strip_whitespace=True)
class Login(Strict):
    email:str=Field(min_length=3,max_length=254);password:str=Field(min_length=1,max_length=128);otp:str=Field(default="",max_length=12)
class Register(Strict):
    name:str=Field(min_length=2,max_length=100);email:str=Field(min_length=3,max_length=254);password:str=Field(min_length=12,max_length=128)
    role:str;crm:str=Field(default="",max_length=40);uf:str=Field(default="",max_length=2);company:str=Field(default="",max_length=120);cnpj:str=Field(default="",max_length=25)
class Verify(Strict):
    code:str=Field(min_length=10,max_length=200)
class EmailInput(Strict):
    email: str = Field(min_length=3, max_length=254)
class ResetPassword(EmailInput):
    code: str = Field(min_length=10, max_length=200)
    password: str = Field(min_length=12, max_length=128)
class Otp(Strict):
    code:str=Field(min_length=6,max_length=6)
class DemoLogin(Strict):
    role:str
class Pet(Strict):
    name:str=Field(min_length=1,max_length=50);species:str;breed:str=Field(default="",max_length=70);birthdate:str|None=None;sex:str=Field(default="",max_length=20)
    weight:float|None=Field(default=None,gt=0,le=150);color:str=Field(default="",max_length=40);notes:str=Field(default="",max_length=1000)
class Event(Strict):
    type:str;occurred_on:str;notes:str=Field(default="",max_length=1200)
class Task(Strict):
    title:str=Field(min_length=1,max_length=120);type:str;due_on:str
class Share(Strict):
    clinic_id:str;purpose:str=Field(min_length=3,max_length=200);duration:int=Field(ge=1,le=365);scope:str="routine"
class Appointment(Strict):
    pet_id:str;title:str=Field(min_length=1,max_length=120);scheduled_at:str;notes:str=Field(default="",max_length=500)
class AppointmentStatus(Strict):
    status:str
class Encounter(Strict):
    pet_id:str;occurred_on:str;complaint:str=Field(default="",max_length=2000);observations:str=Field(default="",max_length=3000)
    weight:float|None=Field(default=None,gt=0,le=150);weight_unit:str=Field(default="",max_length=8);plan:str=Field(default="",max_length=2500);professional_notes:str=Field(default="",max_length=3000)
    version:int|None=None
class Finalize(Strict):
    version:int=Field(ge=1);summary:str=Field(min_length=1,max_length=2000)
class Amendment(Strict):
    body:str=Field(min_length=3,max_length=3000)
class Prevention(Strict):
    kind:str;product:str=Field(min_length=1,max_length=120);lot:str=Field(default="",max_length=80);applied_on:str;next_on:str|None=None;notes:str=Field(default="",max_length=1500)
class Treatment(Strict):
    name:str=Field(min_length=1,max_length=100);dose:str=Field(min_length=1,max_length=120);instructions:str=Field(min_length=1,max_length=1200);start_on:str;end_on:str|None=None
class Document(Strict):
    title:str=Field(min_length=1,max_length=120);kind:str;body:str=Field(default="",max_length=8000);filename:str=Field(default="",max_length=140);attachment:str=Field(default="",max_length=5_600_000)
class Publish(Strict):
    published:bool
class CopyRequest(Strict):
    clinic_id:str
class CopyReview(Strict):
    status:str;reason:str=Field(default="",max_length=800)
class ReviewAccount(Strict):
    decision:str;clinic_id:str|None=None
class ChatTurn(Strict):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=4000)
class Chat(Strict):
    pet_id: str | None = Field(default=None, max_length=80)
    message: str = Field(min_length=1, max_length=1000)
    scope: Literal["general", "routine"] | None = None
    history: list[ChatTurn] = Field(default_factory=list, max_length=6)
class Confirm(Strict):
    type:str;occurred_on:str
class Empty(Strict):pass

def date_ok(s,past=False):
    try:
        if not s or not re.fullmatch(r"\d{4}-\d{2}-\d{2}",s):raise ValueError()
        d=date.fromisoformat(s)
        if d.year<1990 or d.year>2100 or (past and s>today()):raise ValueError()
        return s
    except (ValueError,TypeError):err(422,"Data inválida ou fora do intervalo permitido.")
def datetime_ok(s):
    try:
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}",s):raise ValueError()
        d=datetime.fromisoformat(s)
        if d.year<1990 or d.year>2100:raise ValueError()
        return d.isoformat(timespec="minutes")
    except (ValueError,TypeError):err(422,"Data/hora inválida.")
def kind_ok(s):
    if s not in ai.KINDS:err(422,"Tipo de cuidado inválido.")
    return s
def valid_email(s):
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+",s):err(422,"E-mail inválido.")
    return s.lower()
def safe_user(u):return {k:u.get(k) for k in ["id","email","name","role","verified","crm","uf","clinic_id","clinic_name","status","mfa_enabled","demo"]}
def actor(req,con,role=None,ready=True):
    raw=req.cookies.get(COOKIE)
    if not raw:err(401,"Entre na sua conta.")
    u=row(con,"SELECT u.*, s.csrf,s.mfa_ok,s.expires_at,c.name AS clinic_name,c.status AS clinic_status FROM sessions s JOIN users u ON u.id=s.user_id LEFT JOIN clinics c ON c.id=u.clinic_id WHERE s.token_hash=?",(token_hash(raw),))
    if not u or u["expires_at"]<=now() or u["status"] in ("suspended","rejected") or (u["demo"] and not DEMO()):err(401,"Sessão expirada ou não autorizada.")
    if req.method not in ("GET","HEAD","OPTIONS") and not hmac.compare_digest(req.headers.get("x-csrf-token",""),u["csrf"]):err(403,"Sessão sem autorização para alterar dados.")
    if role and u["role"]!=role:err(403,"Você não tem permissão para este recurso.")
    if ready:
        if not u["verified"]:err(403,"Confirme seu e-mail.")
        if u["status"]!="active":err(403,"Conta em verificação.")
        if u["role"]=="vet" and u["clinic_status"]!="verified":err(403,"Clínica em verificação.")
        if u["role"] in ("vet","admin") and not u["demo"] and (not u["mfa_enabled"] or not u["mfa_ok"]):err(403,"Configure ou confirme a autenticação de dois fatores.")
    return u
def create_session(con,u,response,mfa_ok=False):
    raw=secrets.token_urlsafe(40);csrf=secrets.token_urlsafe(32)
    con.execute("DELETE FROM sessions WHERE expires_at<=?",(now(),))
    con.execute("INSERT INTO sessions VALUES(?,?,?,?,?)",(token_hash(raw),u["id"],csrf,days_from(1),int(mfa_ok)))
    response.set_cookie(COOKIE,raw,max_age=86400,httponly=True,secure=secure_cookies(),samesite="strict",path="/")
    return {"user":safe_user(u),"csrf":csrf}
def otp_counter(secret,code,last):
    try:
        key=base64.b32decode(secret+"="*((8-len(secret)%8)%8),casefold=True)
        current=int(time.time()//30)
        for count in (current,current-1,current+1):
            if count<=last:continue
            digest=hmac.new(key,struct.pack(">Q",count),hashlib.sha1).digest(); off=digest[-1]&15
            expected=str((struct.unpack(">I",digest[off:off+4])[0]&0x7fffffff)%1000000).zfill(6)
            if hmac.compare_digest(expected,code):return count
    except (ValueError,TypeError,binascii.Error):pass
    return None
def mail_configuration():
    smtp_sender = os.getenv("SMTP_FROM", "").strip()
    resend_sender = os.getenv("RESEND_FROM", "").strip() or smtp_sender
    if os.getenv("RESEND_API_KEY", "").strip() and resend_sender:
        return "resend", resend_sender
    if os.getenv("SMTP_HOST", "").strip() and (smtp_sender or not hosted()):
        return "smtp", smtp_sender or "petcare@localhost"
    return None

def local_verification():
    return not hosted() and not mail_configuration() and os.getenv("PETCARE_LOCAL_VERIFICATION", "1") == "1"

def code_expiring_in(minutes):
    return (datetime.now(timezone.utc) + timedelta(minutes=minutes)).isoformat(timespec="seconds")

def email_code(email, code, *, reset=False):
    config = mail_configuration()
    if not config:
        if not local_verification():
            err(503, "O envio de e-mail está temporariamente indisponível.")
        label = "recuperação" if reset else "verificação"
        print(f"PetCare: código local de {label} para {email}: {code}", flush=True)
        return "terminal"

    provider, sender = config
    subject = "Redefina sua senha no PetCare" if reset else "Confirme seu e-mail no PetCare"
    screen = "redefinição de senha" if reset else "confirmação de e-mail"
    minutes = 20 if reset else 30
    message = f"Copie o código abaixo na tela de {screen}. Ele expira em {minutes} minutos.\n\n{code}"
    try:
        if provider == "resend":
            response = httpx.post(
                "https://api.resend.com/emails", timeout=8,
                headers={"Authorization": "Bearer " + os.environ["RESEND_API_KEY"].strip()},
                json={"from": sender, "to": [email], "subject": subject, "text": message},
            )
            response.raise_for_status()
            return "email"
        m=EmailMessage();m["Subject"]=subject;m["From"]=sender;m["To"]=email
        m.set_content(message)
        with smtplib.SMTP(os.environ["SMTP_HOST"].strip(),int(os.getenv("SMTP_PORT","587")),timeout=8) as smtp:
            smtp.starttls(context=create_default_context())
            if os.getenv("SMTP_USER"):smtp.login(os.environ["SMTP_USER"],os.environ["SMTP_PASSWORD"])
            smtp.send_message(m)
        return "email"
    except httpx.HTTPStatusError as exc:
        LOG.warning("Provedor de e-mail %s rejeitou o envio (HTTP %s).", provider, exc.response.status_code)
    except (httpx.HTTPError, OSError, KeyError, ValueError) as exc:
        LOG.warning("Falha de envio pelo provedor de e-mail %s (%s).", provider, type(exc).__name__)
    err(503, "O envio de e-mail falhou. Tente novamente em instantes.")
def owner_pet(con,u,pid):
    p=row(con,"SELECT * FROM pets WHERE id=? AND owner_id=?",(pid,u["id"]))
    if not p:err(404,"Pet não encontrado.")
    return p
def active_grant(con,pid,cid):
    return row(con,"SELECT * FROM grants WHERE pet_id=? AND clinic_id=? AND revoked_at IS NULL AND expires_at>? ORDER BY created_at DESC LIMIT 1",(pid,cid,now()))
def vet_pet(con,u,pid,active=True):
    p=row(con,"SELECT p.*, u.name AS owner_name FROM pets p JOIN users u ON u.id=p.owner_id WHERE p.id=?",(pid,))
    if not p:err(404,"Paciente não encontrado.")
    g=active_grant(con,pid,u["clinic_id"])
    # Historical clinical records remain in the authoring clinic for required retention.
    historical=any(row(con,f"SELECT id FROM {table} WHERE pet_id=? AND clinic_id=? LIMIT 1",(pid,u["clinic_id"])) for table in ("encounters","prevention","treatments","documents","copy_requests"))
    if not g and (active or not historical):err(404,"Paciente não encontrado nesta clínica.")
    if not g:
        # Minimal identifying data for retention/copy workflow; no household notes.
        return {"id":p["id"],"name":p["name"],"species":p["species"],"breed":p["breed"],"owner_name":p["owner_name"],"grant_active":False}
    p.pop("owner_id",None);p["grant_active"]=True;p["grant_scope"]=g["scope"]
    return p
def encounter_scope(con,u,eid,edit=False):
    e=row(con,"SELECT * FROM encounters WHERE id=? AND clinic_id=?",(eid,u["clinic_id"]))
    if not e:err(404,"Atendimento não encontrado.")
    vet_pet(con,u,e["pet_id"],active=edit)
    return e
def record_event(con,u,p,type_,dt,notes="",source="manual"):
    kind_ok(type_);date_ok(dt,True);eid=uid()
    con.execute("INSERT INTO care_events VALUES(?,?,?,?,?,?,?,?)",(eid,p,type_,dt,notes,source,u["id"],now()))
    audit(con,u["id"],"event.create","care_event",eid)
    return eid

@app.get("/api/config")
def config():
    return {
        "demo": DEMO(), "ai_mode": ai.mode(), "ai_sources": ai.knowledge_enabled(),
        "langfuse_configured": bool(os.getenv("LANGFUSE_PUBLIC_KEY") and os.getenv("LANGFUSE_SECRET_KEY")),
        "local_verification": local_verification(), "registration_available": bool(mail_configuration()) or local_verification(),
        "max_pdf_mb": max_pdf_mb(),
    }
@app.post("/api/auth/demo")
def demo(req:Request,res:Response,body:DemoLogin):
    if not DEMO():err(404,"Demonstração desativada.")
    throttle("demo:"+ip(req),40,60)
    mail={"tutor":"tutor@demo.invalid","vet":"vet@demo.invalid","admin":"admin@demo.invalid","other_tutor":"tutor2@demo.invalid","other_vet":"vet2@demo.invalid"}.get(body.role)
    if not mail:err(422,"Perfil inválido.")
    with db(True) as con:
        u=row(con,"SELECT u.*,c.name clinic_name FROM users u LEFT JOIN clinics c ON c.id=u.clinic_id WHERE email=? AND demo=1",(mail,))
        return create_session(con,u,res,True)
@app.post("/api/auth/register",status_code=201)
def register(req:Request,body:Register):
    if DEMO():err(403,"Use o modo regular para criar contas.")
    throttle("register:"+ip(req),8,300)
    email=valid_email(body.email)
    if body.role not in ("tutor","vet"):err(422,"Perfil inválido.")
    if email.endswith("@demo.invalid"):err(422,"Domínio reservado.")
    if len(set(body.password))<5:err(422,"Use uma senha mais variada.")
    if body.role=="vet" and (not body.company or not body.crm or body.uf.upper() not in UFS):err(422,"Informe CRMV, UF e empresa.")
    if not (mail_configuration() or local_verification()):err(503,"Serviço de e-mail indisponível.")
    code=secrets.token_urlsafe(24); user=uid()
    # Mail is sent only to the address submitted for this verification action.
    with db(True) as con:
        if row(con,"SELECT id FROM users WHERE lower(email)=?",(email,)):err(409,"Já existe uma conta com esse e-mail.")
        clinic=None
        if body.role=="vet":
            clinic=uid();con.execute("INSERT INTO clinics VALUES(?,?,?,?,?)",(clinic,body.company,body.cnpj,"pending",now()))
        con.execute("INSERT INTO users(id,email,name,password,role,crm,uf,clinic_id,status,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)",
            (user,email,body.name,password_hash(body.password),body.role,body.crm if clinic else "",body.uf.upper() if clinic else "",clinic,"pending",now()))
        con.execute("INSERT INTO verifications VALUES(?,?,?,?,0)",(uid(),user,token_hash(code),code_expiring_in(30)))
        audit(con,user,"account.register","user",user)
    try:
        delivery = email_code(email, code)
    except HTTPException:
        delivery = "failed"
    return {"ok":True,"delivery":delivery}

def request_auth_code(req, body, *, reset):
    if DEMO():err(403,"Use o modo regular para acessar sua conta.")
    if not (mail_configuration() or local_verification()):err(503,"Serviço de e-mail indisponível.")
    email = valid_email(body.email)
    action = "password-forgot" if reset else "verification-resend"
    throttle(f"{action}:{ip(req)}", 10, 300)
    throttle(f"{action}-email:{email}", 3, 900)
    code = secrets.token_urlsafe(24)
    with db(True) as con:
        user = row(con, "SELECT id,verified,status FROM users WHERE lower(email)=? AND demo=0", (email,))
        if user and user["status"] not in ("rejected", "suspended") and bool(user["verified"]) == reset:
            if reset:
                con.execute("""
                    INSERT INTO password_reset(user_id,code,expires,used) VALUES(?,?,?,0)
                    ON CONFLICT(user_id) DO UPDATE SET code=excluded.code,expires=excluded.expires,used=0
                """, (user["id"], token_hash(code), code_expiring_in(20)))
            else:
                con.execute("DELETE FROM verifications WHERE user_id=? AND expires_at<=?", (user["id"], now()))
                con.execute("INSERT INTO verifications VALUES(?,?,?,?,0)", (uid(), user["id"], token_hash(code), code_expiring_in(30)))
        else:
            user = None
    if user:
        try:
            email_code(email, code, reset=reset)
        except HTTPException:
            # Preserve a neutral response even when delivery to an existing account fails.
            pass
    return {"message": "Se a conta estiver apta, o código será enviado ao e-mail informado."}

@app.post("/api/auth/verification/resend")
def resend_verification(req: Request, body: EmailInput):
    return request_auth_code(req, body, reset=False)

@app.post("/api/auth/verify")
def verify(req:Request,body:Verify):
    throttle("verify:"+ip(req),15,300)
    with db(True) as con:
        v=row(con,"SELECT * FROM verifications WHERE token_hash=? AND used=0 AND expires_at>?",(token_hash(body.code),now()))
        if not v:err(400,"Código inválido ou expirado.")
        con.execute("UPDATE verifications SET used=1 WHERE user_id=?",(v["user_id"],))
        con.execute("UPDATE users SET verified=1,status=CASE WHEN role='tutor' THEN 'active' ELSE status END WHERE id=?",(v["user_id"],))
        audit(con,v["user_id"],"email.verify","user",v["user_id"])
    return {"ok":True}

@app.post("/api/auth/password/forgot")
def forgot_password(req: Request, body: EmailInput):
    return request_auth_code(req, body, reset=True)

@app.post("/api/auth/password/reset")
def reset_password(req: Request, body: ResetPassword):
    email = valid_email(body.email)
    throttle("password-reset:" + ip(req), 15, 300)
    throttle("password-reset-email:" + email, 6, 300)
    if len(set(body.password)) < 5:
        err(422, "Use uma senha mais variada.")
    new_password = password_hash(body.password)
    with db(True) as con:
        reset = row(con, """
            SELECT r.user_id,r.code FROM password_reset r JOIN users u ON u.id=r.user_id
            WHERE lower(u.email)=? AND u.demo=0 AND u.verified=1 AND u.status NOT IN ('rejected','suspended')
                AND r.used=0 AND r.expires>?
        """, (email, now()))
        if not reset or not hmac.compare_digest(reset["code"], token_hash(body.code)):
            err(400, "Código inválido ou expirado.")
        user_id = reset["user_id"]
        con.execute("UPDATE password_reset SET used=1 WHERE user_id=?", (user_id,))
        con.execute("UPDATE users SET password=? WHERE id=?", (new_password, user_id))
        con.execute("DELETE FROM sessions WHERE user_id=?", (user_id,))
        audit(con, user_id, "auth.password_reset", "user", user_id)
    return {"message": "Senha redefinida. Entre com sua nova senha."}
@app.post("/api/auth/login")
def login(req:Request,res:Response,body:Login):
    email=valid_email(body.email);throttle("login:"+ip(req),30,60);throttle("login-email:"+email,8,120)
    with db(True) as con:
        u=row(con,"SELECT u.*,c.name clinic_name FROM users u LEFT JOIN clinics c ON c.id=u.clinic_id WHERE lower(u.email)=?",(email,))
        if not verify_password(body.password,u["password"] if u else DUMMY_HASH) or not u or u["demo"] or u["status"] in ("rejected","suspended"):err(401,"E-mail, senha ou conta inválida.")
        if not u["verified"]:err(403,"Confirme o e-mail antes de entrar.")
        mfa_ok=False
        if u["mfa_enabled"]:
            if not body.otp:return {"mfa_required":True}
            ctr=otp_counter(u["mfa_secret"],body.otp,u["mfa_last"])
            if ctr is None:err(401,"Código de autenticação inválido ou já utilizado.")
            con.execute("UPDATE users SET mfa_last=? WHERE id=?",(ctr,u["id"]));mfa_ok=True
        audit(con,u["id"],"auth.login","user",u["id"])
        return create_session(con,u,res,mfa_ok)
@app.get("/api/me")
def me(req:Request):
    with db() as con:
        u=actor(req,con,ready=False)
        return {"user":safe_user(u),"csrf":u["csrf"],"mfa_ok":bool(u["mfa_ok"])}
@app.post("/api/auth/logout")
def logout(req:Request,res:Response,body:Empty):
    with db(True) as con:
        actor(req,con,ready=False);con.execute("DELETE FROM sessions WHERE token_hash=?",(token_hash(req.cookies[COOKIE]),))
    res.delete_cookie(COOKIE,path="/");return {"ok":True}
@app.post("/api/auth/mfa/setup")
def mfa_setup(req:Request,body:Empty):
    with db(True) as con:
        u=actor(req,con,ready=False)
        if u["demo"] or not u["verified"] or u["status"]!="active" or u["mfa_enabled"]:err(403,"Não é possível configurar neste estado.")
        secret=base64.b32encode(secrets.token_bytes(20)).decode().rstrip("=")
        con.execute("UPDATE users SET mfa_secret=?,mfa_last=-1 WHERE id=?",(secret,u["id"]))
        return {"secret":secret}
@app.post("/api/auth/mfa/enable")
def mfa_enable(req:Request,body:Otp):
    throttle("mfa:"+ip(req),10,120)
    with db(True) as con:
        u=actor(req,con,ready=False)
        if not u["mfa_secret"] or u["mfa_enabled"]:err(403,"Inicie a configuração primeiro.")
        ctr=otp_counter(u["mfa_secret"],body.code,-1)
        if ctr is None:err(400,"Código inválido.")
        con.execute("UPDATE users SET mfa_enabled=1,mfa_last=? WHERE id=?",(ctr,u["id"]))
        con.execute("DELETE FROM sessions WHERE user_id=? AND token_hash<>?",(u["id"],token_hash(req.cookies[COOKIE])))
        con.execute("UPDATE sessions SET mfa_ok=1 WHERE token_hash=?",(token_hash(req.cookies[COOKIE]),))
        audit(con,u["id"],"mfa.enable","user",u["id"])
    return {"ok":True}
@app.get("/api/admin/requests")
def admin_requests(req:Request):
    with db() as con:
        u=actor(req,con,"admin")
        return rows(con,"SELECT u.id,u.name,u.email,u.crm,u.uf,u.verified,c.name company,c.cnpj,u.status,u.clinic_id FROM users u JOIN clinics c ON c.id=u.clinic_id WHERE u.role='vet' AND u.demo=? ORDER BY u.created_at DESC",(u["demo"],))
@app.get("/api/admin/clinics")
def admin_clinics(req:Request):
    with db() as con:
        u=actor(req,con,"admin")
        return rows(con,"SELECT DISTINCT c.id,c.name,c.cnpj FROM clinics c JOIN users v ON v.clinic_id=c.id WHERE c.status='verified' AND v.demo=? ORDER BY c.name",(u["demo"],))
@app.post("/api/admin/requests/{user_id}")
def admin_review(req:Request,user_id:str,body:ReviewAccount):
    if body.decision not in ("approve","reject","suspend"):err(422,"Decisão inválida.")
    with db(True) as con:
        u=actor(req,con,"admin");target=row(con,"SELECT * FROM users WHERE id=? AND role='vet' AND demo=?",(user_id,u["demo"]))
        if not target or not target["verified"]:err(404,"Profissional não encontrado ou e-mail não verificado.")
        if body.decision=="approve" and target["status"]!="pending":err(409,"Somente pedidos pendentes podem ser aprovados.")
        if body.decision=="suspend" and target["status"]!="active":err(409,"Somente profissional ativo pode ser suspenso.")
        status={"approve":"active","reject":"rejected","suspend":"suspended"}[body.decision]
        cid=target["clinic_id"]
        if body.clinic_id:
            if body.decision!="approve":err(422,"Vínculo só pode ser escolhido na aprovação.")
            existing=row(con,"SELECT c.id FROM clinics c WHERE c.id=? AND c.status='verified' AND EXISTS(SELECT 1 FROM users v WHERE v.clinic_id=c.id AND v.demo=?)",(body.clinic_id,u["demo"]))
            if not existing:err(404,"Clínica verificada não encontrada.")
            cid=existing["id"]
            if cid!=target["clinic_id"]:con.execute("UPDATE clinics SET status='rejected' WHERE id=? AND status='pending'",(target["clinic_id"],))
        con.execute("UPDATE users SET status=?,clinic_id=? WHERE id=?",(status,cid,user_id))
        if status=="active":con.execute("UPDATE clinics SET status='verified' WHERE id=?",(cid,))
        elif not row(con,"SELECT id FROM users WHERE clinic_id=? AND status='active' AND role='vet'",(cid,)):
            con.execute("UPDATE clinics SET status='rejected' WHERE id=? AND status='pending'",(cid,))
        con.execute("DELETE FROM sessions WHERE user_id=?",(user_id,))
        audit(con,u["id"],"professional."+body.decision,"user",user_id)
    return {"ok":True}

@app.get("/api/tutor/pets")
def list_pets(req:Request):
    with db() as con:
        u=actor(req,con,"tutor");return rows(con,"SELECT * FROM pets WHERE owner_id=? ORDER BY created_at",(u["id"],))
def pet_values(body):
    if body.species not in ("Cão","Gato"):err(422,"Escolha cão ou gato.")
    if body.birthdate:date_ok(body.birthdate,True)
    return (body.name,body.species,body.breed,body.birthdate,body.sex,body.weight,body.color,body.notes)
@app.post("/api/tutor/pets",status_code=201)
def add_pet(req:Request,body:Pet):
    vals=pet_values(body)
    with db(True) as con:
        u=actor(req,con,"tutor");pid=uid()
        con.execute("INSERT INTO pets(id,owner_id,name,species,breed,birthdate,sex,weight,color,notes,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?)",(pid,u["id"],*vals,now()))
        audit(con,u["id"],"pet.create","pet",pid)
        return {"id":pid}
@app.put("/api/tutor/pets/{pid}")
def update_pet(req:Request,pid:str,body:Pet):
    vals=pet_values(body)
    with db(True) as con:
        u=actor(req,con,"tutor");owner_pet(con,u,pid)
        con.execute("UPDATE pets SET name=?,species=?,breed=?,birthdate=?,sex=?,weight=?,color=?,notes=? WHERE id=? AND owner_id=?",(*vals,pid,u["id"]))
        audit(con,u["id"],"pet.update","pet",pid)
    return {"ok":True}
@app.get("/api/tutor/pets/{pid}")
def tutor_pet(req:Request,pid:str):
    with db() as con:
        u=actor(req,con,"tutor");p=owner_pet(con,u,pid)
        e=rows(con,"SELECT id,type,occurred_on,notes,source FROM care_events WHERE pet_id=? ORDER BY occurred_on DESC,created_at DESC LIMIT 200",(pid,))
        t=rows(con,"SELECT id,title,type,due_on,status,clinic_id FROM tasks WHERE pet_id=? ORDER BY due_on LIMIT 200",(pid,))
        a=rows(con,"SELECT a.id,a.title,a.scheduled_at,a.status,a.clinic_id,c.name clinic_name FROM appointments a LEFT JOIN clinics c ON c.id=a.clinic_id WHERE a.pet_id=? ORDER BY scheduled_at",(pid,))
        s=rows(con,"SELECT e.id,e.clinic_id,e.occurred_on,e.published_summary,c.name clinic_name FROM encounters e JOIN clinics c ON c.id=e.clinic_id WHERE e.pet_id=? AND e.status='final' AND e.published_summary<>'' ORDER BY occurred_on DESC",(pid,))
        docs=rows(con,"SELECT d.id,d.clinic_id,d.title,d.kind,d.body,d.filename,d.created_at,c.name clinic_name FROM documents d JOIN clinics c ON c.id=d.clinic_id WHERE d.pet_id=? AND d.published=1 ORDER BY d.created_at DESC",(pid,))
        prev=rows(con,"SELECT p.clinic_id,kind,product,applied_on,next_on,c.name clinic_name FROM prevention p JOIN clinics c ON c.id=p.clinic_id WHERE p.pet_id=? ORDER BY applied_on DESC",(pid,))
        meds=rows(con,"SELECT t.clinic_id,t.name,dose,instructions,start_on,end_on,c.name clinic_name FROM treatments t JOIN clinics c ON c.id=t.clinic_id WHERE t.pet_id=? ORDER BY start_on DESC",(pid,))
        grants=rows(con,"SELECT g.id,g.scope,g.purpose,g.expires_at,g.revoked_at,c.id clinic_id,c.name clinic_name FROM grants g JOIN clinics c ON c.id=g.clinic_id WHERE g.pet_id=? AND g.revoked_at IS NULL AND g.expires_at>? ORDER BY g.created_at DESC",(pid,now()))
        copies=rows(con,"SELECT q.id,q.clinic_id,q.status,q.reason,q.created_at,q.receipt_at,c.name clinic_name FROM copy_requests q JOIN clinics c ON c.id=q.clinic_id WHERE q.owner_id=? AND q.pet_id=? ORDER BY q.created_at DESC",(u["id"],pid))
        # Finalized records by clinic also count as a completed veterinary visit, but no clinical details exposed.
        last_consult=max([x["occurred_on"] for x in e if x["type"]=="Consulta"]+[x["occurred_on"] for x in s],default=None)
        return {"pet":p,"events":e,"tasks":t,"appointments":a,"summaries":s,"documents":docs,"prevention":prev,"treatments":meds,"grants":grants,"copies":copies,"last_consult":last_consult,"today":today()}
@app.post("/api/tutor/pets/{pid}/events")
def event_create(req:Request,pid:str,body:Event):
    with db(True) as con:
        u=actor(req,con,"tutor");owner_pet(con,u,pid)
        return {"id":record_event(con,u,pid,body.type,body.occurred_on,body.notes)}
@app.delete("/api/tutor/events/{eid}")
def event_delete(req:Request,eid:str,body:Empty):
    with db(True) as con:
        u=actor(req,con,"tutor");e=row(con,"SELECT e.* FROM care_events e JOIN pets p ON p.id=e.pet_id WHERE e.id=? AND p.owner_id=? AND e.actor_id=?",(eid,u["id"],u["id"]))
        if not e:err(404,"Registro não encontrado.")
        if row(con,"SELECT id FROM suggestions WHERE event_id=?",(eid,)):err(409,"Registro confirmado pela IA permanece no histórico de auditoria.")
        if row(con,"SELECT id FROM tasks WHERE completion_id=?",(eid,)):err(409,"Registro associado a um cuidado concluído.")
        con.execute("DELETE FROM care_events WHERE id=?",(eid,));audit(con,u["id"],"event.delete","care_event",eid)
    return {"ok":True}
@app.post("/api/tutor/pets/{pid}/tasks")
def task_add(req:Request,pid:str,body:Task):
    date_ok(body.due_on);kind_ok(body.type)
    with db(True) as con:
        u=actor(req,con,"tutor");owner_pet(con,u,pid);tid=uid()
        con.execute("INSERT INTO tasks(id,pet_id,title,type,due_on,created_at) VALUES(?,?,?,?,?,?)",(tid,pid,body.title,body.type,body.due_on,now()))
        audit(con,u["id"],"task.create","task",tid);return {"id":tid}
@app.post("/api/tutor/tasks/{tid}/complete")
def task_complete(req:Request,tid:str,body:Empty):
    with db(True) as con:
        u=actor(req,con,"tutor");t=row(con,"SELECT t.* FROM tasks t JOIN pets p ON p.id=t.pet_id WHERE t.id=? AND p.owner_id=?",(tid,u["id"]))
        if not t:err(404,"Cuidado não encontrado.")
        if t["status"]=="done":return {"id":t["completion_id"],"ok":True}
        if t["status"]=="cancelled":err(409,"Cuidado cancelado.")
        eid=record_event(con,u,t["pet_id"],t["type"],today(),"Tarefa concluída")
        con.execute("UPDATE tasks SET status='done',completion_id=? WHERE id=?",(eid,tid));audit(con,u["id"],"task.complete","task",tid)
        return {"id":eid,"ok":True}
@app.post("/api/tutor/tasks/{tid}/cancel")
def task_cancel(req:Request,tid:str,body:Empty):
    with db(True) as con:
        u=actor(req,con,"tutor");t=row(con,"SELECT t.* FROM tasks t JOIN pets p ON p.id=t.pet_id WHERE t.id=? AND p.owner_id=? AND t.clinic_id IS NULL",(tid,u["id"]))
        if not t:err(404,"Cuidado não encontrado.")
        if t["status"]!="pending":err(409,"Somente cuidados pendentes podem ser cancelados.")
        con.execute("UPDATE tasks SET status='cancelled' WHERE id=?",(tid,));audit(con,u["id"],"task.cancel","task",tid)
    return {"ok":True}
@app.get("/api/clinics")
def clinics(req:Request):
    with db() as con:
        u=actor(req,con,"tutor");return rows(con,"SELECT c.id,c.name FROM clinics c WHERE status='verified' AND EXISTS(SELECT 1 FROM users v WHERE v.clinic_id=c.id AND v.status='active' AND v.demo=?) ORDER BY name",(u["demo"],))
@app.post("/api/tutor/pets/{pid}/grants")
def share(req:Request,pid:str,body:Share):
    if body.scope not in ("profile","routine"):err(422,"Escopo inválido.")
    with db(True) as con:
        u=actor(req,con,"tutor");owner_pet(con,u,pid)
        c=row(con,"SELECT id FROM clinics WHERE id=? AND status='verified' AND EXISTS(SELECT 1 FROM users v WHERE v.clinic_id=clinics.id AND v.status='active' AND v.demo=?)",(body.clinic_id,u["demo"]))
        if not c:err(404,"Clínica não disponível.")
        if active_grant(con,pid,body.clinic_id):err(409,"Já existe um vínculo ativo. Revogue antes de alterá-lo.")
        gid=uid();con.execute("INSERT INTO grants VALUES(?,?,?,?,?,?,?,?)",(gid,pid,body.clinic_id,body.scope,body.purpose,days_from(body.duration),None,now()))
        audit(con,u["id"],"grant.create","grant",gid);return {"id":gid}
@app.post("/api/tutor/grants/{gid}/revoke")
def revoke(req:Request,gid:str,body:Empty):
    with db(True) as con:
        u=actor(req,con,"tutor");g=row(con,"SELECT g.* FROM grants g JOIN pets p ON p.id=g.pet_id WHERE g.id=? AND p.owner_id=?",(gid,u["id"]))
        if not g:err(404,"Vínculo não encontrado.")
        con.execute("UPDATE grants SET revoked_at=? WHERE id=? AND revoked_at IS NULL",(now(),gid));audit(con,u["id"],"grant.revoke","grant",gid)
    return {"ok":True}
@app.post("/api/tutor/pets/{pid}/appointments")
def tutor_appointment(req:Request,pid:str,body:Appointment):
    dt=datetime_ok(body.scheduled_at)
    if body.pet_id!=pid:err(422,"Pet inválido.")
    with db(True) as con:
        u=actor(req,con,"tutor");owner_pet(con,u,pid);aid=uid()
        con.execute("INSERT INTO appointments(id,pet_id,title,scheduled_at,notes,created_at) VALUES(?,?,?,?,?,?)",(aid,pid,body.title,dt,body.notes,now()))
        audit(con,u["id"],"appointment.create","appointment",aid);return {"id":aid}
@app.post("/api/tutor/appointments/{aid}/status")
def tutor_appt_status(req:Request,aid:str,body:AppointmentStatus):
    if body.status not in ("done","cancelled"):err(422,"Status inválido.")
    with db(True) as con:
        u=actor(req,con,"tutor");a=row(con,"SELECT a.* FROM appointments a JOIN pets p ON p.id=a.pet_id WHERE a.id=? AND p.owner_id=? AND a.clinic_id IS NULL",(aid,u["id"]))
        if not a:err(404,"Compromisso não encontrado ou administrado pela clínica.")
        if a["status"]!="scheduled":err(409,"Compromisso já encerrado.")
        con.execute("UPDATE appointments SET status=? WHERE id=?",(body.status,aid));audit(con,u["id"],"appointment.status","appointment",aid)
    return {"ok":True}

@app.get("/api/pro/patients")
def patients(req:Request):
    with db() as con:
        u=actor(req,con,"vet")
        # Do not list global pets. Include clinic's retained records with explicit archived access.
        return rows(con,"""SELECT p.id,p.name,p.species,p.breed,
            owner.name owner_name, EXISTS(SELECT 1 FROM grants g WHERE g.pet_id=p.id AND g.clinic_id=? AND g.revoked_at IS NULL AND g.expires_at>?) grant_active
            FROM pets p JOIN users owner ON owner.id=p.owner_id
            WHERE EXISTS(SELECT 1 FROM grants g WHERE g.pet_id=p.id AND g.clinic_id=? AND g.revoked_at IS NULL AND g.expires_at>?)
               OR EXISTS(SELECT 1 FROM encounters e WHERE e.pet_id=p.id AND e.clinic_id=?)
               OR EXISTS(SELECT 1 FROM documents e WHERE e.pet_id=p.id AND e.clinic_id=?)
               OR EXISTS(SELECT 1 FROM copy_requests e WHERE e.pet_id=p.id AND e.clinic_id=?)
               OR EXISTS(SELECT 1 FROM prevention e WHERE e.pet_id=p.id AND e.clinic_id=?)
               OR EXISTS(SELECT 1 FROM treatments e WHERE e.pet_id=p.id AND e.clinic_id=?)
            ORDER BY p.name""",(u["clinic_id"],now(),u["clinic_id"],now(),*[u["clinic_id"]]*5))
@app.get("/api/pro/patients/{pid}")
def patient_detail(req:Request,pid:str):
    with db() as con:
        u=actor(req,con,"vet");p=vet_pet(con,u,pid,False);cid=u["clinic_id"]
        encs=rows(con,"SELECT e.*,u.name author_name FROM encounters e JOIN users u ON u.id=e.author_id WHERE e.pet_id=? AND e.clinic_id=? ORDER BY e.occurred_on DESC,e.created_at DESC",(pid,cid))
        for e in encs:e["amendments"]=rows(con,"SELECT a.body,a.created_at,u.name author_name FROM amendments a JOIN users u ON u.id=a.author_id WHERE a.encounter_id=? ORDER BY a.created_at",(e["id"],))
        return {"pet":p,"encounters":encs,"prevention":rows(con,"SELECT * FROM prevention WHERE pet_id=? AND clinic_id=? ORDER BY applied_on DESC",(pid,cid)),
            "treatments":rows(con,"SELECT * FROM treatments WHERE pet_id=? AND clinic_id=? ORDER BY start_on DESC",(pid,cid)),
            "documents":rows(con,"SELECT id,title,kind,body,filename,sha256,published,created_at FROM documents WHERE pet_id=? AND clinic_id=? ORDER BY created_at DESC",(pid,cid)),
            "events":rows(con,"SELECT type,occurred_on,notes FROM care_events WHERE pet_id=? ORDER BY occurred_on DESC LIMIT 50",(pid,)) if p["grant_active"] and p.get("grant_scope")=="routine" else [],
            "appointments":rows(con,"SELECT * FROM appointments WHERE pet_id=? AND clinic_id=? ORDER BY scheduled_at",(pid,cid)),
            "copies":rows(con,"SELECT * FROM copy_requests WHERE pet_id=? AND clinic_id=? ORDER BY created_at DESC",(pid,cid))}
@app.get("/api/pro/overview")
def pro_overview(req:Request):
    with db() as con:
        u=actor(req,con,"vet");cid=u["clinic_id"]
        appointments=rows(con,"SELECT a.*,p.name pet_name FROM appointments a JOIN pets p ON p.id=a.pet_id WHERE a.clinic_id=? ORDER BY scheduled_at",(cid,))
        drafts=rows(con,"SELECT e.id,e.pet_id,e.occurred_on,e.version,p.name pet_name FROM encounters e JOIN pets p ON p.id=e.pet_id WHERE e.clinic_id=? AND e.status='draft' AND EXISTS(SELECT 1 FROM grants g WHERE g.pet_id=e.pet_id AND g.clinic_id=e.clinic_id AND g.revoked_at IS NULL AND g.expires_at>?) ORDER BY e.created_at DESC",(cid,now()))
        copies=rows(con,"SELECT q.id,q.pet_id,q.status,q.created_at,p.name pet_name FROM copy_requests q JOIN pets p ON p.id=q.pet_id WHERE q.clinic_id=? ORDER BY q.created_at DESC",(cid,))
        return {"appointments":appointments,"drafts":drafts,"copies":copies,"today":today()}
@app.post("/api/pro/appointments")
def pro_appointment(req:Request,body:Appointment):
    dt=datetime_ok(body.scheduled_at)
    with db(True) as con:
        u=actor(req,con,"vet");vet_pet(con,u,body.pet_id);aid=uid()
        con.execute("INSERT INTO appointments(id,pet_id,clinic_id,title,scheduled_at,notes,created_at) VALUES(?,?,?,?,?,?,?)",(aid,body.pet_id,u["clinic_id"],body.title,dt,body.notes,now()))
        audit(con,u["id"],"appointment.create","appointment",aid);return {"id":aid}
@app.post("/api/pro/appointments/{aid}/status")
def pro_appt_status(req:Request,aid:str,body:AppointmentStatus):
    if body.status not in ("done","cancelled"):err(422,"Status inválido.")
    with db(True) as con:
        u=actor(req,con,"vet");a=row(con,"SELECT * FROM appointments WHERE id=? AND clinic_id=?",(aid,u["clinic_id"]))
        if not a:err(404,"Consulta não encontrada.")
        vet_pet(con,u,a["pet_id"],active=body.status=="done")
        if a["status"]!="scheduled":err(409,"Consulta encerrada.")
        con.execute("UPDATE appointments SET status=? WHERE id=?",(body.status,aid));audit(con,u["id"],"appointment.status","appointment",aid)
    return {"ok":True}
def enc_values(b):
    date_ok(b.occurred_on,True)
    if b.weight_unit not in ("","kg","g"):err(422,"Unidade inválida.")
    return (b.occurred_on,b.complaint,b.observations,b.weight,b.weight_unit,b.plan,b.professional_notes)
@app.post("/api/pro/encounters")
def new_enc(req:Request,body:Encounter):
    vals=enc_values(body)
    with db(True) as con:
        u=actor(req,con,"vet");vet_pet(con,u,body.pet_id);eid=uid()
        con.execute("INSERT INTO encounters(id,pet_id,clinic_id,author_id,occurred_on,complaint,observations,weight,weight_unit,plan,professional_notes,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",(eid,body.pet_id,u["clinic_id"],u["id"],*vals,now()))
        audit(con,u["id"],"encounter.create","encounter",eid);return {"id":eid}
@app.put("/api/pro/encounters/{eid}")
def update_enc(req:Request,eid:str,body:Encounter):
    vals=enc_values(body)
    with db(True) as con:
        u=actor(req,con,"vet");e=encounter_scope(con,u,eid,True)
        if e["status"]!="draft" or body.version!=e["version"] or e["pet_id"]!=body.pet_id:err(409,"Rascunho alterado ou finalizado. Reabra o atendimento.")
        con.execute("UPDATE encounters SET occurred_on=?,complaint=?,observations=?,weight=?,weight_unit=?,plan=?,professional_notes=?,version=version+1 WHERE id=? AND clinic_id=?",(*vals,eid,u["clinic_id"]))
        audit(con,u["id"],"encounter.update","encounter",eid)
    return {"ok":True}
@app.post("/api/pro/encounters/{eid}/finalize")
def finalize(req:Request,eid:str,body:Finalize):
    with db(True) as con:
        u=actor(req,con,"vet");e=encounter_scope(con,u,eid,True)
        if e["status"]!="draft" or e["version"]!=body.version:err(409,"Atendimento alterado ou já finalizado.")
        if ai.findings(e):err(422,"Revise os campos pendentes antes de finalizar.")
        # This is a local record finalization, NOT a qualified digital signature.
        con.execute("UPDATE encounters SET status='final',published_summary=?,version=version+1,finalized_at=? WHERE id=? AND clinic_id=?",(body.summary,now(),eid,u["clinic_id"]))
        audit(con,u["id"],"encounter.finalize","encounter",eid)
    return {"ok":True}
@app.post("/api/pro/encounters/{eid}/amend")
def amend(req:Request,eid:str,body:Amendment):
    with db(True) as con:
        u=actor(req,con,"vet");e=encounter_scope(con,u,eid,True)
        if e["status"]!="final":err(409,"Finalize o atendimento antes de fazer um adendo.")
        aid=uid();con.execute("INSERT INTO amendments VALUES(?,?,?,?,?)",(aid,eid,u["id"],body.body,now()))
        audit(con,u["id"],"encounter.amend","encounter",eid)
    return {"ok":True}
@app.post("/api/pro/patients/{pid}/prevention")
def add_prevention(req:Request,pid:str,body:Prevention):
    if body.kind not in ("Vacina","Antiparasitário","Vermífugo"):err(422,"Tipo inválido.")
    date_ok(body.applied_on,True)
    if body.next_on and date_ok(body.next_on)<body.applied_on:err(422,"Próxima data antecede aplicação.")
    if body.kind=="Vacina" and not body.lot:err(422,"Informe o lote.")
    with db(True) as con:
        u=actor(req,con,"vet");vet_pet(con,u,pid);rid=uid()
        con.execute("INSERT INTO prevention VALUES(?,?,?,?,?,?,?,?,?,?,?)",(rid,pid,u["clinic_id"],u["id"],body.kind,body.product,body.lot,body.applied_on,body.next_on,body.notes,now()))
        if body.next_on:
            con.execute("INSERT INTO tasks(id,pet_id,title,type,due_on,clinic_id,created_at) VALUES(?,?,?,?,?,?,?)",(uid(),pid,"Próximo cuidado: "+body.product,"Vacina" if body.kind=="Vacina" else "Outro",body.next_on,u["clinic_id"],now()))
        audit(con,u["id"],"prevention.create","prevention",rid);return {"id":rid}
@app.post("/api/pro/patients/{pid}/treatments")
def add_treatment(req:Request,pid:str,body:Treatment):
    date_ok(body.start_on)
    if body.end_on and date_ok(body.end_on)<body.start_on:err(422,"Período inválido.")
    with db(True) as con:
        u=actor(req,con,"vet");vet_pet(con,u,pid);rid=uid()
        con.execute("INSERT INTO treatments VALUES(?,?,?,?,?,?,?,?,?,?)",(rid,pid,u["clinic_id"],u["id"],body.name,body.dose,body.instructions,body.start_on,body.end_on,now()))
        audit(con,u["id"],"treatment.create","treatment",rid);return {"id":rid}
@app.post("/api/pro/patients/{pid}/documents")
def add_doc(req:Request,pid:str,body:Document):
    if body.kind not in ("Exame","Laudo","Orientação","Termo","Receita registrada","Outro"):err(422,"Categoria inválida.")
    if not body.body and not body.attachment:err(422,"Inclua texto ou arquivo.")
    data=None;filename=None;sha=None
    if body.attachment:
        try:data=base64.b64decode(body.attachment,validate=True)
        except (ValueError,binascii.Error):err(422,"Anexo inválido.")
        if len(data)>max_pdf_mb()*1024*1024 or not data.startswith(b"%PDF-") or not body.filename.lower().endswith(".pdf"):err(422,f"Somente PDF de até {max_pdf_mb()} MB.")
        filename=re.sub(r"[^\w. -]","_",body.filename)[:120];sha=hashlib.sha256(data).hexdigest()
    with db(True) as con:
        u=actor(req,con,"vet");vet_pet(con,u,pid);did=uid()
        con.execute("INSERT INTO documents(id,pet_id,clinic_id,author_id,title,kind,body,attachment,filename,sha256,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?)",(did,pid,u["clinic_id"],u["id"],body.title,body.kind,body.body,data,filename,sha,now()))
        audit(con,u["id"],"document.create","document",did);return {"id":did}
@app.post("/api/pro/documents/{did}/publish")
def publish(req:Request,did:str,body:Publish):
    with db(True) as con:
        u=actor(req,con,"vet");d=row(con,"SELECT id,pet_id FROM documents WHERE id=? AND clinic_id=?",(did,u["clinic_id"]))
        if not d:err(404,"Documento não encontrado.")
        vet_pet(con,u,d["pet_id"]);con.execute("UPDATE documents SET published=? WHERE id=? AND clinic_id=?",(int(body.published),did,u["clinic_id"]))
        audit(con,u["id"],"document.publish" if body.published else "document.unpublish","document",did)
    return {"ok":True}
@app.get("/api/documents/{did}/download")
def download(req:Request,did:str):
    with db() as con:
        u=actor(req,con);d=row(con,"SELECT * FROM documents WHERE id=?",(did,))
        if not d or not d["attachment"]:err(404,"Arquivo não encontrado.")
        if u["role"]=="tutor":
            owner_pet(con,u,d["pet_id"])
            if not d["published"]:err(404,"Arquivo não encontrado.")
        elif u["role"]=="vet":
            if d["clinic_id"]!=u["clinic_id"]:err(404,"Arquivo não encontrado.")
            vet_pet(con,u,d["pet_id"],False)
        else:err(403,"Acesso negado.")
        return Response(d["attachment"],media_type="application/octet-stream",headers={"Content-Disposition":'attachment; filename="documento.pdf"',"Cache-Control":"no-store"})
@app.post("/api/tutor/pets/{pid}/copies")
def request_copy(req:Request,pid:str,body:CopyRequest):
    with db(True) as con:
        u=actor(req,con,"tutor");owner_pet(con,u,pid)
        has=active_grant(con,pid,body.clinic_id) or any(row(con,f"SELECT id FROM {table} WHERE pet_id=? AND clinic_id=? LIMIT 1",(pid,body.clinic_id)) for table in ("encounters","documents","prevention","treatments"))
        if not has:err(404,"Clínica não encontrada para este pet.")
        if row(con,"SELECT id FROM copy_requests WHERE pet_id=? AND clinic_id=? AND owner_id=? AND status IN ('requested','reviewed')",(pid,body.clinic_id,u["id"])):err(409,"Solicitação já em andamento.")
        rid=uid();con.execute("INSERT INTO copy_requests(id,pet_id,clinic_id,owner_id,created_at,updated_at) VALUES(?,?,?,?,?,?)",(rid,pid,body.clinic_id,u["id"],now(),now()))
        audit(con,u["id"],"copy.request","copy",rid);return {"id":rid}
@app.post("/api/pro/copies/{rid}")
def review_copy(req:Request,rid:str,body:CopyReview):
    with db(True) as con:
        u=actor(req,con,"vet");q=row(con,"SELECT * FROM copy_requests WHERE id=? AND clinic_id=?",(rid,u["clinic_id"]))
        if not q:err(404,"Solicitação não encontrada.")
        if (q["status"],body.status) not in (("requested","reviewed"),("requested","denied"),("reviewed","delivered"),("reviewed","denied")):err(409,"Transição inválida.")
        if body.status=="denied" and not body.reason:err(422,"Justifique a decisão.")
        # 'reviewed' requires the professional to confirm the requester's identity in the UI.
        con.execute("UPDATE copy_requests SET status=?,reason=?,updated_at=? WHERE id=?",(body.status,body.reason,now(),rid))
        audit(con,u["id"],"copy."+body.status,"copy",rid)
    return {"ok":True}
@app.get("/api/tutor/copies/{rid}/download")
def copy_download(req:Request,rid:str):
    with db(True) as con:
        u=actor(req,con,"tutor");q=row(con,"SELECT * FROM copy_requests WHERE id=? AND owner_id=? AND status='delivered'",(rid,u["id"]))
        if not q:err(404,"Cópia ainda não disponível.")
        pet=owner_pet(con,u,q["pet_id"]); cid=q["clinic_id"];pid=q["pet_id"];cutoff=q["updated_at"]
        es=rows(con,"SELECT e.occurred_on,e.complaint,e.observations,e.weight,e.weight_unit,e.plan,e.professional_notes,e.published_summary,e.finalized_at,e.id,v.name author,v.crm,v.uf FROM encounters e JOIN users v ON v.id=e.author_id WHERE e.pet_id=? AND e.clinic_id=? AND e.status='final' AND e.finalized_at<=?",(pid,cid,cutoff))
        for e in es:e["adendos"]=rows(con,"SELECT a.body,a.created_at,v.name author FROM amendments a JOIN users v ON v.id=a.author_id WHERE a.encounter_id=? AND a.created_at<=?",(e["id"],cutoff))
        ds=rows(con,"SELECT id,title,kind,body,filename,sha256,created_at FROM documents WHERE pet_id=? AND clinic_id=? AND created_at<=?",(pid,cid,cutoff))
        total=row(con,"SELECT COALESCE(SUM(length(attachment)),0) AS total FROM documents WHERE pet_id=? AND clinic_id=? AND created_at<=?",(pid,cid,cutoff))["total"]
        if total>60*1024*1024:err(413,"Cópia extensa. Solicite entrega segura diretamente à clínica.")
        data={"aviso":"Exportação dos registros do PetCare; documento sem assinatura digital.","pet":pet["name"],"protocolo":rid,"entregue_em":cutoff,"atendimentos":es,"prevencao":rows(con,"SELECT kind,product,lot,applied_on,next_on,notes FROM prevention WHERE pet_id=? AND clinic_id=? AND created_at<=?",(pid,cid,cutoff)),"tratamentos":rows(con,"SELECT name,dose,instructions,start_on,end_on FROM treatments WHERE pet_id=? AND clinic_id=? AND created_at<=?",(pid,cid,cutoff)),"documentos":ds}
        output=io.BytesIO()
        with zipfile.ZipFile(output,"w",zipfile.ZIP_DEFLATED) as z:
            for index,d in enumerate(ds,1):
                if d["filename"]:
                    b=row(con,"SELECT attachment FROM documents WHERE id=? AND clinic_id=?",(d["id"],cid))
                    d["arquivo_zip"]=f"anexos/documento-{index}.pdf"
                    z.writestr(d["arquivo_zip"],b["attachment"])
            z.writestr("prontuario.json",json.dumps(data,ensure_ascii=False,indent=2))
        con.execute("UPDATE copy_requests SET receipt_at=COALESCE(receipt_at,?) WHERE id=?",(now(),rid));audit(con,u["id"],"copy.download","copy",rid)
    output.seek(0)
    def chunks():
        with output:
            yield from iter(lambda: output.read(64 * 1024), b"")
    return StreamingResponse(chunks(),media_type="application/zip",headers={"Content-Disposition":'attachment; filename="prontuario-exportacao.zip"'})

def ai_daily_limit():
    value = os.getenv("AI_DAILY_LIMIT", "300")
    try:
        return max(1, int(value))
    except ValueError:
        return 300

@app.post("/api/ai/tutor")
def tutor_chat(req:Request,body:Chat):
    scope = body.scope or ("routine" if body.pet_id else "general")
    with db() as con:
        u=actor(req,con,"tutor")
        if scope == "routine":
            if not body.pet_id:
                err(422,"Selecione um pet para consultar a rotina.")
            owner_pet(con,u,body.pet_id)
            events=rows(con,"SELECT id,type,occurred_on FROM care_events WHERE pet_id=? ORDER BY occurred_on DESC,created_at DESC LIMIT 60",(body.pet_id,))
            tasks=rows(con,"SELECT id,title,type,due_on,status FROM tasks WHERE pet_id=? ORDER BY due_on LIMIT 80",(body.pet_id,))
    if scope == "general":
        if not ai.emergency(body.message) and ai.knowledge_enabled():
            throttle("ai-minute:"+u["id"], 8, 60)
            throttle("ai-day:"+u["id"], 30, 86400)
            throttle("ai-day-global", ai_daily_limit(), 86400)
        try:
            return ai.knowledge_answer(body.message, [turn.model_dump() for turn in body.history])
        except ai.KnowledgeUnavailable:
            err(503, "O assistente de perguntas gerais está indisponível. Tente novamente em instantes. A rotina e a agenda continuam disponíveis.")
    throttle("ai-routine:"+u["id"],20,60)
    result=ai.tutor_answer(body.message,events,tasks)
    if result["intent"]=="propose":
        with db(True) as con:
            u=actor(req,con,"tutor");owner_pet(con,u,body.pet_id);sid=uid()
            con.execute("INSERT INTO suggestions(id,owner_id,pet_id,type,occurred_on,created_at,expires_at,trace_id) VALUES(?,?,?,?,?,?,?,?)",(sid,u["id"],body.pet_id,result["type"],result["date"],now(),days_from(1),result.get("trace_id")))
            result["suggestion_id"]=sid
    result.pop("trace_id",None)
    return result
@app.post("/api/ai/suggestions/{sid}/confirm")
def confirm(req:Request,sid:str,body:Confirm):
    kind_ok(body.type);date_ok(body.occurred_on,True)
    if body.type in ("Vacina","Medicamento"):err(422,"Registre manualmente este tipo de cuidado.")
    with db(True) as con:
        u=actor(req,con,"tutor");s=row(con,"SELECT * FROM suggestions WHERE id=? AND owner_id=?",(sid,u["id"]))
        if not s:err(404,"Sugestão não encontrada.")
        owner_pet(con,u,s["pet_id"])
        if s["status"]=="confirmed":return {"id":s["event_id"],"ok":True}
        if s["status"]!="pending" or s["expires_at"]<=now():err(409,"Sugestão indisponível.")
        eid=record_event(con,u,s["pet_id"],body.type,body.occurred_on,"Confirmado pelo tutor","ai")
        con.execute("UPDATE suggestions SET status='confirmed',event_id=? WHERE id=?",(eid,sid));audit(con,u["id"],"suggestion.confirm","suggestion",sid)
    ai.feedback(s.get("trace_id"),True)
    return {"id":eid,"ok":True}
@app.post("/api/ai/suggestions/{sid}/cancel")
def cancel_suggestion(req:Request,sid:str,body:Empty):
    with db(True) as con:
        u=actor(req,con,"tutor");s=row(con,"SELECT * FROM suggestions WHERE id=? AND owner_id=?",(sid,u["id"]))
        if not s:err(404,"Sugestão não encontrada.")
        if s["status"]!="pending":err(409,"Sugestão já encerrada.")
        con.execute("UPDATE suggestions SET status='cancelled' WHERE id=?",(sid,))
        audit(con,u["id"],"suggestion.cancel","suggestion",sid)
    ai.feedback(s.get("trace_id"),False)
    return {"ok":True}
@app.post("/api/ai/pro/{eid}")
def review_ai(req:Request,eid:str,body:Empty):
    with db() as con:
        u=actor(req,con,"vet");e=encounter_scope(con,u,eid,True)
        if e["status"]!="draft":err(409,"Selecione um rascunho.")
        duplicates=rows(con,"SELECT id FROM encounters WHERE pet_id=? AND clinic_id=? AND occurred_on=? AND id<>?",(e["pet_id"],u["clinic_id"],e["occurred_on"],eid))
    throttle("ai-pro:"+u["id"],20,60)
    result=ai.pro_review(e)
    if duplicates:result["findings"].append({"field":"occurred_on","title":"Outro atendimento na mesma data","reason":"Há outro registro nesta data nesta clínica. Pode ser legítimo.","evidence":"Data do atendimento","suggestion":"Confira se os registros são distintos."})
    result.pop("trace_id",None);return result
@app.get("/api/admin/metrics")
def metrics(req:Request):
    with db() as con:
        actor(req,con,"admin")
        return rows(con,"SELECT feature,mode,status,latency_ms,input_tokens,output_tokens,remote_status,created_at FROM ai_metrics ORDER BY created_at DESC LIMIT 100")
