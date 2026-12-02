import os
from pathlib import Path
from playwright.sync_api import expect, sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.environ["CHROMIUM_PATH"])
    page = browser.new_page(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
    page.goto("http://127.0.0.1:8765")
    page.keyboard.press("Tab")
    expect(page.get_by_role("link",name="Pular para o conteúdo")).to_be_focused()
    page.keyboard.press("Enter")
    expect(page.locator("#main")).to_be_focused()
    page.get_by_role("button", name="Testar tutor").click()
    page.get_by_role("button", name="Assistente IA", exact=True).click()
    composer = page.get_by_role("textbox", name="Sua mensagem")
    composer.focus()
    assert composer.evaluate("(e)=>getComputedStyle(e).outlineWidth") == "3px"
    assert composer.evaluate("(e)=>e.getBoundingClientRect().bottom < document.querySelector('.nav').getBoundingClientRect().top")
    assert page.get_by_role("button",name="Dúvidas gerais").evaluate("(e)=>e.getBoundingClientRect().height") >= 44
    held = []
    page.route("**/api/ai/tutor", lambda route: held.append(route))
    composer.fill("Dia a dia: " + "a" * 950)
    page.get_by_role("button", name="Enviar").click()
    spinner = page.locator(".chat-loading .spinner")
    expect(spinner).to_be_visible()
    assert spinner.evaluate("(e)=>getComputedStyle(e).animationName") == "none"
    page.screenshot(path=str(Path.cwd()/"test-results/frontend/12-assistente-carregando.png"),full_page=True)
    assert held
    held[0].fulfill(json={"answer":"B" * 2400, "intent":"knowledge", "sources": []})
    expect(page.locator(".answer .bubble")).to_contain_text("B" * 100)
    assert page.evaluate("document.documentElement.scrollWidth === window.innerWidth")
    assert page.locator("#conversation").evaluate("(e)=> e.scrollHeight > e.clientHeight")
    browser.close()
print("Edge 390×844: atalho de acesso, foco de 3px, alvos de 44px, movimento reduzido e mensagens longas verificados.")
