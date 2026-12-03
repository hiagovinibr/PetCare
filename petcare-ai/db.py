"""SQLite and PostgreSQL storage with the same transaction semantics."""
from pathlib import Path
from contextlib import contextmanager
from datetime import datetime, timezone, timedelta, date
import os, sqlite3, secrets, hashlib, uuid

DB = Path(os.getenv("PETCARE_DB", str(Path(__file__).parent / "data" / "petcare.sqlite3")))
# Transaction-scoped lock keys are stable across processes and deployment instances.
WRITE_LOCK = "SELECT pg_advisory_xact_lock(1885565294, 167250)"
SCHEMA_LOCK = "SELECT pg_advisory_xact_lock(1885565294, 167251)"

def uid(): return str(uuid.uuid4())
def now(): return datetime.now(timezone.utc).isoformat(timespec="seconds")
def days_from(n): return (datetime.now(timezone.utc)+timedelta(days=n)).isoformat(timespec="seconds")
def today():
    from zoneinfo import ZoneInfo
    return datetime.now(ZoneInfo("America/Recife")).date().isoformat()
def token_hash(value): return hashlib.sha256(value.encode()).hexdigest()
def password_hash(password, salt=None):
    salt = salt or secrets.token_hex(16)
    value = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=2**14, r=8, p=1, dklen=32).hex()
    return salt + ":" + value
def verify_password(password, saved):
    import hmac
    try: return hmac.compare_digest(password_hash(password, saved.split(":")[0]),saved)
    except (ValueError, IndexError): return False


def _database_url():
    return os.getenv("DATABASE_URL", "").strip()


def using_postgres():
    return bool(_database_url())


def _hosted():
    return os.getenv("VERCEL") == "1" or os.getenv("PETCARE_ENV", "").strip().lower() == "production"


class PostgresConnection:
    def __init__(self, connection):
        self.connection = connection

    @staticmethod
    def _parameterized(sql):
        # Application SQL uses question marks only as bound value placeholders.
        return sql.replace("%", "%%").replace("?", "%s")

    def execute(self, sql, args=()):
        if not args:
            return self.connection.execute(sql)
        return self.connection.execute(self._parameterized(sql), args)

    def executemany(self, sql, values):
        with self.connection.cursor() as cursor:
            cursor.executemany(self._parameterized(sql), values)


@contextmanager
def db(write=False):
    dsn = _database_url()
    if dsn:
        from psycopg import IsolationLevel, connect
        from psycopg.conninfo import conninfo_to_dict
        from psycopg.rows import dict_row

        options = {}
        if _hosted():
            sslmode = conninfo_to_dict(dsn).get("sslmode", "require")
            if sslmode not in {"require", "verify-ca", "verify-full"}:
                raise RuntimeError("A conexão DATABASE_URL de produção exige TLS (sslmode=require ou superior).")
            options["sslmode"] = sslmode
        with connect(dsn, connect_timeout=8, row_factory=dict_row, prepare_threshold=None, **options) as connection:
            connection.isolation_level = IsolationLevel.READ_COMMITTED
            con = PostgresConnection(connection)
            # Match SQLite's BEGIN IMMEDIATE for read/check/write operations.
            if write:
                con.execute(WRITE_LOCK)
            yield con
        return

    if _hosted():
        raise RuntimeError("Configure DATABASE_URL com PostgreSQL para iniciar o PetCare em produção.")
    DB.parent.mkdir(parents=True,exist_ok=True)
    try: DB.parent.chmod(0o700)
    except OSError: pass
    con=sqlite3.connect(DB, timeout=15)
    con.row_factory=sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    con.execute("PRAGMA busy_timeout=15000")
    try:
        if write: con.execute("BEGIN IMMEDIATE")
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally: con.close()

