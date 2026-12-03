"""Browser E2E: run a fresh synthetic server first; uses installed Chromium."""
import io, os, random
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright, expect
ROOT=Path(__file__).resolve().parents[1]
URL=os.getenv("PETCARE_TEST_URL","http://127.0.0.1:8765")
S=Path(os.environ.get("PETCARE_SCREENSHOTS_DIR", ROOT/"docs"/"screenshots"))
S.mkdir(parents=True,exist_ok=True)
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH") or None)
    ctx=browser.new_context(viewport={"width":1440,"height":900},device_scale_factor=1)
    page=ctx.new_page()
    errors=[]; http=[]
    page.on("pageerror",lambda e:errors.append(str(e)))
    page.on("response",lambda r:http.append((r.status,r.url)) if r.status>=400 and not r.url.endswith("/api/me") else None)
    page.goto(URL);expect(page.get_by_role("button",name="Testar tutor")).to_be_visible()
    page.screenshot(path=str(S/"01-entrada.png"),full_page=True)
    page.get_by_role("button",name="Testar tutor").click()
    expect(page.get_by_role("heading",name="Oi, Marina! Cuidados de Thor.")).to_be_visible()
    page.screenshot(path=str(S/"02-tutor.png"),full_page=True)
    page.get_by_role("button",name="Minha conta").click()
    expect(page.get_by_role("heading",name="Minha conta")).to_be_visible()
    expect(page.get_by_role("button",name="Minha conta")).to_have_attribute("aria-current","page")
    expect(page.get_by_text("tutor@demo.invalid")).to_be_visible()
    page.screenshot(path=str(S/"13-conta-tutor.png"),full_page=True)
    def fail_logout(route):
        route.fulfill(status=503, json={"detail":"Falha simulada."})
    page.route("**/api/auth/logout", fail_logout)
    with page.expect_response("**/api/auth/logout") as logout_failure:
        page.get_by_role("button",name="Sair da conta").click()
    assert logout_failure.value.status == 503
    http.remove((logout_failure.value.status, logout_failure.value.url))
    expect(page.get_by_text("Não foi possível sair da conta. Tente novamente.")).to_be_visible()
    expect(page.get_by_role("heading",name="Minha conta")).to_be_visible()
    page.unroute("**/api/auth/logout", fail_logout)
    page.get_by_role("button",name="Início",exact=True).click()
    page.get_by_role("button",name="Registrar cuidado").click()
    expect(page.get_by_role("dialog")).to_be_visible()
    page.locator("#modal-form select[name=type]").select_option("Escovação")
    page.locator("#modal-form textarea[name=notes]").fill("Teste E2E")
    page.locator("#modal-form button[type=submit]").click()
    expect(page.get_by_role("dialog")).not_to_be_visible()
    page.get_by_role("button",name="Meus pets",exact=True).click()
    page.get_by_role("button",name="Cadastrar pet").click()
    page.get_by_label("Nome do pet").fill("Mel")
    page.locator("#modal-form select[name=sex]").select_option("Fêmea")
    page.locator("#modal-form button[type=submit]").click()
    expect(page.get_by_role("heading",name="Oi, Marina! Cuide da Mel.")).to_be_visible()
    page.get_by_role("button",name="Meus pets",exact=True).click()
    mel = page.locator(".pet-card").filter(has=page.get_by_role("heading",name="Mel",exact=True))
    mel.get_by_role("button",name="Abrir perfil").click()
    original = Image.new("RGB", (40, 30), (128, 100, 230))
    large = Image.frombytes("RGB", (1200, 850), random.Random(10).randbytes(1200 * 850 * 3))
    for action, photo, expected_width in [("Adicionar foto", original, 40), ("Trocar foto", large, 1024)]:
        buffer = io.BytesIO()
        with photo:
            photo.save(buffer, format="PNG")
        if action == "Trocar foto":
            assert buffer.tell() > 2 * 1024 * 1024
        page.get_by_role("button",name=action,exact=True).click()
        page.get_by_label("Selecione uma foto").set_input_files({"name":"mel.png","mimeType":"image/png","buffer":buffer.getvalue()})
        page.get_by_role("button",name="Salvar foto").click()
        expect(page.get_by_role("dialog")).not_to_be_visible()
        page.wait_for_function("width => document.querySelector('.pet-photo img')?.naturalWidth === width", arg=expected_width)
    page.screenshot(path=str(S/"14-perfil-pet-com-foto.png"),full_page=True)
    page.reload()
    page.get_by_role("button",name="Meus pets",exact=True).click()
    page.wait_for_function("() => [...document.querySelectorAll('.pet-card .pet-photo img')].some(img => img.naturalWidth === 1024)")
    mel.get_by_role("button",name="Abrir perfil").click()
    page.get_by_role("button",name="Remover foto").click()
    page.get_by_role("dialog").get_by_role("button",name="Remover foto").click()
    expect(page.get_by_role("button",name="Adicionar foto")).to_be_visible()
    expect(page.locator(".pet-photo img")).to_have_count(0)
    navigation = page.get_by_role("navigation",name="Navegação principal").element_handle()
    page.get_by_role("button",name="Assistente IA",exact=True).click()
    expect(page.get_by_role("heading",name="Assistente IA")).to_be_visible()
    expect(page.get_by_role("button",name="Assistente IA",exact=True)).to_have_attribute("aria-current","page")
    assert page.evaluate("(navigation) => navigation === document.querySelector('.nav')", navigation)
    expect(page.get_by_role("heading",name="O que você quer saber?")).to_be_visible()
    page.screenshot(path=str(S/"08-assistente-desktop.png"),full_page=True)
    female_question = "Posso oferecer manga para minha cadela?"
    page.get_by_role("button",name="Alimentação " + female_question).press("Enter")
    composer=page.get_by_role("textbox",name="Sua mensagem")
    expect(composer).to_be_focused()
    expect(composer).to_have_value(female_question)

    requests=[]
    def intercept_answer(route):
        requests.append(route.request.post_data_json)
        route.fulfill(json={
            "answer":"Veja a orientação geral 【1】.","intent":"knowledge","mode":"generativa",
            "sources":[{"title":"Fonte de teste","url":"https://example.com/guia"}],
        })
    page.route("**/api/ai/tutor",intercept_answer)
    page.get_by_role("button",name="Enviar").click()
    expect(page.get_by_role("link",name="Fonte 1: Fonte de teste")).to_have_attribute("href","https://example.com/guia")
    assert requests[0]=={"scope":"general","pet_id":None,"message":female_question,"history":[]}
    composer.fill("E para gatos?")
    page.get_by_role("button",name="Enviar").click()
    expect(page.get_by_text("Veja a orientação geral",exact=False)).to_have_count(2)
    assert [m["role"] for m in requests[1]["history"]]==["user","assistant"]
    page.unroute("**/api/ai/tutor",intercept_answer)

    if page.get_by_text("IA geral indisponível",exact=True).is_visible():
        composer.fill("O que devo considerar ao oferecer um petisco?")
        with page.expect_response(lambda r:r.url.endswith("/api/ai/tutor") and r.status==503) as unavailable:
            page.get_by_role("button",name="Enviar").click()
        http.remove((unavailable.value.status,unavailable.value.url))
        expect(page.locator("#conversation [role=alert]")).to_contain_text("O assistente de perguntas gerais está indisponível.")
        expect(composer).to_have_value("O que devo considerar ao oferecer um petisco?")

    composer.fill("Meu cachorro comeu chocolate agora")
    page.get_by_role("button",name="Enviar").click()
    expect(page.get_by_text("Atenção veterinária",exact=True)).to_be_visible()
    page.evaluate("window.scrollTo(0,0)")
    page.screenshot(path=str(S/"10-assistente-respostas.png"),full_page=True)
    page.get_by_label("Selecionar pet").select_option(label="Thor")
    page.get_by_role("button",name="Rotina do pet",exact=True).click()
    page.get_by_placeholder("Ex.: Dei banho ontem").fill("Dei banho ontem")
    page.get_by_role("button",name="Enviar").click()
    expect(page.get_by_role("button",name="Revisar e confirmar")).to_be_visible()
    page.screenshot(path=str(S/"03-assistente.png"),full_page=True)
    page.get_by_role("button",name="Revisar e confirmar").click()
    page.locator("#modal-form button[type=submit]").click()
    expect(page.get_by_text("Cuidado registrado com sua confirmação.")).to_be_visible()
    page.get_by_role("button",name="Meus pets",exact=True).click()
    expect(page.get_by_role("heading",name="Meus pets")).to_be_visible()
    page.locator(".pet-card").filter(has=page.get_by_role("heading",name="Thor",exact=True)).get_by_role("button",name="Abrir perfil").click()
    page.get_by_role("button",name="Histórico",exact=True).click()
    expect(page.get_by_text("Teste E2E")).to_be_visible()
    page.get_by_role("button",name="Trocar perfil").click()
    page.get_by_role("button",name="Veterinária · Clínica Aurora").click()
    expect(page.get_by_role("heading",name="Bom trabalho, Dra. Helena!")).to_be_visible()
    page.screenshot(path=str(S/"04-veterinario.png"),full_page=True)
    page.get_by_role("button",name="Revisão IA",exact=True).click()
    expect(page.get_by_role("heading",name="Revisão IA")).to_be_visible()
    page.get_by_role("button",name="Analisar",exact=True).first.click()
    expect(page.get_by_role("heading",name="Peso sem unidade válida")).to_be_visible()
    page.screenshot(path=str(S/"05-revisao.png"),full_page=True)
    page.get_by_role("button",name="Abrir rascunho",exact=True).click()
    expect(page.get_by_role("dialog")).to_be_visible()
    page.get_by_role("button",name="Editar rascunho").click()
    page.locator("#modal-form textarea[name=observations]").fill("Observação fictícia")
    page.locator("#modal-form select[name=weight_unit]").select_option("kg")
    page.locator("#modal-form textarea[name=plan]").fill("Plano de demonstração")
    page.locator("#modal-form button[type=submit]").click()
    expect(page.get_by_role("dialog")).not_to_be_visible()
    page.get_by_role("button",name="Pacientes",exact=True).click()
    expect(page.get_by_role("heading",name="Pacientes")).to_be_visible()
    page.get_by_role("button",name="Trocar perfil").click()
    page.get_by_role("button",name="Gestor · observabilidade").click()
    page.get_by_role("button",name="Observabilidade",exact=True).click()
    expect(page.get_by_role("heading",name="Observabilidade")).to_be_visible()
    page.screenshot(path=str(S/"06-observabilidade.png"),full_page=True)
    mobile=browser.new_context(viewport={"width":390,"height":844},device_scale_factor=1,is_mobile=True,has_touch=True)
    m=mobile.new_page();m.on("pageerror",lambda e:errors.append(str(e)));m.goto(URL)
    m.get_by_role("button",name="Testar tutor").click()
    expect(m.get_by_role("heading",name="Oi, Marina! Cuidados de Thor.")).to_be_visible()
    m.screenshot(path=str(S/"07-mobile.png"),full_page=True)
    assert m.evaluate("document.documentElement.scrollWidth <= window.innerWidth"),"Horizontal overflow on mobile"
    nav = m.get_by_role("navigation",name="Navegação principal")
    for button in nav.get_by_role("button").all():
        assert button.bounding_box()["height"] >= 44,"Mobile navigation target too small"
        assert button.locator(".icon").bounding_box()["width"] >= 24,"Mobile navigation icon too small"
    m.get_by_role("button",name="Minha conta").click()
    expect(m.get_by_role("heading",name="Minha conta")).to_be_visible()
    assert m.evaluate("document.documentElement.scrollWidth <= window.innerWidth"),"Account overflow"
    m.screenshot(path=str(S/"15-conta-tutor-mobile.png"),full_page=True)
    m.get_by_role("button",name="Agenda",exact=True).click()
    expect(m.get_by_role("heading",name="Agenda")).to_be_visible()
    assert m.evaluate("document.documentElement.scrollWidth <= window.innerWidth"),"Agenda overflow"
    m.get_by_role("button",name="Assistente IA",exact=True).click()
    expect(m.get_by_role("heading",name="O que você quer saber?")).to_be_visible()
    m.screenshot(path=str(S/"09-assistente-mobile.png"),full_page=True)
    assert m.evaluate("document.documentElement.scrollWidth <= window.innerWidth"),"Assistant overflow"
    assert m.evaluate("document.querySelector('#chat-message').getBoundingClientRect().bottom < document.querySelector('.nav').getBoundingClientRect().top"),"Message input is hidden by mobile navigation"
    assert not errors,errors
    assert not http,http
    print("Browser: login, conta do tutor, fotos, perguntas com fontes, rotina, perfil vet, revisão, observabilidade e mobile — OK.")
    browser.close()
