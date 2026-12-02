from pathlib import Path
import os
import re
import subprocess
import sys
import tempfile
import time
from urllib.request import urlopen

from playwright.sync_api import expect, sync_playwright

project = Path.cwd()
output = project / "test-results" / "frontend"
output.mkdir(parents=True, exist_ok=True)
endpoint = "http://127.0.0.1:8766"
email = "tutora-ui@example.com"
first_password = "Forte-Cuidado-telefonema-2026"
new_password = "Nova-Rotina-cachorro-2026"
env = {
    key: value for key, value in os.environ.items()
    if key not in {"DATABASE_URL", "VERCEL", "PETCARE_ENV", "PETCARE_SECURE_COOKIE", "SMTP_HOST", "RESEND_API_KEY", "OPENAI_API_KEY", "PETCARE_ALLOWED_ORIGINS"}
}
env.update({"PETCARE_DEMO": "0", "PETCARE_LOCAL_VERIFICATION": "1", "PYTHONIOENCODING": "utf-8"})

with tempfile.TemporaryDirectory(prefix="petcare-browser-auth-") as temp:
    env["PETCARE_DB"] = str(Path(temp) / "auth.sqlite3")
    log = Path(temp) / "server.log"
    with log.open("w", encoding="utf-8") as stream:
        server = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "app:app", "--host", "127.0.0.1", "--port", "8766"],
            cwd=project, env=env, stdout=stream, stderr=stream,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
    try:
        for _ in range(60):
            try:
                with urlopen(endpoint + "/api/config", timeout=1):
                    break
            except OSError:
                if server.poll() is not None:
                    raise RuntimeError("O servidor de teste encerrou durante a inicialização.")
                time.sleep(.15)
        else:
            raise RuntimeError("O servidor regular não respondeu em loopback.")

        def code_for(purpose):
            for _ in range(50):
                matches = re.findall(r"código local de "+purpose+" para "+re.escape(email)+r": ([A-Za-z0-9_-]{32})", log.read_text(encoding="utf-8"))
                if matches:
                    return matches[-1]
                time.sleep(.1)
            raise AssertionError("O código local solicitado não foi encontrado no log de teste.")

        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(executable_path=os.environ["CHROMIUM_PATH"])
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            page.goto(endpoint)
            expect(page.get_by_role("button", name="Testar tutor")).to_have_count(0)
            page.get_by_role("button", name="Sou tutor").click()
            page.get_by_role("button", name="Criar conta", exact=True).click()
            page.get_by_role("textbox", name="Nome", exact=True).fill("Tutora UI")
            page.get_by_role("textbox", name="E-mail").fill(email)
            page.get_by_label("Senha (mínimo 12 caracteres)").fill(first_password)
            page.get_by_role("button", name="Criar conta", exact=True).click()
            expect(page.get_by_role("heading", name="Confirme seu e-mail")).to_be_visible()
            original = code_for("verificação")
            page.get_by_role("button", name="Reenviar código").click()
            expect(page.get_by_role("textbox", name="E-mail")).to_have_value(email)
            page.get_by_role("button", name="Solicitar novo código").click()
            expect(page.get_by_role("heading", name="Confirme seu e-mail")).to_be_visible()
            verification = code_for("verificação")
            assert verification != original
            page.get_by_role("textbox", name="Código").fill(verification)
            page.get_by_role("button", name="Confirmar e-mail", exact=True).click()
            expect(page.get_by_role("heading", name="Entrar como tutor")).to_be_visible()
            page.get_by_role("button", name="Esqueci minha senha").click()
            expect(page.get_by_role("textbox", name="E-mail")).to_have_value(email)
            page.get_by_role("button", name="Solicitar código").click()
            expect(page.get_by_role("heading", name="Escolha uma nova senha")).to_be_visible()
            page.screenshot(path=str(output / "11-recuperacao.png"), full_page=True)
            page.get_by_role("textbox", name="Código").fill(code_for("recuperação"))
            page.get_by_label("Nova senha (mínimo 12 caracteres)").fill(new_password)
            page.get_by_role("button", name="Alterar senha").click()
            expect(page.get_by_role("heading", name="Entrar como tutor")).to_be_visible()
            page.get_by_label("Senha", exact=True).fill(new_password)
            page.get_by_role("button", name="Entrar", exact=True).click()
            expect(page.get_by_role("heading", name="Seu primeiro pet")).to_be_visible(timeout=30000)
            page.get_by_role("button", name="Abrir assistente").click()
            expect(page.get_by_role("heading", name="O que você quer saber?")).to_be_visible()
            page.get_by_role("button", name="Rotina do pet", exact=True).click()
            expect(page.get_by_role("heading", name="Seu pet ainda não tem um perfil")).to_be_visible()
            browser.close()
        print("Edge regular: cadastro, reenvio, confirmação, recuperação por código, login e chat sem pet verificados.")
    finally:
        server.terminate()
        server.wait(timeout=10)