SCHEMA_V1 = """
CREATE TABLE IF NOT EXISTS clinics(
 id TEXT PRIMARY KEY, name TEXT NOT NULL, cnpj TEXT NOT NULL DEFAULT '', status TEXT NOT NULL CHECK(status IN ('pending','verified','rejected')), created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS users(
 id TEXT PRIMARY KEY, email TEXT UNIQUE NOT NULL COLLATE NOCASE, name TEXT NOT NULL, password TEXT NOT NULL,
 role TEXT NOT NULL CHECK(role IN ('tutor','vet','admin')), verified INTEGER NOT NULL DEFAULT 0,
 crm TEXT NOT NULL DEFAULT '', uf TEXT NOT NULL DEFAULT '', clinic_id TEXT REFERENCES clinics(id),
 status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','active','rejected','suspended')),
 mfa_secret TEXT, mfa_enabled INTEGER NOT NULL DEFAULT 0, mfa_last INTEGER NOT NULL DEFAULT -1, demo INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS verifications(id TEXT PRIMARY KEY,user_id TEXT NOT NULL REFERENCES users(id),token_hash TEXT NOT NULL UNIQUE,expires_at TEXT NOT NULL,used INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS sessions(
 token_hash TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id), csrf TEXT NOT NULL, expires_at TEXT NOT NULL, mfa_ok INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS pets(
 id TEXT PRIMARY KEY, owner_id TEXT NOT NULL REFERENCES users(id), name TEXT NOT NULL, species TEXT NOT NULL, breed TEXT NOT NULL DEFAULT '',
 birthdate TEXT, sex TEXT NOT NULL DEFAULT '', weight REAL, color TEXT DEFAULT '', notes TEXT DEFAULT '', created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS grants(
 id TEXT PRIMARY KEY, pet_id TEXT NOT NULL REFERENCES pets(id), clinic_id TEXT NOT NULL REFERENCES clinics(id),
 scope TEXT NOT NULL DEFAULT 'routine', purpose TEXT NOT NULL, expires_at TEXT NOT NULL, revoked_at TEXT, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS care_events(
 id TEXT PRIMARY KEY, pet_id TEXT NOT NULL REFERENCES pets(id), type TEXT NOT NULL, occurred_on TEXT NOT NULL,
 notes TEXT NOT NULL DEFAULT '', source TEXT NOT NULL DEFAULT 'manual', actor_id TEXT NOT NULL REFERENCES users(id), created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS tasks(
 id TEXT PRIMARY KEY, pet_id TEXT NOT NULL REFERENCES pets(id), title TEXT NOT NULL, type TEXT NOT NULL, due_on TEXT NOT NULL,
 status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','done','cancelled')), completion_id TEXT REFERENCES care_events(id), clinic_id TEXT REFERENCES clinics(id), created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS appointments(
 id TEXT PRIMARY KEY, pet_id TEXT NOT NULL REFERENCES pets(id),clinic_id TEXT REFERENCES clinics(id),title TEXT NOT NULL, scheduled_at TEXT NOT NULL,
 status TEXT NOT NULL DEFAULT 'scheduled' CHECK(status IN ('scheduled','done','cancelled')), notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS encounters(
 id TEXT PRIMARY KEY,pet_id TEXT NOT NULL REFERENCES pets(id),clinic_id TEXT NOT NULL REFERENCES clinics(id),
 author_id TEXT NOT NULL REFERENCES users(id),occurred_on TEXT NOT NULL, complaint TEXT DEFAULT '', observations TEXT DEFAULT '', weight REAL,
 weight_unit TEXT DEFAULT '', plan TEXT DEFAULT '', professional_notes TEXT DEFAULT '', status TEXT NOT NULL DEFAULT 'draft' CHECK(status IN ('draft','final')),
 published_summary TEXT DEFAULT '', version INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL, finalized_at TEXT
);
CREATE TABLE IF NOT EXISTS amendments(id TEXT PRIMARY KEY,encounter_id TEXT NOT NULL REFERENCES encounters(id),author_id TEXT NOT NULL REFERENCES users(id),body TEXT NOT NULL,created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS prevention(
 id TEXT PRIMARY KEY,pet_id TEXT NOT NULL REFERENCES pets(id),clinic_id TEXT NOT NULL REFERENCES clinics(id),author_id TEXT NOT NULL REFERENCES users(id),
 kind TEXT NOT NULL,product TEXT NOT NULL,lot TEXT NOT NULL DEFAULT '',applied_on TEXT NOT NULL,next_on TEXT,notes TEXT DEFAULT '',created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS treatments(
 id TEXT PRIMARY KEY,pet_id TEXT NOT NULL REFERENCES pets(id),clinic_id TEXT NOT NULL REFERENCES clinics(id),author_id TEXT NOT NULL REFERENCES users(id),
 name TEXT NOT NULL,dose TEXT NOT NULL,instructions TEXT NOT NULL, start_on TEXT NOT NULL,end_on TEXT,created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS documents(
 id TEXT PRIMARY KEY,pet_id TEXT NOT NULL REFERENCES pets(id),clinic_id TEXT NOT NULL REFERENCES clinics(id),author_id TEXT NOT NULL REFERENCES users(id),
 title TEXT NOT NULL,kind TEXT NOT NULL,body TEXT NOT NULL DEFAULT '', attachment BLOB,filename TEXT,sha256 TEXT, published INTEGER NOT NULL DEFAULT 0,created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS copy_requests(
 id TEXT PRIMARY KEY,pet_id TEXT NOT NULL REFERENCES pets(id),clinic_id TEXT NOT NULL REFERENCES clinics(id),owner_id TEXT NOT NULL REFERENCES users(id),
 status TEXT NOT NULL DEFAULT 'requested' CHECK(status IN ('requested','reviewed','delivered','denied')), reason TEXT DEFAULT '',receipt_at TEXT,created_at TEXT NOT NULL,updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS suggestions(
 id TEXT PRIMARY KEY,owner_id TEXT NOT NULL REFERENCES users(id),pet_id TEXT NOT NULL REFERENCES pets(id),type TEXT NOT NULL,occurred_on TEXT NOT NULL,
 status TEXT NOT NULL DEFAULT 'pending',created_at TEXT NOT NULL,expires_at TEXT NOT NULL,event_id TEXT REFERENCES care_events(id),trace_id TEXT
);
CREATE TABLE IF NOT EXISTS audit(
 id TEXT PRIMARY KEY,actor_id TEXT REFERENCES users(id),action TEXT NOT NULL,object_type TEXT NOT NULL,object_id TEXT NOT NULL,created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS ai_metrics(
 id TEXT PRIMARY KEY,feature TEXT NOT NULL,mode TEXT NOT NULL,status TEXT NOT NULL,latency_ms INTEGER NOT NULL, input_tokens INTEGER,output_tokens INTEGER,
 trace_id TEXT,remote_status TEXT NOT NULL,created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS pet_owner ON pets(owner_id);
CREATE INDEX IF NOT EXISTS grant_clinic ON grants(clinic_id,pet_id,expires_at);
CREATE INDEX IF NOT EXISTS care_pet ON care_events(pet_id,occurred_on DESC);
CREATE INDEX IF NOT EXISTS enc_scope ON encounters(clinic_id,pet_id);
CREATE INDEX IF NOT EXISTS task_pet ON tasks(pet_id,due_on);
CREATE INDEX IF NOT EXISTS doc_scope ON documents(clinic_id,pet_id,published);
CREATE INDEX IF NOT EXISTS sess_user ON sessions(user_id);
"""

