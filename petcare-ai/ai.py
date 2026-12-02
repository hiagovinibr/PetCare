"""AI gateway. No model receives unrestricted database access or write tools.
Optional configured LLM, local deterministic fallback clearly marked."""
from pathlib import Path
import os,json,re,time,unicodedata
from datetime import date,timedelta
from urllib.parse import urlparse
import httpx
from db import db,uid,now,today
KINDS=["Banho","Consulta","Alimentação","Água","Passeio","Escovação","Higiene","Peso","Medicamento","Vacina","Outro"]
PAIRS={"banho":"Banho","veterinario":"Consulta","consulta":"Consulta","racao":"Alimentação","alimentacao":"Alimentação","comeu":"Alimentação","agua":"Água","passeio":"Passeio","passeei":"Passeio","escov":"Escovação","areia":"Higiene","higiene":"Higiene","peso":"Peso","vacina":"Vacina","medicamento":"Medicamento"}
PROMPTS=Path(__file__).parent/"prompts"
VET_DOMAINS = (
    "wsava.org", "aspca.org", "avma.org", "aaha.org", "merckvetmanual.com",
    "vcahospitals.com", "vet.cornell.edu", "vetmed.ucdavis.edu", "vet.tufts.edu",
    "icatcare.org", "fda.gov", "cfmv.gov.br",
)
TOXIC_FOODS = {
    "title": "ASPCA Poison Control · Alimentos a evitar",
    "url": "https://www.aspca.org/pet-care/aspca-poison-control/people-foods-avoid-feeding-your-pets",
}
URGENT_ANSWER = "Procure atendimento veterinário de urgência agora. Não espere uma resposta pelo chat."
TOXIC_INGESTION = r"\b(?:comeu|ingeriu|engoliu|lambeu|bebeu|dei|pegou|roubou|se intoxicou|acabou de comer)\b"
TOXIC_INGREDIENTS = r"\b(?:chocolates?|cacau|cafeina|cafe|uvas?(?:-passas?)?|passas?|xilitol|xylitol|cebolas?|alho|macadamias?|alcool|massa crua|veneno)\b"
MARKDOWN_LINK = re.compile(r"\[([^\]]+)\]\(https?://[^\s)]+\)")


class KnowledgeUnavailable(Exception):
    pass


def norm(s):return "".join(c for c in unicodedata.normalize("NFD",s.lower()) if unicodedata.category(c)!="Mn")
def knowledge_enabled():
    return bool(os.getenv("OPENAI_API_KEY", "").strip())


def professional_ai_enabled():
    return bool(os.getenv("AI_BASE_URL") and os.getenv("AI_MODEL") and os.getenv("AI_ALLOW_CONTEXT") == "1")


def mode():
    return "generativa" if knowledge_enabled() else "local"


def emergency(text):
    s=norm(text)
    if re.search(r"\b(?:(?:nao consegue|nao esta conseguindo) (?:urinar|respirar|fazer xixi)|"
                 r"dificuldade para respirar|sangramento intenso|foi atropelad[oa]|"
                 r"esta (?:engasgando|engasgad[oa])|sem respirar|convulsionando|"
                 r"teve (?:uma )?convuls(?:ao|oes)|desmaiou|envenenad[oa])\b", s):
        return True
    for sentence in re.split(r"[.!?;\n]", s):
        ingestion = re.search(TOXIC_INGESTION, sentence)
        if ingestion and re.search(TOXIC_INGREDIENTS, sentence):
            prefix = sentence[:ingestion.start()]
            suspected = re.search(r"\b(?:nao sei se|acho que|talvez|suspeito que|pode ter)\b", prefix)
            if suspected or not re.search(r"\b(?:se|nao|nunca)\b[^,]*$", prefix):
                return True
    return False


def safety_answer(text):
    if not emergency(text):
        return None
    sources = []
    answer = URGENT_ANSWER
    if re.search(TOXIC_INGREDIENTS, norm(text)):
        answer += " Leve a embalagem ou anote o que foi ingerido. Evite induzir vômito por conta própria."
        sources = [TOXIC_FOODS]
    return {"intent": "safety", "answer": answer, "sources": sources, "mode": "local"}


def verified_source(annotation):
    url = annotation.get("url", "")
    title = annotation.get("title", "")
    if annotation.get("type") != "url_citation" or not isinstance(url, str) or not isinstance(title, str):
        return None
    if re.search(r"[\\\x00-\x20\x7f]", url):
        return None
    try:
        parsed = urlparse(url)
        host = parsed.hostname or ""
        if parsed.scheme == "https" and not parsed.username and not parsed.password and parsed.port in (443, None):
            if any(host == domain or host.endswith("." + domain) for domain in VET_DOMAINS):
                return {"url": url, "title": title.strip()[:200] or host}
    except ValueError:
        return None
    return None


