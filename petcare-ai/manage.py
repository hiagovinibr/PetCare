"""Administrative commands for a local or hosted PetCare database."""
import argparse
import getpass
import re

from run import load_env

load_env()

from db import SQLiteImportError, audit, db, import_sqlite, init, now, password_hash, row, uid, using_postgres


def create_admin(args):
    email = args.email.lower()
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email) or email.endswith("@demo.invalid"):
        raise SystemExit("E-mail inválido.")
    password = getpass.getpass("Senha (mínimo 12 caracteres): ")
    if not 12 <= len(password) <= 128 or len(set(password)) < 5:
        raise SystemExit("Senha insuficiente.")
    if password != getpass.getpass("Repita a senha: "):
        raise SystemExit("Senhas diferentes.")
    with db(write=True) as con:
        if row(con, "SELECT id FROM users WHERE lower(email)=?", (email,)):
            raise SystemExit("Conta já existe.")
        user_id = uid()
        con.execute(
            "INSERT INTO users(id,email,name,password,role,verified,status,created_at) "
            "VALUES(?,?,?,?, 'admin',1,'active',?)",
            (user_id, email, args.name, password_hash(password), now()),
        )
        audit(con, user_id, "admin.create", "user", user_id)
    print("Administrador criado. Entre pela tela de login e configure a autenticação em duas etapas.")


def list_professionals():
    with db() as con:
        for professional in con.execute(
            "SELECT u.name,u.email,u.crm,u.uf,c.name company,u.status,u.verified "
            "FROM users u JOIN clinics c ON c.id=u.clinic_id WHERE u.role='vet' AND u.demo=0"
        ):
            print(dict(professional))


def main():
    parser = argparse.ArgumentParser(description="Administração do PetCare AI")
    commands = parser.add_subparsers(dest="command", required=True)
    admin = commands.add_parser("create-admin", help="Cria um operador e solicita a senha de forma interativa")
    admin.add_argument("--email", required=True)
    admin.add_argument("--name", required=True)
    commands.add_parser("list-professionals", help="Lista profissionais e a situação das contas")
    commands.add_parser("init-db", help="Aplica as migrações do banco configurado")
    importer = commands.add_parser("import-sqlite", help="Copia uma base SQLite real para um PostgreSQL vazio")
    importer.add_argument("--source", required=True, help="Caminho para a base SQLite de origem")
    args = parser.parse_args()

    if args.command == "import-sqlite":
        try:
            imported = import_sqlite(args.source)
        except SQLiteImportError as error:
            raise SystemExit(str(error)) from error
        print(f"Importação concluída. Foram copiados {sum(imported.values())} registros.")
        return

    init()
    if args.command == "create-admin":
        create_admin(args)
    elif args.command == "list-professionals":
        list_professionals()
    else:
        engine = "PostgreSQL" if using_postgres() else "SQLite"
        print(f"Banco {engine} atualizado.")


if __name__ == "__main__":
    main()