SCHEMA_V2 = """
CREATE TABLE IF NOT EXISTS password_reset(
 user_id TEXT PRIMARY KEY REFERENCES users(id), code TEXT NOT NULL, expires TEXT NOT NULL, used INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS request_limits(
 key TEXT PRIMARY KEY, count INTEGER NOT NULL, expires BIGINT NOT NULL
);
CREATE INDEX IF NOT EXISTS request_limits_expiry ON request_limits(expires);
"""

SCHEMA_V3 = """
CREATE TABLE IF NOT EXISTS pet_photos(
 pet_id TEXT PRIMARY KEY REFERENCES pets(id) ON DELETE CASCADE, image BLOB NOT NULL
);
"""


def _install_schema(con, postgres):
    con.execute("CREATE TABLE IF NOT EXISTS schema_migrations (version INTEGER PRIMARY KEY)")
    existing = {entry["version"] for entry in rows(con, "SELECT version FROM schema_migrations")}
    for version, schema in enumerate((SCHEMA_V1, SCHEMA_V2, SCHEMA_V3), start=1):
        if version in existing:
            continue
        if postgres:
            schema = (
                schema.replace(" COLLATE NOCASE", "")
                .replace(" REAL", " DOUBLE PRECISION")
                .replace(" BLOB", " BYTEA")
            )
        for statement in schema.split(";"):
            if statement.strip():
                con.execute(statement)
        if postgres and version == 1:
            con.execute("CREATE UNIQUE INDEX IF NOT EXISTS users_email_nocase ON users (lower(email))")
        con.execute("INSERT INTO schema_migrations (version) VALUES (?)", (version,))