def read_knowledge_response(data):
    if data.get("status") != "completed":
        raise KnowledgeUnavailable
    texts, sources = [], {}
    for item in data.get("output", []):
        if item.get("type") != "message" or item.get("role") != "assistant":
            continue
        for part in item.get("content", []):
            if part.get("type") != "output_text":
                continue
            text = part["text"]
            hyperlinks = list(MARKDOWN_LINK.finditer(text))
            markers = {}
            for annotation in part.get("annotations", []):
                source = verified_source(annotation)
                if source:
                    number = len(sources) + 1
                    number, _ = sources.setdefault(source["url"], (number, source))
                    end = annotation.get("end_index")
                    if not isinstance(end, int) or not 0 < end <= len(text):
                        end = len(text)
                    end = next((link.end() for link in hyperlinks if link.start() <= end < link.end()), end)
                    markers.setdefault(end, set()).add(number)
            for position in sorted(markers, reverse=True):
                badges = "".join(f" 【{number}】" for number in sorted(markers[position]))
                text = text[:position] + badges + text[position:]
            texts.append(text)
    answer = "\n\n".join(texts).strip()
    # Citation URLs are rendered as separate links from validated API annotations.
    answer = MARKDOWN_LINK.sub(r"\1", answer)
    if not answer or not sources:
        return {
            "intent": "clarify",
            "answer": "Não encontrei uma fonte veterinária que sustente uma resposta. Se puder, informe a espécie e mais detalhes sobre o alimento ou a situação.",
            "sources": [],
            "mode": "generativa",
        }
    return {
        "intent": "knowledge", "answer": answer,
        "sources": [source for _, source in sources.values()], "mode": "generativa",
    }