def init():
    if using_postgres():
        with db() as con:
            con.execute(SCHEMA_LOCK)
            _install_schema(con, postgres=True)
        return

    with db() as con:
        con.execute("PRAGMA journal_mode=WAL")
    with db(write=True) as con:
        _install_schema(con, postgres=False)
        con.execute("PRAGMA user_version=3")
    try: DB.chmod(0o600)
    except OSError: pass
def audit(con,user,action,kind,id):
    con.execute("INSERT INTO audit VALUES(?,?,?,?,?,?)",(uid(),user,action,kind,id,now()))
def rows(con,sql,args=()): return [dict(r) for r in con.execute(sql,args).fetchall()]
def row(con,sql,args=()):
    x=con.execute(sql,args).fetchone()
    return dict(x) if x else None

class SQLiteImportError(Exception):
    pass


# Foreign key dependencies come first. Sessions, resets and rate limits start fresh.
IMPORT_TABLES = (
    "clinics", "users", "verifications", "pets", "pet_photos", "grants", "care_events",
    "tasks", "appointments", "encounters", "amendments", "prevention",
    "treatments", "documents", "copy_requests", "suggestions", "audit", "ai_metrics",
)


@contextmanager
def _read_sqlite(source):
    try:
        con = sqlite3.connect(source.as_uri() + "?mode=ro", uri=True, timeout=15)
        try:
            con.execute("BEGIN")
            yield con
        finally:
            con.close()
    except sqlite3.Error as error:
        raise SQLiteImportError("Não foi possível ler um banco SQLite do PetCare válido.") from error


def import_sqlite(source):
    if not using_postgres():
        raise SQLiteImportError("Configure DATABASE_URL com o PostgreSQL de destino.")
    source = Path(source).resolve()
    if not source.is_file():
        raise SQLiteImportError("O arquivo SQLite informado não existe.")

    init()
    with _read_sqlite(source) as old, db(write=True) as new:
        if old.execute("SELECT 1 FROM users WHERE demo<>0 LIMIT 1").fetchone():
            raise SQLiteImportError("A origem contém contas de demonstração. Use uma base de contas reais.")
        if old.execute("PRAGMA foreign_key_check").fetchone():
            raise SQLiteImportError("O arquivo de origem contém referências inválidas.")
        for table in IMPORT_TABLES:
            if row(new, f"SELECT 1 AS present FROM {table} LIMIT 1"):
                raise SQLiteImportError("A importação exige um banco de destino vazio.")

        imported = {}
        for table in IMPORT_TABLES:
            if table == "pet_photos" and not old.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='pet_photos'"
            ).fetchone():
                imported[table] = 0
                continue
            source_rows = old.execute(f"SELECT * FROM {table}")
            # These identifiers come from the old schema and are quoted separately from values.
            columns = ", ".join('"' + column[0].replace('"', '""') + '"' for column in source_rows.description)
            placeholders = ", ".join("?" for _ in source_rows.description)
            statement = f"INSERT INTO {table} ({columns}) VALUES ({placeholders})"
            batch_size = 10 if table in ("documents", "pet_photos") else 500
            count = 0
            while batch := source_rows.fetchmany(batch_size):
                new.executemany(statement, batch)
                count += len(batch)
            imported[table] = count
        return imported