def knowledge_answer(text, history=()):
    start = time.monotonic()
    safety = safety_answer(text)
    if safety:
        record("tutor-knowledge", local_meta(), start)
        return safety
    if not knowledge_enabled():
        raise KnowledgeUnavailable

    meta = {"mode": "generativa", "status": "error", "remote": "disabled"}
    try:
        # The only conversation input is the text entered for general questions.
        payload = {
            "model": os.getenv("OPENAI_MODEL", "").strip() or "gpt-5.4-mini",
            "instructions": (PROMPTS / "knowledge.txt").read_text(encoding="utf-8"),
            "input": [*history, {"role": "user", "content": text}],
            "tools": [{"type": "web_search", "filters": {"allowed_domains": list(VET_DOMAINS)}}],
            "tool_choice": "required",
            "reasoning": {"effort": "low"},
            "max_tool_calls": 3,
            "max_output_tokens": 1600,
            "store": False,
        }
        with httpx.Client(timeout=httpx.Timeout(45, connect=6), follow_redirects=False) as http:
            response = http.post(
                "https://api.openai.com/v1/responses",
                headers={"Authorization": "Bearer " + os.environ["OPENAI_API_KEY"].strip()},
                json=payload,
            )
            response.raise_for_status()
            data = response.json()
        usage = data.get("usage") or {}
        meta.update(input=usage.get("input_tokens"), output=usage.get("output_tokens"))
        answer = read_knowledge_response(data)
        meta["status"] = "ok" if answer["sources"] else "no_evidence"
        return answer
    except (httpx.HTTPError, OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        raise KnowledgeUnavailable from exc
    finally:
        record("tutor-knowledge", meta, start)
FAQ={
 "agenda":"Na Agenda, escolha um pet e crie um cuidado ou compromisso. Use a data indicada pela clínica ou escolhida por você. O PetCare não define intervalos médicos.",
 "historico":"Em Meus pets, abra o perfil e consulte a aba Histórico. Registre a data real de cada cuidado; o painel calcula quantos dias se passaram.",
 "compartilhar":"Em Meus pets, abra Orientações da clínica e compartilhe os dados escolhidos com uma clínica verificada. O vínculo tem prazo e pode ser revogado.",
 "documentos":"Em Orientações da clínica, veja documentos publicados e solicite cópia do prontuário. A clínica confere a identidade e prepara a entrega.",
 "alimentacao":"Registre os horários e o consumo observado em Alimentação e Água. Alterações no apetite devem ser discutidas com o veterinário; a plataforma não determina porções nem dietas.",
 "higiene":"Registre banhos, escovação e outros cuidados após realizá-los. O intervalo deve ser adequado ao pet e à orientação do veterinário, sem regra universal de frequência."}

def derive(text, events, tasks):
    s=norm(text); d=date.fromisoformat(today())
    k=next((v for a,v in PAIRS.items() if a in s),None)
    safety=safety_answer(text)
    if safety:return safety
    if any(x in s for x in ["dose","diagnost","prescrev","qual remedio","medicar","tratamento"]):return {"intent":"query","answer":"Não posso prescrever, diagnosticar ou alterar tratamentos. Consulte o médico-veterinário responsável."}
    if any(x in s for x in ("como ","onde ","qual a funcao","o que e")):
        topic=next((name for name,words in [("compartilhar",("compartilh","vincul","clinica")),("documentos",("documento","prontuario","copia")),("historico",("historico",)),("agenda",("agenda","lembrete","compromisso")),("alimentacao",("racao","aliment","agua")),("higiene",("banho","higiene","escov"))] if any(w in s for w in words)),None)
        if topic:return {"intent":"query","answer":FAQ[topic]}
    if k and any(t in s for t in ("dei ","regist","fiz ","levei","passeei","escovei","comeu","bebeu","troquei","limpei","tomei")) and "?" not in text and k!="Vacina" and k!="Medicamento":
        dt=None
        if "anteontem" in s:dt=d-timedelta(days=2)
        elif "ontem" in s:dt=d-timedelta(days=1)
        elif "hoje" in s:dt=d
        else:
            m=re.search(r"\b(\d{4}-\d{2}-\d{2})\b",s)
            if m:
                try:dt=date.fromisoformat(m.group(1))
                except ValueError:pass
        if not dt:return {"intent":"clarify","answer":f"Qual foi a data de {k.lower()}? Informe hoje, ontem ou uma data (AAAA-MM-DD)."}
        if dt>d:return {"intent":"clarify","answer":"A data de um cuidado realizado não pode ser futura. Use a agenda para planejar."}
        return {"intent":"propose","type":k,"date":dt.isoformat(),"answer":"Confira os dados antes de registrar."}
    if k:
        matches=[e for e in events if e["type"]==k]
        if matches:
            e=matches[0]; n=(d-date.fromisoformat(e["occurred_on"])).days
            return {"intent":"query","answer":f"Último registro de {k.lower()}: {e['occurred_on'][8:]}/{e['occurred_on'][5:7]}/{e['occurred_on'][:4]} (há {n} dia(s)).","evidence":[e["id"]]}
        return {"intent":"query","answer":f"Ainda não há registro de {k.lower()} para o pet selecionado."}
    if any(x in s for x in ["pendente","agenda","proxim","tarefa","hoje"]):
        pending=[t for t in tasks if t["status"]=="pending"][:6]
        return {"intent":"query","answer":"Próximos cuidados: "+("; ".join(t["title"]+" em "+t["due_on"] for t in pending) if pending else "nenhum cadastrado."),"evidence":[t["id"] for t in pending]}
    if any(x in s for x in ["resumo","rotina","semana"]):
        return {"intent":"query","answer":f"Há {len(events)} registros recentes e {sum(t['status']=='pending' for t in tasks)} cuidados pendentes. Confira o histórico e a agenda."}
    return {"intent":"clarify","answer":"Posso informar os últimos cuidados, listar pendências e preparar registros como “Dei banho ontem”. Para perguntas sobre alimentação e comportamento, use Dúvidas gerais."}
def findings(enc):
    res=[]
    for field,label in [("complaint","Relato do responsável"),("observations","Observações"),("plan","Plano registrado")]:
        if not (enc.get(field) or "").strip():res.append({"field":field,"title":label+" ausente","reason":"Campo sem informação no rascunho.","evidence":"Campo "+label,"suggestion":"Confira se o campo é aplicável e registre a informação adequada."})
    if enc.get("weight") is not None and enc.get("weight_unit") not in ("kg","g"):
        res.append({"field":"weight_unit","title":"Peso sem unidade válida","reason":"O peso tem valor, mas a unidade está ausente ou inválida.","evidence":"Campo peso/unidade","suggestion":"Confirme a unidade na fonte original."})
    return res
def client():
    if not (os.getenv("LANGFUSE_PUBLIC_KEY") and os.getenv("LANGFUSE_SECRET_KEY")):return None
    try:
        from langfuse import get_client
        return get_client()
    except Exception:return None
def invoke(feature, prompt_name, payload):
    base=os.getenv("AI_BASE_URL","").rstrip("/")
    # Server operator supplies a trusted endpoint. Reject plaintext non-loopback.
    url=urlparse(base)
    if url.scheme!="https" and not (url.scheme=="http" and url.hostname in ("localhost","127.0.0.1","::1")):
        raise ValueError("Endpoint de IA deve usar HTTPS ou loopback.")
    prompt=(PROMPTS/prompt_name).read_text(encoding="utf-8")
    headers={"Content-Type":"application/json"}
    if os.getenv("AI_API_KEY"):headers["Authorization"]="Bearer "+os.environ["AI_API_KEY"]
    # Explicit SDK instrumentation with only counts/status, never original payload.
    model=os.environ["AI_MODEL"]; lf=client(); gen=None; trace=None; token_in=None; token_out=None; remote="disabled"; start=time.monotonic()
    try:
        if lf:
            try:
                gen=lf.start_observation(name="petcare."+feature,as_type="generation",model=model,version="2.0.0",input={"schema":prompt_name,"size":len(json.dumps(payload))})
                trace=gen.trace_id;remote="queued"
            except Exception:remote="error"
        with httpx.Client(timeout=25,follow_redirects=False) as http:
            resp=http.post(base+"/chat/completions",headers=headers,json={"model":model,"messages":[{"role":"system","content":prompt},{"role":"user","content":json.dumps(payload,ensure_ascii=False)}],"temperature":0.1,"max_tokens":550,"response_format":{"type":"json_object"}})
            resp.raise_for_status(); data=resp.json()
        usage=data.get("usage") or {};token_in=usage.get("prompt_tokens");token_out=usage.get("completion_tokens")
        result=json.loads(data["choices"][0]["message"]["content"])
        if not isinstance(result,dict):raise ValueError("JSON inválido")
        status="ok"
        if gen:
            try:gen.update(output={"status":"ok"},usage_details={k:v for k,v in {"input":token_in,"output":token_out}.items() if isinstance(v,int)})
            except Exception:remote="error"
        return result,{"mode":"generativa","status":status,"input":token_in,"output":token_out,"trace_id":trace,"remote":remote}
    except Exception:
        if gen:
            try:gen.update(level="ERROR",output={"status":"error"})
            except Exception:pass
        return None,{"mode":"generativa","status":"error","input":token_in,"output":token_out,"trace_id":trace,"remote":remote}
    finally:
        if gen:
            try:gen.end()
            except Exception:pass
def feedback(trace_id, accepted):
    lf=client()
    if lf and trace_id:
        try:lf.create_score(name="tutor_confirmation",value=1 if accepted else 0,trace_id=trace_id,data_type="BOOLEAN")
        except Exception:pass
def record(feature,meta,start):
    if not meta.get("trace_id") and (os.getenv("LANGFUSE_PUBLIC_KEY") and os.getenv("LANGFUSE_SECRET_KEY")):
        lf=client()
        if lf:
            try:
                span=lf.start_observation(name="petcare."+feature+".local",input={"mode":meta["mode"]},version="2.0.0")
                meta["trace_id"]=span.trace_id;span.update(output={"status":meta["status"]});span.end();meta["remote"]="queued"
            except Exception:meta["remote"]="error"
        else:meta["remote"]="unavailable"
    with db(True) as con:
        con.execute("INSERT INTO ai_metrics VALUES(?,?,?,?,?,?,?,?,?,?)",(uid(),feature,meta.get("mode","local"),meta.get("status","ok"),round((time.monotonic()-start)*1000),meta.get("input"),meta.get("output"),meta.get("trace_id"),meta.get("remote","disabled"),now()))
def local_meta():return {"mode":"local","status":"ok","remote":"disabled","trace_id":None}
def tutor_answer(text,events,tasks):
    start = time.monotonic()
    result = derive(text, events, tasks)
    meta = local_meta()
    record("tutor", meta, start)
    result["mode"] = "local"
    result["trace_id"] = meta.get("trace_id")
    return result
def pro_review(enc):
    start=time.monotonic(); result=findings(enc); meta=local_meta()
    if professional_ai_enabled():
        try:
            # Only field-presence flags and unit consistency, no clinical prose sent.
            payload={"fields":{k:bool(enc.get(k)) for k in ["complaint","observations","plan"]},"weight_present":enc.get("weight") is not None,"unit_valid":enc.get("weight_unit") in ("kg","g"),"rule_findings":[f["field"] for f in result]}
            candidate,meta=invoke("pro-review","pro.txt",payload)
            if candidate and isinstance(candidate.get("prioritized_fields"),list):
                order=[v for v in candidate["prioritized_fields"] if isinstance(v,str)]
                result.sort(key=lambda f:order.index(f["field"]) if f["field"] in order else len(order))
        except Exception:meta={"mode":"generativa","status":"error","remote":"disabled","trace_id":None}
    record("pro",meta,start)
    return {"findings":result,"mode":"generativa" if meta["mode"]=="generativa" and meta["status"]=="ok" else ("local-fallback" if meta["status"]=="error" else "local"),"trace_id":meta.get("trace_id")}