def seed_demo():
    """Only synthetic accounts. Idempotent; never resets user records."""
    if using_postgres():
        raise RuntimeError("Os dados de demonstração exigem um SQLite local separado.")
    init()
    with db(True) as con:
        if row(con,"SELECT id FROM users WHERE email='tutor@demo.invalid'"): return
        clinic,other=uid(),uid()
        for i,name in [(clinic,"Clínica Aurora (demo)"),(other,"Clínica Horizonte (demo)")]:
            con.execute("INSERT INTO clinics VALUES(?,?,?,?,?)",(i,name,"","verified",now()))
        tutor,vet,admin,tutor2,vet2=[uid() for _ in range(5)]
        for i,email,name,role,crm,uf,cl in [
          (tutor,"tutor@demo.invalid","Marina","tutor","","",None),
          (vet,"vet@demo.invalid","Dra. Helena","vet","DEMO-001","PE",clinic),
          (admin,"admin@demo.invalid","Gestor de demonstração","admin","","",None),
          (tutor2,"tutor2@demo.invalid","Carlos","tutor","","",None),
          (vet2,"vet2@demo.invalid","Dr. André","vet","DEMO-002","PE",other)]:
            con.execute("INSERT INTO users(id,email,name,password,role,verified,crm,uf,clinic_id,status,demo,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,1,?)",
                      (i,email,name,password_hash(secrets.token_urlsafe(30)),role,1,crm,uf,cl,"active",now()))
        thor,luna,otherpet=uid(),uid(),uid()
        for i,owner,name,species,breed,birth,weight in [(thor,tutor,"Thor","Cão","Golden Retriever","2023-05-12",28),(luna,tutor,"Luna","Gato","Sem raça definida","2024-06-06",4.2),(otherpet,tutor2,"Milo","Gato","Siamês","2022-10-12",5)]:
            con.execute("INSERT INTO pets(id,owner_id,name,species,breed,birthdate,weight,created_at) VALUES(?,?,?,?,?,?,?,?)",(i,owner,name,species,breed,birth,weight,now()))
        d=date.fromisoformat(today())
        def past(n): return (d-timedelta(days=n)).isoformat()
        def future(n): return (d+timedelta(days=n)).isoformat()
        for pet,owner,ty,delta in [(thor,tutor,"Banho",12),(thor,tutor,"Consulta",84),(thor,tutor,"Alimentação",0),(luna,tutor,"Consulta",25),(luna,tutor,"Escovação",2)]:
            con.execute("INSERT INTO care_events VALUES(?,?,?,?,?,?,?,?)",(uid(),pet,ty,past(delta),"Registro de demonstração","manual",owner,now()))
        for pet,title,ty,delta,status in [(thor,"Trocar a água","Água",0,"pending"),(thor,"Passear com o Thor","Passeio",0,"pending"),(thor,"Alimentação da manhã","Alimentação",0,"done"),(thor,"Próximo banho","Banho",3,"pending"),(luna,"Limpar a caixa de areia","Higiene",0,"pending")]:
            con.execute("INSERT INTO tasks(id,pet_id,title,type,due_on,status,created_at) VALUES(?,?,?,?,?,?,?)",(uid(),pet,title,ty,future(delta),status,now()))
        for pet,cl in [(thor,clinic),(luna,clinic),(otherpet,other)]:
            con.execute("INSERT INTO grants VALUES(?,?,?,?,?,?,?,?)",(uid(),pet,cl,"routine","Acompanhamento de demonstração",days_from(90),None,now()))
        con.execute("INSERT INTO appointments(id,pet_id,clinic_id,title,scheduled_at,status,notes,created_at) VALUES(?,?,?,?,?,?,?,?)",(uid(),thor,clinic,"Consulta de retorno",future(6)+"T09:00","scheduled","",now()))
        con.execute("INSERT INTO encounters(id,pet_id,clinic_id,author_id,occurred_on,complaint,observations,weight,weight_unit,plan,professional_notes,status,published_summary,created_at,finalized_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
          (uid(),thor,clinic,vet,past(84),"Consulta de rotina","Registro sintético",28,"kg","Acompanhar rotina","", "final","Retorno conforme orientação da clínica.",now(),now()))
        con.execute("INSERT INTO encounters(id,pet_id,clinic_id,author_id,occurred_on,complaint,observations,weight,weight_unit,plan,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
          (uid(),thor,clinic,vet,today(),"Relato de apetite reduzido","",28,"","",now()))
