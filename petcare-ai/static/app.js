"use strict";
const $=s=>document.querySelector(s);
const app=$("#app"), dialog=$("#dialog");
const S={user:null,csrf:"",config:{},page:"home",pets:[],selected:null,detail:null,overview:null,patient:null,patientTab:"summary",petTab:"routine",auth:"choose",role:"tutor",chat:[],sending:false,mfa:false,revision:null,search:""};
const chatTopics={
 general:[
  ["food","Alimentação","Cães e gatos podem comer manga?"],
  ["water","Hidratação","Como incentivar o pet a beber água?"],
  ["cat","Comportamento","Por que muitos pets gostam de caixas?"],
  ["pets","Ambiente","Como deixar a casa mais interessante para o pet?"]
 ],
 routine:[
  ["bath","Último banho","Quando foi o último banho?"],
  ["cal","Agenda","Quais cuidados estão pendentes?"],
  ["plus","Novo registro","Dei banho ontem"],
  ["note","Histórico","Resuma a rotina"]
 ]
};
S.chatScope="general";
S.chatDrafts={general:"",routine:""};
const K=["Banho","Consulta","Alimentação","Água","Passeio","Escovação","Higiene","Peso","Medicamento","Vacina","Outro"];
const esc=x=>String(x??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const I={
 home:'<path d="m3 10 9-7 9 7v10a1 1 0 0 1-1 1h-5v-7H9v7H4a1 1 0 0 1-1-1z"/>',
 pets:'<path d="M12 12c-3 0-8 4-8 7 0 3 5 3 8 1 3 2 8 2 8-1 0-3-5-7-8-7z"/><ellipse cx="4" cy="8" rx="2" ry="3"/><ellipse cx="9" cy="5" rx="2" ry="3"/><ellipse cx="15" cy="5" rx="2" ry="3"/><ellipse cx="20" cy="8" rx="2" ry="3"/>',
 cal:'<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M16 3v4M8 3v4M3 10h18M8 15h2m4 0h2m-8 3h2"/>',
 ai:'<path d="M12 3 14.5 9.5 21 12l-6.5 2.5L12 21l-2.5-6.5L3 12l6.5-2.5L12 3zM20 2v4m-2-2h4"/>',
 plus:'<path d="M12 5v14M5 12h14"/>', arrow:'<path d="m9 18 6-6-6-6"/>', back:'<path d="m15 18-6-6 6-6"/>', close:'<path d="m6 6 12 12M18 6 6 18"/>',
 bath:'<path d="M3 13h18v3a5 5 0 0 1-5 5H8a5 5 0 0 1-5-5v-3ZM5 13V6a3 3 0 0 1 6 0M3 13h18M7 21v1m10-1v1"/>',
 med:'<path d="M6 3v6a4 4 0 0 0 8 0V3M4 3h4m4 0h4M10 13v2a5 5 0 0 0 10 0v-2"/><circle cx="20" cy="10" r="2"/>',
 check:'<path d="m5 12 4 4L19 6"/>', clock:'<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
 food:'<path d="M3 12h18l-3 8H6zM6 12l2-4m4 4V7m4 5 2-4"/>', water:'<path d="M12 3c3 5 7 8 7 12a7 7 0 1 1-14 0c0-4 4-7 7-12z"/>',
 dog:'<path d="M5 10 3 4l6 3h6l6-3-2 6v7a5 5 0 0 1-5 5h-4a5 5 0 0 1-5-5zM9 13h.01M15 13h.01M10 17l2 1 2-1"/>',
 cat:'<path d="M4 10V3l6 5h4l6-5v7l1 4c0 4-4 7-9 7s-9-3-9-7zM9 13h.01M15 13h.01M10 16l2 2 2-2M2 14l5 1m10 0 5-1"/>',
 note:'<rect x="5" y="3" width="14" height="18" rx="2"/><path d="M8 8h8m-8 4h8m-8 4h5"/>', shield:'<path d="m12 3 8 3v6c0 4-4 7-8 9-4-2-8-5-8-9V6z"/><path d="m8 12 3 3 5-5"/>',
 user:'<circle cx="12" cy="8" r="4"/><path d="M4 21v-2a8 8 0 0 1 16 0v2"/>', send:'<path d="m21 3-7 18-4-8-8-4 19-6ZM10 13 21 3"/>', sun:'<circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l2 2m10 10 2 2M5 19l2-2M17 7l2-2"/>',
 moon:'<path d="M20 15.5A8.2 8.2 0 0 1 8.5 4 9 9 0 1 0 20 15.5Z"/>', logout:'<path d="M10 17l5-5-5-5m5 5H3M14 3h6v18h-6"/>', search:'<circle cx="11" cy="11" r="7"/><path d="m16 16 5 5"/>', file:'<path d="M6 3h8l4 4v14H6zM14 3v5h5M9 13h6m-6 4h6"/>', link:'<path d="m10 13 4-4M9 15l-2 2a4 4 0 1 1-6-6l4-4a4 4 0 0 1 6 0m4 2 2-2a4 4 0 0 1 6 6l-4 4a4 4 0 0 1-6 0"/>',
 warn:'<path d="m12 3 10 18H2zM12 9v4m0 4h.01"/>', edit:'<path d="m4 16-1 5 5-1L20 8l-4-4zM13 7l4 4"/>', refresh:'<path d="M20 9a8 8 0 0 0-14-3L3 9m0-6v6h6m-5 6a8 8 0 0 0 14 3l3-3m0 6v-6h-6"/>',
 camera:'<path d="M8 6l2-3h4l2 3h4a2 2 0 0 1 2 2v11a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2z"/><circle cx="12" cy="13" r="4"/>',
 trash:'<path d="M4 7h16M9 7V4h6v3m3 0-1 13H7L6 7m4 4v5m4-5v5"/>'
};
const icon=(name)=>'<svg class="icon" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'+(I[name]||I.pets)+'</svg>';
const btn=(label,act,id="",cls="secondary",ic="")=>'<button type="button" class="'+cls+'" data-act="'+esc(act)+'" data-id="'+esc(id)+'">'+(ic?icon(ic):"")+esc(label)+'</button>';
const dt=s=>{if(!s)return "Sem registro";const [date,time]=String(s).split("T");const parts=date.split("-");return parts.length===3?parts[2]+"/"+parts[1]+"/"+parts[0]+(time?" às "+time.slice(0,5):""):esc(s)};
const short=s=>s?dt(s).slice(0,5):"—";
const nowDate=()=>S.detail?.today||S.overview?.today||new Intl.DateTimeFormat("sv-SE",{timeZone:"America/Recife",year:"numeric",month:"2-digit",day:"2-digit"}).format(new Date());
const diff=(a,b)=>Math.round((Date.parse(a+"T00:00:00Z")-Date.parse(b+"T00:00:00Z"))/864e5);
const days=s=>!s?"Sem registro":diff(nowDate(),s)===0?"Hoje":Math.max(0,diff(nowDate(),s))+" dias";
const kinds=()=>K.map(v=>[v,v]);
const initials=s=>String(s||"P").split(" ").filter(Boolean).slice(0,2).map(x=>x[0]).join("").toUpperCase();
const petIcon=p=>icon(p?.species==="Gato"?"cat":"dog");
const photoPath=id=>"/tutor/pets/"+encodeURIComponent(id)+"/photo";
const petPortrait=p=>petIcon(p)+(p.has_photo?'<img src="/api'+photoPath(p.id)+'" alt="" decoding="async">':"");
const welcomeArt='/static/petcare-hero.webp';
let preferredTheme;
try{preferredTheme=localStorage.getItem("petcare-theme")}catch(e){}
function setPortal(portal){
 const previous=document.body.dataset.portal;
 const light=preferredTheme==="light"||(!preferredTheme&&["vet","admin"].includes(portal));
 document.body.dataset.portal=portal;
 if(previous!==portal||document.body.classList.contains("light")!==light){
  document.body.classList.toggle("light",light);
  $("meta[name=theme-color]")?.setAttribute("content",light?"#f6f5f9":"#111018");
 }
}
function petSex(pet){
 const value=String(pet?.sex??"").trim().normalize("NFD").replace(/\p{Diacritic}/gu,"").toLowerCase();
 return value==="femea"?"Fêmea":value==="macho"?"Macho":"";
}
function petSpecies(pet){
 if(petSex(pet)!=="Fêmea")return pet.species;
 return pet.species==="Gato"?"Gata":"Cadela";
}
function suggestedTopics(scope,pet){
 const sex=petSex(pet);
 if(scope!=="general"||!sex)return chatTopics[scope];
 const female=sex==="Fêmea",cat=pet.species==="Gato";
 const animal=female?(cat?"minha gata":"minha cadela"):(cat?"meu gato":"meu cachorro");
 return [
  ["food","Alimentação","Posso oferecer manga para "+animal+"?"],
  ["water","Hidratação","Como ajudar "+animal+" a beber mais água?"],
  ["cat","Comportamento","Como reconhecer sinais de estresse em "+animal+"?"],
  ["pets","Ambiente","Que brincadeiras posso fazer com "+animal+"?"]
 ];
}
const brand=()=>{
 const portal=document.body.dataset.portal;
 const emblem=portal==="tutor"||portal==="public"?'<span class="brand-emblem">'+icon("pets")+'</span>':'<img src="/static/favicon.svg" alt="">';
 return '<span class="brand">'+emblem+'PetCare'+(S.user?.role==="vet"?'<b>PRO</b>':'<b>AI</b>')+'</span>';
};
let toastTimer;
function toast(msg){clearTimeout(toastTimer);const el=$("#toast");el.textContent=msg;el.className="toast-visible";toastTimer=setTimeout(()=>el.className="",4600)}
async function api(path,method="GET",data){
 const headers={Accept:"application/json"};if(method!=="GET"){headers["Content-Type"]="application/json";if(S.csrf)headers["X-CSRF-Token"]=S.csrf}
 const res=await fetch("/api"+path,{method,headers,credentials:"same-origin",...(method!=="GET"?{body:JSON.stringify(data??{})}:{})});
 let result;try{result=await res.json()}catch(e){result={detail:"Resposta inválida do servidor."}}
 if(!res.ok){const d=result.detail;throw Object.assign(new Error(Array.isArray(d)?d.map(x=>String(x.loc?.slice(-1)[0]||"campo")+": "+x.msg).join("; "):d||"Não foi possível concluir."),{status:res.status})}
 return result
}
function setUser(result){S.user=result.user;S.csrf=result.csrf;S.mfa=!!result.mfa_ok;S.page="home";S.selected=null;S.patient=null;S.detail=null;S.chat=[];S.chatScope="general";S.chatDrafts={general:"",routine:""};S.revision=null;S.search="";S.petOpen=false;S.sending=false;S.epoch=(S.epoch||0)+1}
function field(label,name,type="text",value="",opts={}){
 const a=' name="'+esc(name)+'" '+(opts.required?"required ":"")+(opts.minLength?'minlength="'+opts.minLength+'" ':"")+(opts.max?'maxlength="'+opts.max+'" ':"")+(opts.min?'min="'+esc(opts.min)+'" ':"")+(opts.maxValue?'max="'+esc(opts.maxValue)+'" ':"")+(opts.step?'step="'+esc(opts.step)+'" ':"")+(opts.placeholder?'placeholder="'+esc(opts.placeholder)+'" ':"")+(opts.autocomplete?'autocomplete="'+esc(opts.autocomplete)+'" ':"");
 if(type==="select")return '<label>'+esc(label)+'<select '+a+'>'+opts.options.map(([v,l])=>'<option value="'+esc(v)+'" '+(String(v)===String(value)?"selected":"")+'>'+esc(l)+'</option>').join("")+'</select></label>';
 if(type==="textarea")return '<label>'+esc(label)+'<textarea '+a+'>'+esc(value)+'</textarea></label>';
 return '<label>'+esc(label)+'<input '+a+' type="'+esc(type)+'" '+(type==="file"?'accept=".pdf,application/pdf"': 'value="'+esc(value)+'"')+'></label>'
}
function vals(form){return Object.fromEntries(new FormData(form).entries())}
function normalizePet(v){return {...v,birthdate:v.birthdate||null,weight:v.weight?Number(v.weight):null}}
function errForm(form,e){let el=form.querySelector(".error");if(!el){el=document.createElement("div");el.className="error";el.setAttribute("role","alert");form.prepend(el)}el.textContent=e.message}
function modal(title,fields,handler,label="Salvar"){
 $("#dialog-content").innerHTML='<div class="modal-head"><h2 id="modal-title">'+esc(title)+'</h2>'+btn("Fechar","close-dialog","","ghost","close")+'</div><form class="form" id="modal-form">'+fields+'<div class="error" role="alert"></div><button class="primary" type="submit">'+esc(label)+'</button></form>';
 if(!dialog.open)dialog.showModal();
 const f=$("#modal-form");f.addEventListener("submit",async e=>{
  e.preventDefault();
  const submit=f.querySelector('[type=submit]');
  submit.disabled=true;
  try{
   await handler(vals(f),f);
   if($("#modal-form")!==f)return;
   dialog.close();
   await refresh(false);
  }catch(error){errForm(f,error)}
  finally{submit.disabled=false}
 });
}
function infoModal(title,body){$("#dialog-content").innerHTML='<div class="modal-head"><h2 id="modal-title">'+esc(title)+'</h2>'+btn("Fechar","close-dialog","","ghost","close")+'</div>'+body;if(!dialog.open)dialog.showModal()}
const empty=(title,desc,action="")=>'<div class="empty">'+icon("pets")+'<h3>'+esc(title)+'</h3><p>'+esc(desc)+'</p>'+action+'</div>';
const badge=(label,cl="")=>'<span class="badge '+cl+'">'+esc(label)+'</span>';
const header=(title,sub,actions="")=>'<div class="page-head"><div><h1>'+esc(title)+'</h1><p>'+esc(sub)+'</p></div>'+actions+'</div>';
const section=(title,right="")=>'<div class="section-head"><h2>'+esc(title)+'</h2>'+right+'</div>';
const modeLabel=m=>m==="generativa"?"GenAI conectada":m==="local-fallback"?"Modo local · provedor indisponível":"Modo local · regras e histórico";
const authError='<div class="error" role="alert"></div>';
function bindAuthForm(selector, submit){
 const form=$(selector);
 if(!form)return;
 form.addEventListener("submit",async event=>{
  event.preventDefault();
  const button=form.querySelector('[type=submit]');
  button.disabled=true;
  try{await submit(vals(form))}catch(error){errForm(form,error)}finally{button.disabled=false}
 });
}
function renderAuth(){
 setPortal("public");
 const mode=S.auth;
 const isRegistration=mode==="register";
 const roleLabel=S.role==="vet"?"veterinário":"tutor";
 let body="";
 if(mode==="choose"){body='<div class="auth-panel-title"><h2>Acesse o PetCare</h2><p>Escolha seu perfil para continuar.</p></div>'+["tutor","vet"].map(r=>'<button class="role-card" data-act="choose-role" data-id="'+r+'"><span class="role-icon">'+icon(r==="tutor"?"pets":"med")+'</span><span class="grow"><strong>'+ (r==="tutor"?"Sou tutor":"Sou veterinário")+'</strong><small>'+(r==="tutor"?"Cuide dos seus pets e tire dúvidas com IA":"Gerencie pacientes e prontuários")+'</small></span><span class="end">'+icon("arrow")+'</span></button>').join("")+
 (S.config.demo?'<div class="note"><b>Demonstração local</b><p>Explore com dados fictícios, sem precisar cadastrar.</p><div class="button-row">'+btn("Testar tutor","demo","tutor","secondary small")+btn("Testar veterinário","demo","vet","secondary small")+'</div></div>':"")}
 else{
  body=btn("Voltar","auth-mode",isRegistration?"login":"choose","ghost","back")+
   '<h2>'+(isRegistration?"Criar conta de ":"Entrar como ")+roleLabel+'</h2><form id="auth-form" class="form">'+
   (isRegistration?field("Nome","name","text","",{required:true,minLength:2,max:100,autocomplete:"name"}):"")+
   field("E-mail","email","email",S.loginEmail||"",{required:true,max:254,autocomplete:"username"})+
   field(isRegistration?"Senha (mínimo 12 caracteres)":"Senha","password","password","",{
    required:true,minLength:isRegistration?12:0,max:128,autocomplete:isRegistration?"new-password":"current-password"
   })+(!isRegistration&&S.otp?field("Código do autenticador","otp","text","",{required:true,minLength:6,max:6,autocomplete:"one-time-code"}):"")+
   authError+'<button type="submit" class="primary">'+(isRegistration?"Criar conta":"Entrar")+'</button></form>'+
   (isRegistration?"":btn("Criar conta","auth-mode","register","secondary"));
 }
 app.innerHTML='<div class="auth-shell"><header class="auth-header">'+brand()+btn("Tema","theme","","ghost",document.body.classList.contains("light")?"moon":"sun")+'</header><main id="main" class="auth-main" tabindex="-1"><div class="auth-promo"><h1>Um lugar para <span>cuidar melhor.</span></h1><p>Organize a rotina do seu pet e tire dúvidas sobre alimentação, comportamento e cuidados do dia a dia.</p><img class="hero-art" src="'+welcomeArt+'" alt="" width="1200" height="800"></div><div class="auth-panel">'+body+'</div></main><footer class="auth-footer"><span>Em caso de urgência, procure atendimento veterinário.</span></footer></div>';
 if(mode==="choose")return;
 bindAuthForm("#auth-form",async values=>{
  S.loginEmail=values.email;
  const result=isRegistration
   ?await api("/auth/register","POST",{...values,role:S.role})
   :await api("/auth/login","POST",values);
  if(result.mfa_required){
   S.otp=true;
   renderAuth();
   $("#auth-form input[name=password]").value=values.password;
   $("#auth-form input[name=otp]").focus();
   return;
  }
  setUser(result);
  await refresh(true);
  $("#main")?.focus();
 });
}
function renderGate(){
 const u=S.user;
 setPortal(u.role);
 const needsProfile=u.role==="vet"&&u.status==="pending"&&!u.clinic_id;
 let content;
 if(needsProfile){
  const states="AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO".split(" ");
  content='<h2>Complete seu perfil profissional</h2><p>Informe seu registro e o estabelecimento para solicitar acesso ao portal clínico.</p>'+
   '<form id="professional-profile-form" class="form"><div class="two">'+
   field("CRMV","crm","text","",{required:true,max:40})+
   field("UF","uf","select","",{required:true,options:[["","Selecione a UF"],...states.map(state=>[state,state])]})+'</div>'+
   field("Empresa / estabelecimento","company","text","",{required:true,max:120,autocomplete:"organization"})+
   field("CNPJ (opcional)","cnpj","text","",{max:25})+
   authError+'<button type="submit" class="primary">Enviar para análise</button></form>';
 }
 else if(u.status!=="active"){content='<div class="eyebrow">VERIFICAÇÃO PROFISSIONAL</div><h2>Cadastro em análise</h2><p>Empresa: '+esc(u.clinic_name||"—")+' · CRMV '+esc(u.crm)+' / '+esc(u.uf)+'.</p><div class="note">A equipe responsável precisa conferir o registro e o vínculo. Nenhum dado clínico está disponível nesta etapa.</div>'+btn("Atualizar status","gate-refresh","","primary","refresh")}
 else{content='<div class="eyebrow">SEGURANÇA DA CONTA</div><h2>Ative a autenticação em dois fatores</h2><p>Adicione a chave no aplicativo autenticador e confirme o código de 6 dígitos.</p>'+btn("Gerar chave","mfa-setup","","primary","shield")}
 app.innerHTML='<div class="auth-shell"><header class="auth-header">'+brand()+btn("Sair","logout","","ghost","logout")+'</header><main id="main" class="auth-panel" tabindex="-1">'+content+'</main></div>';
 if(needsProfile)bindAuthForm("#professional-profile-form",async values=>{
  setUser(await api("/auth/professional-profile","POST",values));
  await refresh(true);
  $("#main")?.focus();
 });
}
const tutorNav=[["home","Início","home"],["pets","Meus pets","pets"],["agenda","Agenda","cal"],["assistant","Assistente IA","ai"]];
const proNav=[["home","Hoje","home"],["patients","Pacientes","pets"],["agenda","Agenda","cal"],["review","Revisão IA","ai"]];
const adminNav=[["home","Verificações","shield"],["metrics","Observabilidade","ai"]];
function shell(content){
 setPortal(S.user.role);
 const key=JSON.stringify([S.user.id,S.user.name,S.user.role,S.user.demo,S.user.clinic_name]);
 const demo=S.user.demo?'<div class="demo-strip"><span><b>Demonstração</b> · Dados fictícios</span>'+btn("Trocar perfil","switch-demo","","secondary small")+'</div>':"";
 const main=$("#main");
 if(main?.dataset?.shellKey===key){
  if(main.dataset.page!==S.page){
   for(const button of document.querySelectorAll(".nav button[data-id]")){
    const active=button.dataset.id===S.page;
    button.classList.toggle("active",active);
    if(active)button.setAttribute("aria-current","page");
    else button.removeAttribute("aria-current");
   }
   const accountButton=$(".account-trigger");
   if(accountButton){
    accountButton.classList.toggle("active",S.page==="account");
    if(S.page==="account")accountButton.setAttribute("aria-current","page");
    else accountButton.removeAttribute("aria-current");
   }
   main.dataset.page=S.page;
  }
  main.innerHTML=demo+content;
  return;
 }
 const nav=S.user.role==="tutor"?tutorNav:S.user.role==="vet"?proNav:adminNav;
 const navHtml=nav.map(([id,label,ic])=>'<button data-act="nav" data-id="'+id+'" class="'+(S.page===id?"active":"")+'" '+(S.page===id?'aria-current="page"':"")+'>'+icon(ic)+'<span>'+esc(label)+'</span></button>').join("");
 const account=S.user.role==="tutor"?'<button class="account-trigger secondary'+(S.page==="account"?" active":"")+'" data-act="account" aria-label="Minha conta"'+(S.page==="account"?' aria-current="page"':'')+'>'+icon("user")+'<span>Minha conta</span></button>':'<button class="avatar" data-act="account" aria-label="Minha conta">'+esc(initials(S.user.name))+'</button>';
 app.innerHTML='<header class="topbar"><div class="top-inner">'+brand()+'<nav class="nav" aria-label="Navegação principal">'+navHtml+'</nav><div class="account"><button class="ghost" data-act="theme" aria-label="Alternar tema">'+icon(document.body.classList.contains("light")?"moon":"sun")+'</button>'+account+'</div></div></header><main id="main" class="main" tabindex="-1" data-shell-key="'+esc(key)+'" data-page="'+esc(S.page)+'">'+demo+content+'</main><footer class="footer"><span>PetCare AI</span><span>'+(S.user.role==="vet"?esc(S.user.clinic_name):"Orientação geral para cuidados com cães e gatos")+'</span></footer>';
}
function petSelect(){return '<select class="select-pet" id="pet-select" aria-label="Selecionar pet">'+S.pets.map(p=>'<option value="'+esc(p.id)+'" '+(S.selected===p.id?"selected":"")+'>'+esc(p.name)+'</option>').join("")+'</select>'}
function activePet(){return S.detail?.pet.id===S.selected?S.detail.pet:S.pets.find(p=>p.id===S.selected)}
function selectTutorPet(id){
 if(id===S.selected)return;
 S.selected=id;
 S.chat=S.chat.filter(m=>m.scope!=="routine");
 S.chatDrafts.routine="";
}
function taskRow(t,actions=true){const done=t.status==="done";return '<div class="list-item"><button class="check-control '+(done?"done":"")+'" '+(t.status!=="pending"||!actions?"disabled":"")+' data-act="task-done" data-id="'+esc(t.id)+'" aria-label="'+(done?"Concluído":"Concluir "+esc(t.title))+'">'+(done?icon("check"):icon("clock"))+'</button><div class="grow"><h3>'+esc(t.title)+'</h3><p>'+esc(t.due_on===nowDate()?"Hoje":dt(t.due_on))+(t.clinic_id?" · Clínica":"")+'</p></div>'+badge(done?"Feito":t.status==="cancelled"?"Cancelado":(t.due_on<nowDate()?"Atrasado":"Pendente"),done?"ok":t.due_on<nowDate()?"warn":"")+(t.status==="pending"&&!t.clinic_id&&actions?btn("Cancelar","task-cancel",t.id,"ghost small"):"")+'</div>'}
function eventRow(e){const ic={"Banho":"bath","Consulta":"med","Água":"water","Alimentação":"food"}[e.type]||"note";return '<div class="list-item"><div class="mini-icon">'+icon(ic)+'</div><div class="grow"><h3>'+esc(e.type)+'</h3><p>'+esc(dt(e.occurred_on))+(e.notes?" · "+esc(e.notes):"")+'</p></div>'+badge(e.source==="ai"?"IA confirmada":"Manual",e.source==="ai"?"ai":"")+(e.source==="manual"?btn("Excluir","delete-event",e.id,"ghost danger small"):"")+'</div>'}
function apptRow(a,pro=false){return '<div class="list-item"><div class="mini-icon">'+icon("cal")+'</div><div class="grow"><h3>'+esc(a.title)+(a.pet_name?" · "+esc(a.pet_name):"")+'</h3><p>'+esc(dt(a.scheduled_at))+(a.clinic_name?" · "+esc(a.clinic_name):"")+'</p></div>'+badge(a.status==="done"?"Realizado":a.status==="cancelled"?"Cancelado":"Agendado",a.status==="done"?"ok":"")+(a.status==="scheduled"&&(pro||!a.clinic_id)?'<div class="button-row">'+btn("Concluir",pro?"pro-appt-done":"appt-done",a.id,"secondary small")+btn("Cancelar",pro?"pro-appt-cancel":"appt-cancel",a.id,"ghost small")+'</div>':"")+'</div>'}
function metric(ic,label,value,sub){return '<article class="metric"><span class="metric-icon">'+icon(ic)+'</span><div><div class="metric-label">'+esc(label)+'</div><div class="metric-value">'+esc(value)+'</div><div class="metric-sub">'+esc(sub)+'</div></div></article>'}
function tutorHero(title,actions,pet=null){
 const firstName=esc(S.user.name.split(" ")[0]);
 return '<section class="hero"><div class="hero-copy">'+(pet?'<div class="between"><span class="eyebrow">Rotina do pet</span>'+petSelect()+'</div>':"")+
  '<h1><span class="hero-greeting">Oi, '+firstName+'!</span> <span class="hero-title">'+esc(title)+'</span></h1>'+
  '<div class="flex hero-actions">'+actions+'</div></div><div class="hero-image"><img src="'+welcomeArt+'" alt="" width="1200" height="800"></div></section>';
}
function tutorAccount(){
 const u=S.user;
 const security=u.mfa_enabled?badge("Dois fatores ativos","ok"):u.demo?'<p>Configuração disponível em uma conta pessoal.</p>':btn("Ativar autenticação em dois fatores","mfa-setup","","secondary","shield");
 return '<div class="tutor-account">'+header("Minha conta","Dados do seu perfil e segurança.")+
  '<section class="card"><div class="account-identity"><span class="profile-icon">'+icon("user")+'</span><div><h2>'+esc(u.name)+'</h2><p>Tutor</p></div></div>'+
  '<dl class="account-fields"><div><dt>E-mail</dt><dd>'+esc(u.email)+'</dd></div></dl></section>'+
  '<section class="card account-security"><div class="section-head"><h2>Segurança</h2>'+icon("shield")+'</div>'+security+'</section>'+
  '<div class="button-row">'+btn("Sair da conta","logout","","secondary","logout")+'</div></div>';
}
function renderTutor(){
 let content="";
 const d=S.detail,p=activePet();
 if(S.page==="account"){shell(tutorAccount());return}
 if(!p&&!['pets','assistant'].includes(S.page)){
  shell(tutorHero("Seu primeiro pet",btn("Cadastrar pet","pet-new","","primary","plus")+btn("Perguntar à IA","ask-general","","secondary","ai")));return
 }
 if(p&&d?.pet.id!==p.id&&S.page!=="assistant"&&(S.page!=="pets"||S.petOpen)){
  shell('<p class="chat-loading" role="status"><span class="spinner" aria-hidden="true"></span>Carregando os cuidados…</p>');return;
 }
 if(S.page==="home"){
   const bath=d.events.find(x=>x.type==="Banho"), last=d.last_consult;const upcoming=[...d.tasks.filter(t=>t.status==="pending"&&t.due_on>=d.today).map(t=>({title:t.title,date:t.due_on})),...d.appointments.filter(a=>a.status==="scheduled"&&a.scheduled_at.slice(0,10)>=d.today).map(a=>({title:a.title,date:a.scheduled_at.slice(0,10)}))].sort((a,b)=>a.date.localeCompare(b.date))[0];
   const todays=d.tasks.filter(x=>x.due_on<=d.today&&x.status!=="cancelled");const done=todays.filter(x=>x.status==="done").length;
   const sex=petSex(p);
   const careLabel=sex==="Fêmea"?"Cuide da":sex==="Macho"?"Cuide do":"Cuidados de";
   content=tutorHero(careLabel+' '+p.name+'.',btn("Registrar cuidado","event-new","","primary","plus")+btn("Perguntar à IA","ask-general","","secondary","ai"),p)+
   '<div class="metrics">'+metric("bath","Último banho",days(bath?.occurred_on),bath?dt(bath.occurred_on):"Registre quando acontecer")+metric("med","Última consulta",days(last),last?dt(last):"Registre quando acontecer")+metric("cal","Próximo cuidado",upcoming?short(upcoming.date):"Sem prazo",upcoming?upcoming.title:"Adicione um lembrete")+'</div>'+
   '<div class="grid-main"><section class="card">'+section("Hoje",btn("Ver agenda","nav","agenda","ghost small","arrow"))+
   '<div class="between"><span class="muted">'+done+' de '+todays.length+' cuidados concluídos</span>'+badge(todays.length&&done===todays.length?"Tudo feito!":"Rotina","ok")+'</div><progress class="routine-progress full" max="'+Math.max(todays.length,1)+'" value="'+done+'" aria-label="Progresso da rotina"></progress>'+
   (todays.length?'<div class="list">'+todays.slice(0,4).map(t=>taskRow(t)).join("")+'</div>':empty("Tudo organizado","Adicione um cuidado na agenda."))+'</section>'+assistantCard()+'</div>';
 }
 else if(S.page==="pets"&&!S.petOpen){
   content=header("Meus pets","Todos os seus companheiros em um só lugar.",btn("Cadastrar pet","pet-new","","primary","plus"))+
   (S.pets.length?'<div class="grid-3">'+S.pets.map(p=>'<article class="card pet-card"><div class="pet-card-heading"><div class="pet-avatar pet-photo '+(p.species==="Gato"?"cat":"dog")+'">'+petPortrait(p)+'</div><div><h2>'+esc(p.name)+'</h2><p>'+esc(petSpecies(p))+(p.breed?" · "+esc(p.breed):"")+'</p></div></div><div class="pet-card-meta"><span class="muted">'+esc(p.weight?p.weight+" kg":"Peso não registrado")+'</span>'+(petSex(p)?badge(petSex(p)):"")+'</div>'+btn("Abrir perfil","open-pet",p.id,"secondary","arrow")+'</article>').join("")+'</div>':empty("Nenhum pet cadastrado","Crie o primeiro perfil.",btn("Cadastrar pet","pet-new","","primary","plus")));
 }
 else if(S.page==="pets"&&S.petOpen&&p){
   content=btn("Meus pets","close-pet","","ghost back","back")+'<div class="page-head pet-profile-head"><div class="profile-top"><span class="profile-icon pet-photo">'+petPortrait(p)+'</span><div><h1>'+esc(p.name)+'</h1><p>'+esc(petSpecies(p))+(p.breed?" · "+esc(p.breed):"")+(p.weight?" · "+esc(p.weight)+" kg":"")+'</p></div></div><div class="button-row pet-photo-actions">'+btn(p.has_photo?"Trocar foto":"Adicionar foto","pet-photo-edit",p.id,"primary","camera")+btn("Editar perfil","pet-edit","","secondary","edit")+(p.has_photo?btn("Remover foto","pet-photo-remove",p.id,"ghost danger","trash"):"")+'</div></div><div class="tabs">'+[["routine","Rotina"],["history","Histórico"],["clinic","Orientações da clínica"]].map(([k,l])=>'<button class="'+(S.petTab===k?"active":"")+'" data-act="pet-tab" data-id="'+k+'">'+l+'</button>').join("")+'</div>';
   if(S.petTab==="routine"){content+='<div class="grid-main"><section class="card">'+section("Cuidados",btn("Registrar","event-new","","primary small","plus"))+(d.tasks.length?'<div class="list">'+d.tasks.filter(x=>x.status!=="cancelled").slice(0,8).map(x=>taskRow(x)).join("")+'</div>':empty("Sem tarefas","Crie na agenda."))+'</section><section class="card"><h2>Perfil</h2><div class="list"><div class="list-item"><div class="grow"><h3>Sexo</h3><p>'+esc(petSex(p)||"Não informado")+'</p></div></div><div class="list-item"><div class="grow"><h3>Nascimento</h3><p>'+esc(dt(p.birthdate))+'</p></div></div><div class="list-item"><div class="grow"><h3>Observações</h3><p>'+esc(p.notes||"Nenhuma observação")+'</p></div></div></div></section></div>'}
   if(S.petTab==="history"){content+='<section class="card">'+section("Histórico de cuidados",btn("Novo registro","event-new","","primary small","plus"))+(d.events.length?'<div class="list">'+d.events.map(eventRow).join("")+'</div>':empty("Ainda sem registros","Registre o primeiro cuidado."))+'</section>'}
   if(S.petTab==="clinic"){content+='<div class="stack gap24"><section class="card">'+section("Clínicas vinculadas",btn("Compartilhar","share-new","","primary small","link"))+(d.grants.length?'<div class="list">'+d.grants.map(g=>'<div class="list-item"><div class="mini-icon">'+icon("shield")+'</div><div class="grow"><h3>'+esc(g.clinic_name)+'</h3><p>'+esc(g.scope==="routine"?"Perfil e rotina":"Somente perfil")+' · Até '+esc(dt(g.expires_at))+'</p></div>'+btn("Revogar","grant-revoke",g.id,"ghost danger small")+'</div>').join("")+'</div>':empty("Sem vínculo ativo","Compartilhe o perfil apenas com uma clínica verificada."))+'</section>'+
   '<section class="card"><h2>Orientações e consultas</h2>'+(d.summaries.length?'<div class="list">'+d.summaries.map(e=>'<div class="list-item"><div class="grow"><h3>'+esc(e.clinic_name)+' · '+esc(dt(e.occurred_on))+'</h3><p>'+esc(e.published_summary)+'</p></div>'+badge("Publicado","ok")+'</div>').join("")+'</div>':empty("Sem orientações","A clínica poderá publicar um resumo após atendimento."))+'</section>'+
   '<section class="card"><h2>Prevenção e tratamentos</h2>'+(d.prevention.length||d.treatments.length?'<div class="list">'+d.prevention.map(e=>'<div class="list-item"><div class="grow"><h3>'+esc(e.kind+" · "+e.product)+'</h3><p>'+esc(dt(e.applied_on))+(e.next_on?" · Próximo: "+esc(dt(e.next_on)):"")+'</p></div>'+badge("Clínica","ok")+'</div>').join("")+d.treatments.map(e=>'<div class="list-item"><div class="grow"><h3>'+esc(e.name)+'</h3><p>'+esc(e.dose+" · "+e.instructions)+'</p><p>'+esc(dt(e.start_on))+(e.end_on?" até "+esc(dt(e.end_on)):"")+'</p></div>'+badge("Prescrição registrada")+'</div>').join("")+'</div>':empty("Sem registros clínicos","Vacinas e tratamentos aparecem aqui quando registrados pela clínica."))+'</section>'+
   '<section class="card">'+section("Documentos e cópias",btn("Solicitar cópia","copy-new","","secondary","file"))+(d.documents.length?'<div class="list">'+d.documents.map(x=>docRow(x,false)).join("")+'</div>':"<p>Nenhum documento publicado.</p>")+
   (d.copies.length?'<div class="list">'+d.copies.map(x=>'<div class="list-item"><div class="grow"><h3>'+esc(x.clinic_name)+'</h3><p>Protocolo '+esc(x.id.slice(0,8))+' · '+esc(dt(x.created_at))+'</p>'+(x.reason?'<p>'+esc(x.reason)+'</p>':"")+'</div>'+badge(copyStatus(x.status))+(x.status==="delivered"?'<a class="secondary small" href="/api/tutor/copies/'+esc(x.id)+'/download" download>Baixar cópia</a>':"")+'</div>').join("")+'</div>':"")+'</section></div>'}
 }
 else if(S.page==="agenda"){content=header("Agenda","Planeje seus cuidados sem esquecer o que importa.",petSelect())+'<div class="grid-main"><section class="card">'+section("Cuidados",btn("Novo cuidado","task-new","","primary small","plus"))+(d.tasks.length?'<div class="list">'+d.tasks.map(x=>taskRow(x)).join("")+'</div>':empty("Nenhum cuidado agendado","Crie um lembrete personalizado."))+'</section><section class="card">'+section("Compromissos",btn("Novo","appt-new","","primary small","plus"))+(d.appointments.length?'<div class="list">'+d.appointments.map(x=>apptRow(x)).join("")+'</div>':empty("Sem compromissos","Adicione uma data de retorno ou consulta."))+'</section></div>'}
 else if(S.page==="assistant")content=assistantPage(p);
 shell(content);
 const sel=$("#pet-select");if(sel)sel.addEventListener("change",async()=>{
  selectTutorPet(sel.value);
  await refresh(false);
  if(S.page==="assistant")$("#pet-select")?.focus();
 });
 const f=$("#chat-form");if(f){
  f.addEventListener("submit",e=>{e.preventDefault();sendChat(vals(f).message)});
  f.addEventListener("input",e=>{if(e.target.name==="message")S.chatDrafts[S.chatScope]=e.target.value});
  const conv=$("#conversation");if(conv)conv.scrollTop=conv.scrollHeight;
 }
}
function assistantCard(){
 return '<aside class="ai-card"><div class="assistant-symbol">'+icon("ai")+'</div><h2>O que seu pet pode comer?</h2><p>Pergunte sobre alimentos, hidratação, comportamento e outros cuidados.</p>'+btn("Abrir assistente","ask-general","","secondary","arrow")+'</aside>';
}
function assistantPage(pet){
 const scope=S.chatScope, general=scope==="general", available=S.config.ai_mode==="generativa";
 const messages=S.chat.filter(m=>(m.scope||"general")===scope);
 const pending=S.sending===scope;
 const controls='<div class="assistant-controls"><div class="assistant-modes" role="group" aria-label="Tipo de conversa">'+[["general","Dúvidas gerais","ai"],["routine","Rotina do pet","cal"]].map(([id,label,ic])=>'<button type="button" data-act="chat-scope" data-id="'+id+'" aria-pressed="'+(scope===id)+'">'+icon(ic)+esc(label)+'</button>').join("")+'</div>'+(messages.length&&!pending?btn("Limpar conversa","chat-clear","","ghost small"):"")+'</div>';
 const suggestions=suggestedTopics(scope,pet);
 const questions=suggestions.map(([ic,label,prompt])=>'<button type="button" class="chat-topic" data-act="ask" data-id="'+esc(prompt)+'" '+(S.sending?"disabled":"")+'>'+icon(ic)+'<span><strong>'+esc(label)+'</strong><span>'+esc(prompt)+'</span></span>'+icon("arrow")+'</button>').join("");
 const welcome='<div class="chat-welcome"><span class="assistant-symbol">'+icon(general?"ai":"cal")+'</span><h2 id="chat-title">'+(general?"O que você quer saber?":"Cuidados de "+esc(pet?.name))+'</h2><p>'+(general?"Pergunte sobre cães e gatos ou escolha uma sugestão para começar.":"Consulte o histórico, os cuidados pendentes ou prepare um registro.")+'</p></div>';
 const conversation='<div id="conversation" class="conversation" role="log" aria-label="Mensagens" aria-relevant="additions text">'+(messages.length?messages.map(chatHtml).join(""):welcome)+(pending?'<div class="chat-loading" role="status"><span class="spinner" aria-hidden="true"></span>Preparando resposta…</div>':"")+'</div>';
 const contextNote=general?(available?"A pergunta e mensagens recentes podem ser enviadas ao provedor de IA. Informe a espécie e evite dados pessoais.":"A IA para dúvidas gerais está indisponível. A rotina do pet continua acessível."):"Selecione um pet para consultar ou registrar cuidados. Confirme qualquer proposta antes de salvar.";
 const placeholder="Ex.: "+(general?suggestions[0][2]:"Dei banho ontem");
 const form='<form id="chat-form" class="chat-form"><label for="chat-message" class="sr-only">Sua mensagem</label><div class="composer"><textarea id="chat-message" name="message" placeholder="'+esc(placeholder)+'" rows="2" maxlength="1000" aria-describedby="chat-context" required '+(S.sending?"disabled":"")+'>'+esc(S.chatDrafts[scope])+'</textarea><button type="submit" class="primary" '+(S.sending?"disabled":"")+'>'+icon("send")+'Enviar</button></div><p id="chat-context" class="tiny">'+contextNote+'</p></form>';
 const petPicker=pet?'<label class="chat-pet">'+(general?"Pet para os exemplos":"Pet")+petSelect()+'</label>':"";
 const noPet=empty("Seu pet ainda não tem um perfil","Cadastre seu pet para consultar ou registrar a rotina.",btn("Cadastrar pet","pet-new","","primary","plus"));
 const status='<div class="assistant-status '+(available?"available":"unavailable")+'"><span aria-hidden="true"></span>'+(available?"Assistente com IA habilitado":"IA geral indisponível")+'</div>';
 const safety='<aside class="assistant-sidebar"><section class="card assistant-safety"><span class="assistant-symbol">'+icon("med")+'</span><h2>Precisa de atendimento?</h2><p>Em caso de ingestão suspeita ou sintomas graves, procure atendimento veterinário imediatamente.</p><p>Use as respostas para orientação geral. Diagnóstico, prescrição e dietas clínicas exigem avaliação veterinária.</p></section></aside>';
 const topics=messages.length?"":'<div class="chat-topics" role="group" aria-label="Sugestões de perguntas">'+questions+'</div>';
 return header("Assistente IA","Alimentação, comportamento e rotina para cães e gatos.",status)+'<div class="chat-layout"><section class="card chat" aria-label="Conversa com PetCare">'+controls+petPicker+(!general&&!pet?noPet:conversation+form+topics)+'</section>'+safety+'</div>';
}
function safeChatSources(sources){
 return (Array.isArray(sources)?sources:[]).map(source=>{
  try{
   const url=new URL(source.url);
   if(url.protocol==="https:"&&!url.username&&!url.password)return {url:esc(url.href),title:esc(source.title||url.hostname)};
  }catch(e){}
  return null;
 });
}
function chatSources(sources){
 const links=sources.filter(Boolean).map(source=>'<li><a href="'+source.url+'" target="_blank" rel="noopener noreferrer">'+source.title+'</a></li>');
 return links.length?'<div class="chat-sources"><strong>Fontes</strong><ul>'+links.join("")+'</ul></div>':"";
}
function chatHtml(m){
 if(m.role==="user")return '<div class="message user"><div class="bubble"><span class="sr-only">Você: </span>'+esc(m.text)+'</div></div>';
 if(m.role==="error")return '<p class="chat-error" role="alert">'+esc(m.text)+'</p>';
 const urgent=m.intent==="safety";
 const sources=safeChatSources(m.sources);
 const answer=esc(m.text).replace(/【(\d+)】/g,(marker,n)=>{
  const source=sources[Number(n)-1];
  return source?'<a class="chat-citation" href="'+source.url+'" target="_blank" rel="noopener noreferrer" aria-label="Fonte '+n+': '+source.title+'">['+n+']</a>':marker;
 });
 let r='<div class="message answer"><div class="mini-icon">'+icon(urgent?"med":"ai")+'</div><div class="grow"><div class="bubble '+(urgent?"urgent":"")+'">'+(urgent?'<strong class="urgent-label">Atenção veterinária</strong>':'<span class="sr-only">PetCare: </span>')+answer+'</div>'+chatSources(sources)+'</div></div>';
 if(m.proposal&&!m.closed)r+='<div class="proposal"><h3>Confirmar cuidado</h3><p>'+esc(activePet()?.name)+' · '+esc(m.proposal.type)+' · '+esc(dt(m.proposal.date))+'</p><div class="button-row">'+btn("Revisar e confirmar","proposal-confirm",m.proposal.id,"primary small","check")+btn("Cancelar","proposal-cancel",m.proposal.id,"ghost small")+'</div></div>';
 if(m.closed)r+='<p class="chat-confirmation" role="status">'+icon("check")+esc(m.closed)+'</p>';
 return r;
}
async function sendChat(message){
 message=message?.trim();
 if(!message||S.sending)return;
 const scope=S.chatScope, general=scope==="general";
 const epoch=S.epoch,pet=general?null:S.selected;
 if(!general&&!pet)return;
 const current=()=>epoch===S.epoch&&S.user?.role==="tutor";
 const stillRelevant=()=>current()&&(general||pet===S.selected);
 const thread=S.chat.filter(m=>m.scope===scope);
 const previous=thread.at(-2);
 const failure=thread.at(-1);
 if(previous?.role==="user"&&previous.text===message&&failure?.role==="error")S.chat=S.chat.filter(m=>m!==previous&&m!==failure);
 const history=general?thread.filter(m=>m.delivered).slice(-6).map(m=>({role:m.role==="user"?"user":"assistant",content:[...m.text].slice(0,4000).join("")})):[];
 const sent={scope,role:"user",text:message};
 S.chat.push(sent);
 S.chatDrafts[scope]="";
 S.sending=scope;
 renderTutor();
 const live=$("#chat-live");
 if(live)live.textContent="Preparando resposta…";
 let announcement="Resposta do PetCare disponível.";
 try{
  const r=await api("/ai/tutor","POST",{pet_id:pet,message,scope,...(general?{history}:{})});
  if(!stillRelevant())return;
  sent.delivered=r.intent!=="safety";
  if(r.intent==="safety")announcement="O PetCare recomenda atendimento veterinário.";
  S.chat.push({scope,role:"answer",text:r.answer,intent:r.intent,sources:r.sources,delivered:sent.delivered,proposal:r.suggestion_id?{id:r.suggestion_id,type:r.type,date:r.date}:null});
 }catch(e){
  if(!stillRelevant())return;
  S.chatDrafts[scope]=message;
  S.chat.push({scope,role:"error",text:e.message});
  announcement=e.message;
 }finally{
  if(current()){
   S.sending=false;
   if(S.page==="assistant"){
    const moveFocus=scope===S.chatScope&&document.activeElement===document.body;
    const activeScope=document.activeElement?.dataset?.act==="chat-scope";
    renderTutor();
    if(live&&scope===S.chatScope&&stillRelevant())live.textContent=announcement;
    if(moveFocus)$("#chat-message")?.focus();
    else if(activeScope)$('[data-act="chat-scope"][aria-pressed="true"]')?.focus();
   }
  }
 }
}
const copyStatus=s=>({requested:"Solicitado",reviewed:"Verificado",delivered:"Disponível",denied:"Recusado"}[s]||s);
function docRow(x,pro){return '<div class="list-item"><span class="mini-icon">'+icon("file")+'</span><div class="grow"><h3>'+esc(x.title)+'</h3><p>'+esc(x.kind)+' · '+esc(dt(x.created_at))+'</p>'+(x.body?'<div class="doc-text">'+esc(x.body)+'</div>':"")+'</div><div class="button-row">'+(x.filename?'<a class="secondary small" href="/api/documents/'+esc(x.id)+'/download" download>Baixar PDF</a>':"")+(pro?btn(x.published?"Retirar publicação":"Publicar","doc-publish",x.id,"secondary small"):"")+'</div></div>'}
function renderPro(){
 const d=S.overview, active=S.patients||[], today=d.today;let content="";
 if(S.page==="home"){
   const t=d.appointments.filter(x=>x.status==="scheduled"&&x.scheduled_at.slice(0,10)===today),next=d.appointments.filter(x=>x.status==="scheduled"&&x.scheduled_at.slice(0,10)>today);
   content=header("Bom trabalho, "+S.user.name+"!",S.user.clinic_name+" · Visão de hoje",btn("Novo atendimento","enc-new","","primary","plus"))+
    '<div class="stats"><div class="card"><span class="muted">Consultas de hoje</span><h2>'+t.length+'</h2>'+badge("Agenda")+'</div><div class="card"><span class="muted">Pacientes vinculados</span><h2>'+active.filter(x=>x.grant_active).length+'</h2>'+badge("Autorizados","ok")+'</div><div class="card"><span class="muted">Rascunhos em revisão</span><h2>'+d.drafts.length+'</h2>'+badge("Revisão IA","ai")+'</div></div>'+
    '<div class="grid-main"><section class="card">'+section("Agenda do dia",btn("Ver agenda","nav","agenda","ghost small","arrow"))+(t.length?'<div class="list">'+t.map(x=>apptRow(x,true)).join("")+'</div>':empty("Nenhuma consulta hoje","Seus próximos atendimentos aparecem abaixo."))+'<h2 class="section-title">Próximos atendimentos</h2>'+(next.length?'<div class="list">'+next.slice(0,4).map(x=>apptRow(x,true)).join("")+'</div>':"<p>Sem consultas futuras.</p>")+'</section><aside class="stack"><div class="ai-card"><div class="eyebrow">'+icon("ai")+' PETCARE ANALYST</div><h2>Revise antes de finalizar.</h2><p>Verifique campos ausentes e possíveis inconsistências em seus rascunhos.</p>'+btn("Abrir fila de revisão","nav","review","secondary","ai")+'</div><section class="card"><h2>Solicitações de prontuário</h2>'+(d.copies.filter(x=>["requested","reviewed"].includes(x.status)).length?'<div class="list">'+d.copies.filter(x=>["requested","reviewed"].includes(x.status)).map(x=>'<div class="list-item"><div class="grow"><h3>'+esc(x.pet_name)+'</h3><p>'+esc(copyStatus(x.status))+'</p></div>'+btn("Abrir","open-patient-copies",x.pet_id,"secondary small")+'</div>').join("")+'</div>':"<p>Nenhuma solicitação em andamento.</p>")+'</section></aside></div>'
 }
 else if(S.page==="patients"&&!S.patient){
   content=header("Pacientes","Escolha um paciente da clínica para acompanhar.")+'<div class="search-row"><input class="search" id="patient-search" placeholder="Buscar pet ou responsável" aria-label="Buscar paciente" value="'+esc(S.search)+'">'+badge(active.length+" paciente(s)")+'</div><div id="patients-list" class="patient-list">'+patientCards()+'</div>';
 }
 else if(S.page==="patients"&&S.patient&&S.patientData){
   const x=S.patientData,p=x.pet;
   content=btn("Pacientes","close-patient","","ghost back","back")+'<div class="page-head"><div class="profile-top"><span class="profile-icon">'+petIcon(p)+'</span><div><h1>'+esc(p.name)+'</h1><p>'+esc(petSpecies(p))+(p.breed?" · "+esc(p.breed):"")+" · "+esc(p.owner_name)+'</p></div></div>'+(p.grant_active?btn("Novo atendimento","enc-new",p.id,"primary","plus"):badge("Vínculo inativo","warn"))+'</div>'+
     (!p.grant_active?'<div class="notice">O vínculo foi revogado ou expirou. Você pode consultar registros já mantidos pela clínica e atender solicitações de cópia; novos atendimentos exigem autorização.</div>':"")+
     '<div class="tabs">'+[["summary","Resumo"],["encounters","Atendimentos"],["prevention","Prevenção e tratamentos"],["documents","Documentos"]].map(([k,l])=>'<button class="'+(S.patientTab===k?"active":"")+'" data-act="patient-tab" data-id="'+k+'">'+l+'</button>').join("")+'</div>';
   if(S.patientTab==="summary"){content+='<div class="grid-main"><section class="card"><h2>Histórico da clínica</h2>'+(x.encounters.length?'<div class="list">'+x.encounters.slice(0,6).map(encRow).join("")+'</div>':empty("Sem atendimentos","Adicione um atendimento quando o pet estiver vinculado."))+'</section><section class="card"><h2>Rotina compartilhada</h2>'+(x.events.length?'<div class="list">'+x.events.slice(0,10).map(e=>'<div class="list-item"><span class="mini-icon">'+icon("note")+'</span><div class="grow"><h3>'+esc(e.type)+'</h3><p>'+esc(dt(e.occurred_on))+'</p></div></div>').join("")+'</div>':'<p>Sem registros autorizados de rotina.</p>')+'</section></div>'}
   if(S.patientTab==="encounters"){content+='<section class="card">'+section("Atendimentos",p.grant_active?btn("Novo","enc-new",p.id,"primary small","plus"):"")+(x.encounters.length?'<div class="list">'+x.encounters.map(encRow).join("")+'</div>':empty("Sem registros","Inicie um atendimento."))+'</section>'}
   if(S.patientTab==="prevention"){content+='<div class="grid-2"><section class="card">'+section("Prevenção",p.grant_active?btn("Registrar","prevention-new",p.id,"primary small","plus"):"")+(x.prevention.length?'<div class="list">'+x.prevention.map(e=>'<div class="list-item"><div class="grow"><h3>'+esc(e.kind+" · "+e.product)+'</h3><p>'+esc(dt(e.applied_on))+' · Lote: '+esc(e.lot||"Não informado")+'</p><p>'+esc(e.next_on?"Próximo: "+dt(e.next_on):"Sem prazo registrado")+'</p></div></div>').join("")+'</div>':empty("Nenhum registro","Adicione vacinas e preventivos."))+'</section><section class="card">'+section("Tratamentos prescritos",p.grant_active?btn("Registrar","treatment-new",p.id,"primary small","plus"):"")+(x.treatments.length?'<div class="list">'+x.treatments.map(e=>'<div class="list-item"><div class="grow"><h3>'+esc(e.name)+'</h3><p>'+esc(e.dose+" · "+e.instructions)+'</p><p>'+esc(dt(e.start_on))+'</p></div></div>').join("")+'</div>':empty("Nenhum tratamento","Registre apenas prescrição profissional existente."))+'</section></div>'}
   if(S.patientTab==="documents"){content+='<div class="stack gap24"><section class="card">'+section("Documentos clínicos",p.grant_active?btn("Adicionar","doc-new",p.id,"primary small","plus"):"")+'<div class="note">Arquivos carregados são documentos de trabalho. Não há assinatura digital ou certificação automática.</div>'+(x.documents.length?'<div class="list">'+x.documents.map(e=>docRow(e,p.grant_active)).join("")+'</div>':"<p>Nenhum documento cadastrado.</p>")+'</section><section class="card"><h2>Solicitações de cópia</h2>'+(x.copies.length?'<div class="list">'+x.copies.map(q=>'<div class="list-item"><div class="grow"><h3>Protocolo '+esc(q.id.slice(0,8))+'</h3><p>'+esc(dt(q.created_at))+'</p>'+(q.reason?'<p>'+esc(q.reason)+'</p>':"")+(q.receipt_at?'<p>Recebido: '+esc(dt(q.receipt_at))+'</p>':"")+'</div>'+badge(copyStatus(q.status))+'<div class="button-row">'+(q.status==="requested"?btn("Verificar identidade","copy-review",q.id,"secondary small","shield"):"")+(q.status==="reviewed"?btn("Disponibilizar","copy-deliver",q.id,"primary small","file"):"")+(["requested","reviewed"].includes(q.status)?btn("Recusar","copy-deny",q.id,"ghost danger small"):"")+'</div></div>').join("")+'</div>':empty("Nenhuma solicitação","Os pedidos do responsável aparecerão aqui."))+'</section></div>'}
 }
 else if(S.page==="agenda"){content=header("Agenda da clínica","Organize os horários e retornos.",btn("Agendar consulta","pro-appt-new","","primary","plus"))+'<section class="card">'+section("Compromissos")+(d.appointments.length?'<div class="list">'+d.appointments.map(a=>apptRow(a,true)).join("")+'</div>':empty("Sem compromissos","Agende o primeiro atendimento."))+'</section>'}
 else if(S.page==="review"){content=header("Revisão IA","Organize os rascunhos antes de finalizar.")+'<div class="grid-main"><section class="card">'+section("Fila de revisão",badge(d.drafts.length+" rascunho(s)"))+(d.drafts.length?'<div class="list">'+d.drafts.map(e=>'<div class="list-item"><span class="mini-icon">'+icon("note")+'</span><div class="grow"><h3>'+esc(e.pet_name)+'</h3><p>'+esc(dt(e.occurred_on))+' · Rascunho</p></div>'+btn("Analisar","review-ai",e.id,"primary small","ai")+btn("Abrir","open-enc",e.id,"secondary small")+'</div>').join("")+'</div>':empty("Tudo revisado","Novos rascunhos aparecerão aqui."))+'</section><aside class="review-panel"><h2>'+icon("ai")+' Análise documental</h2>'+(S.revision?'<p>'+esc(modeLabel(S.revision.mode))+'</p>'+(S.revision.findings.length?S.revision.findings.map(f=>'<article class="finding"><h3>'+esc(f.title)+'</h3><p>'+esc(f.reason)+'</p><p><b>Fonte:</b> '+esc(f.evidence)+'</p><p>'+esc(f.suggestion)+'</p></article>').join(""):'<div class="note">Nenhuma pendência detectada pelas regras. Revise clinicamente antes de finalizar.</div>')+btn("Abrir rascunho","open-enc",S.revision.id,"secondary","edit"):'<p>Selecione um rascunho para verificar completude, unidade de peso e registros na mesma data.</p>')+'<p class="tiny">Revisão de dados, não diagnóstico. O profissional permanece responsável pelo registro.</p></aside></div>'}
 shell(content);
 const search=$("#patient-search");if(search)search.addEventListener("input",()=>{S.search=search.value;$("#patients-list").innerHTML=patientCards()});
}
function patientCards(){const f=S.search.trim().toLowerCase();const p=(S.patients||[]).filter(x=>(x.name+" "+x.owner_name+" "+x.species).toLowerCase().includes(f));return p.length?p.map(x=>'<article class="patient-row"><span class="profile-icon">'+petIcon(x)+'</span><div class="grow"><h2>'+esc(x.name)+'</h2><p>'+esc(x.species)+" · "+esc(x.owner_name)+'</p>'+badge(x.grant_active?"Vínculo ativo":"Histórico retido",x.grant_active?"ok":"")+'</div>'+btn("Abrir","open-patient",x.id,"secondary small","arrow")+'</article>').join(""):empty("Nenhum paciente encontrado","O tutor deve compartilhar o pet com esta clínica.")}
function encRow(e){return '<div class="list-item"><span class="mini-icon">'+icon("note")+'</span><div class="grow"><h3>'+esc(dt(e.occurred_on))+' · '+esc(e.status==="final"?"Atendimento":"Rascunho")+'</h3><p>'+esc(e.complaint||"Relato ainda não informado")+'</p><p>'+esc(e.author_name||"")+'</p></div>'+badge(e.status==="final"?"Finalizado":"Rascunho",e.status==="final"?"ok":"ai")+btn("Abrir","open-enc",e.id,"secondary small","arrow")+'</div>'}
function renderAdmin(){
 const x=S.admin||[],m=S.metrics||[];
 shell(S.page==="metrics"?header("Observabilidade","Métricas locais, sem conteúdo de prontuário.")+'<section class="card"><div class="note">Langfuse '+(S.config.langfuse_configured?"configurado. Verifique exportação no painel remoto.":"não configurado. Métricas locais ativas.")+'</div>'+section("Últimas chamadas",btn("Atualizar","reload","","secondary small","refresh"))+(m.length?'<div class="status-table">'+m.map(r=>'<div class="metric-row"><span><b>'+esc(r.feature)+'</b><br>'+esc(r.mode)+'</span><span>'+esc(r.status)+'</span><span>'+esc(r.latency_ms)+' ms</span><span>'+esc(r.remote_status)+'<br>'+esc(dt(r.created_at))+'</span></div>').join("")+'</div>':empty("Sem chamadas","Explore o assistente ou revise um prontuário."))+'</section>':header("Verificação profissional","Confirme registro e empresa antes de liberar o acesso.")+'<section class="card"><div class="notice">Consulte o CRMV e o estabelecimento em fontes oficiais. Aprovar somente após verificação manual. '+(S.user.demo?"Aqui os dados são fictícios.":"")+'</div>'+(x.length?'<div class="list">'+x.map(v=>'<div class="list-item"><div class="grow"><h3>'+esc(v.name)+'</h3><p>'+esc(v.email)+'</p><p>CRMV '+esc(v.crm)+'/'+esc(v.uf)+' · '+esc(v.company)+'</p><p>'+esc(v.cnpj||"CNPJ não informado")+'</p></div>'+badge(v.status==="active"?"Verificado":v.status==="pending"?"Pendente":v.status,v.status==="active"?"ok":"")+'<div class="button-row">'+(v.status==="pending"?btn("Aprovar","admin-approve",v.id,"primary small")+btn("Recusar","admin-reject",v.id,"ghost danger small"):v.status==="active"?btn("Suspender","admin-suspend",v.id,"ghost danger small"):"")+'</div></div>').join("")+'</div>':empty("Nenhuma solicitação","Os cadastros profissionais aparecem aqui."))+'</section>')
}
async function refresh(reset=false){
 try{
  const r=await api("/me");S.user=r.user;S.csrf=r.csrf;S.mfa=r.mfa_ok;
  if(S.user.status!=="active"||(["vet","admin"].includes(S.user.role)&&!S.user.demo&&(!S.user.mfa_enabled||!S.mfa))){renderGate();return}
  if(S.user.role==="tutor"){
   S.pets=await api("/tutor/pets");if(!S.pets.some(p=>p.id===S.selected))selectTutorPet(S.pets[0]?.id||null);
   const petId=S.selected;
   const detail=petId?await api("/tutor/pets/"+petId):null;
   if(petId!==S.selected||S.user?.role!=="tutor")return;
   S.detail=detail;renderTutor();
  }else if(S.user.role==="vet"){
   [S.overview,S.patients]=await Promise.all([api("/pro/overview"),api("/pro/patients")]);
   if(S.patient)S.patientData=await api("/pro/patients/"+S.patient);renderPro();
  }else{
   if(S.page==="metrics")S.metrics=await api("/admin/metrics");else S.admin=await api("/admin/requests");renderAdmin()
  }
  if(reset)window.scrollTo({top:0,behavior:"instant"});
 }catch(e){if(e.message.includes("Sessão")||e.message.includes("Entre na sua conta")){S.user=null;S.csrf="";S.auth="choose";renderAuth();return}
 app.innerHTML='<main id="main" class="auth-shell"><div class="auth-panel"><h2>Não foi possível carregar.</h2><p class="error">'+esc(e.message)+'</p>'+btn("Tentar novamente","reload","","primary","refresh")+btn("Sair","logout","","secondary")+'</div></main>'}
}
function petFields(p={}){return field("Nome do pet","name","text",p.name||"",{required:true,max:50})+'<div class="two">'+field("Espécie","species","select",p.species||"Cão",{options:[["Cão","Cão"],["Gato","Gato"]]})+field("Raça","breed","text",p.breed||"")+'</div><div class="two">'+field("Nascimento (opcional)","birthdate","date",p.birthdate||"",{maxValue:nowDate()})+field("Peso (kg, opcional)","weight","number",p.weight||"",{min:"0.1",maxValue:"150",step:"0.1"})+'</div><div class="two">'+field("Sexo","sex","select",petSex(p),{options:[["","Não informado"],["Macho","Macho"],["Fêmea","Fêmea"]]})+field("Cor (opcional)","color","text",p.color||"")+'</div>'+field("Observações","notes","textarea",p.notes||"",{max:1000})}
function eventFields(type="Banho",day=nowDate()){return field("Tipo de cuidado","type","select",type,{options:kinds()})+field("Data","occurred_on","date",day,{required:true,maxValue:nowDate()})}
function appointmentFields(pro=false){const pp=pro?(S.patients||[]).filter(x=>x.grant_active):S.pets;return field("Pet","pet_id","select",pro?S.patient||pp[0]?.id:S.selected,{options:pp.map(x=>[x.id,x.name]),required:true})+field("Compromisso","title","text",pro?"Consulta":"",{required:true,max:120})+field("Data e horário","scheduled_at","datetime-local",nowDate()+"T09:00",{required:true})+field("Observações","notes","textarea","",{max:500})}
function encFields(e={},pid){let p=(S.patients||[]).filter(x=>x.grant_active);return field("Paciente","pet_id","select",pid||e.pet_id||p[0]?.id,{options:p.map(x=>[x.id,x.name]),required:true})+field("Data","occurred_on","date",e.occurred_on||nowDate(),{required:true,maxValue:nowDate()})+field("Relato do responsável","complaint","textarea",e.complaint||"",{max:2000})+field("Observações profissionais","observations","textarea",e.observations||"",{max:3000})+'<div class="two">'+field("Peso","weight","number",e.weight??"",{step:"0.01",min:"0.01",maxValue:"150"})+field("Unidade","weight_unit","select",e.weight_unit||"",{options:[["","Não informada"],["kg","kg"],["g","g"]]})+'</div>'+field("Plano registrado","plan","textarea",e.plan||"",{max:2500})+field("Notas internas","professional_notes","textarea",e.professional_notes||"",{max:3000})}
function cleanEnc(v,e){return {...v,weight:v.weight?Number(v.weight):null,version:e?.version??null}}
function findEnc(eid){return S.patientData?.encounters?.find(e=>e.id===eid)}
async function getEnc(eid){const found=findEnc(eid)||S.overview?.drafts?.find(x=>x.id===eid);if(!found)throw new Error("Atendimento não encontrado.");S.patientData=await api("/pro/patients/"+found.pet_id);const current=S.patientData.encounters.find(x=>x.id===eid);if(!current)throw new Error("Atendimento não encontrado.");return current
}
async function openEnc(eid){
 const e=await getEnc(eid);const p=S.patientData.pet;
 const actions=e.status==="draft"&&p.grant_active?'<div class="button-row">'+btn("Editar rascunho","enc-edit",e.id,"primary","edit")+btn("Analisar com IA","review-modal",e.id,"secondary","ai")+btn("Finalizar","enc-final",e.id,"secondary","check")+'</div>':e.status==="final"&&p.grant_active?btn("Adicionar adendo","enc-amend",e.id,"secondary","plus"):"";
 infoModal("Atendimento de "+p.name,'<div class="status-row">'+badge(e.status==="final"?"Finalizado":"Rascunho",e.status==="final"?"ok":"ai")+'<span class="muted">'+esc(dt(e.occurred_on))+'</span></div>'+[["Relato",e.complaint],["Observações",e.observations],["Peso",e.weight!=null?e.weight+" "+e.weight_unit:""],["Plano",e.plan],["Notas internas",e.professional_notes],["Resumo publicado",e.published_summary]].filter(x=>x[1]).map(([k,v])=>'<div><h3>'+esc(k)+'</h3><p class="doc-text">'+esc(v)+'</p></div>').join("")+(e.amendments||[]).map(a=>'<div class="note"><b>Adendo '+esc(dt(a.created_at))+'</b><p class="doc-text">'+esc(a.body)+'</p></div>').join("")+actions);
}
async function action(act,id){
 switch(act){
  case "theme":{
   const isLight=document.body.classList.toggle("light");
   preferredTheme=isLight?"light":"dark";
   try{localStorage.setItem("petcare-theme",preferredTheme)}catch(e){}
   $('meta[name="theme-color"]')?.setAttribute("content",isLight?"#f6f5f9":"#111018");
   const toggle=$(".account [data-act=theme],.auth-header [data-act=theme]");
   const currentIcon=toggle?.querySelector(".icon");
   if(currentIcon)currentIcon.innerHTML=I[isLight?"moon":"sun"];
   return;
  }
  case "close-dialog":dialog.close();return;
  case "choose-role":if(S.config.demo){await action("demo",id);return}S.role=id;S.auth="login";S.otp=false;renderAuth();$("#auth-form input")?.focus();return;
  case "auth-mode":{const email=$("#auth-form input[name=email]")?.value;if(email)S.loginEmail=email;S.auth=id;S.otp=false;renderAuth();($("#auth-form input")||$("#main"))?.focus();return}
  case "demo":{if(dialog.open)dialog.close();const r=await api("/auth/demo","POST",{role:id});setUser(r);await refresh(true);return}
  case "switch-demo":infoModal("Escolha um perfil de demonstração",'<div class="stack">'+btn("Tutor · Marina","demo","tutor","primary","pets")+btn("Veterinária · Clínica Aurora","demo","vet","secondary","med")+btn("Gestor · observabilidade","demo","admin","secondary","shield")+'</div><p class="tiny">Todos os dados de demonstração são fictícios.</p>');return;
  case "account":{
   if(S.user.role==="tutor"){S.page="account";renderTutor();window.scrollTo({top:0,behavior:"instant"});$("#main")?.focus({preventScroll:true});return}
   const security=S.user.mfa_enabled?badge("Dois fatores ativos","ok"):"";
   infoModal("Minha conta",'<div class="profile-top"><span class="profile-icon">'+icon("user")+'</span><div><h2>'+esc(S.user.name)+'</h2><p>'+esc(S.user.email)+'</p></div></div><div class="note">'+(S.user.role==="vet"?"Clínica: "+esc(S.user.clinic_name)+" · CRMV "+esc(S.user.crm)+"/"+esc(S.user.uf):"Gestão e observabilidade")+'</div><div class="stack">'+security+btn("Alternar tema","theme","","secondary","sun")+btn("Sair da conta","logout","","primary","logout")+'</div>');
   return;
  }
  case "logout":{
   try{await api("/auth/logout","POST")}catch(error){
    if(error.status!==401)throw new Error("Não foi possível sair da conta. Tente novamente.");
   }
   if(dialog.open)dialog.close();S.user=null;S.csrf="";S.auth="choose";S.otp=false;S.pets=[];S.detail=null;S.chat=[];S.sending=false;S.epoch=(S.epoch||0)+1;renderAuth();return;
  }
  case "reload":case "gate-refresh":await refresh(true);return;
  case "mfa-setup":{
   modal("Confirme sua senha",field("Senha atual","password","password","",{required:true,max:128,autocomplete:"current-password"}),async credentials=>{
    const result=await api("/auth/mfa/setup","POST",credentials);
    modal("Configurar autenticador",'<div class="note">Adicione a chave ao seu aplicativo autenticador.<br><b>'+esc(result.secret)+'</b></div>'+field("Código de 6 dígitos","code","text","",{required:true,minLength:6,max:6,autocomplete:"one-time-code"}),async code=>{
     await api("/auth/mfa/enable","POST",code);
     toast("Autenticação em dois fatores ativada.");
    },"Ativar");
   },"Gerar chave");
   return;
  }
  case "ask-general":S.chatScope="general";await action("nav","assistant");return;
  case "nav":S.page=id;S.petOpen=false;S.patient=null;S.patientData=null;S.revision=null;await refresh(true);$("#main")?.focus({preventScroll:true});return;
  case "open-pet":selectTutorPet(id);S.petOpen=true;S.petTab="routine";S.page="pets";await refresh(true);return;
  case "close-pet":S.petOpen=false;renderTutor();return;
  case "pet-tab":S.petTab=id;renderTutor();return;
  case "pet-new":modal("Cadastrar pet",petFields(),async v=>{const r=await api("/tutor/pets","POST",normalizePet(v));selectTutorPet(r.id);if(S.page!=="assistant")S.page="home";toast("Pet cadastrado.")});return;
  case "pet-edit":modal("Editar perfil",petFields(activePet()),async v=>{await api("/tutor/pets/"+S.selected,"PUT",normalizePet(v));toast("Perfil atualizado.")});return;
  case "pet-photo-edit":{
   modal("Foto de "+activePet().name,'<label>Selecione uma foto<input type="file" name="photo" accept="image/jpeg,image/png,image/webp" aria-describedby="pet-photo-help" required></label><p id="pet-photo-help" class="tiny">Escolha uma imagem JPEG, PNG ou WebP de até 12 MB.</p>',async ({photo})=>{
    await api(photoPath(id),"PUT",{image:await readFile(await preparePetPhoto(photo))});
    toast("Foto do pet atualizada.");
   },"Salvar foto");
   return;
  }
  case "pet-photo-remove":{
   modal("Remover foto do pet",'<p>O perfil voltará a exibir o ícone do pet.</p>',async()=>{
    await api(photoPath(id),"DELETE");
    toast("Foto removida.");
   },"Remover foto");
   return;
  }
  case "event-new":modal("Registrar cuidado",eventFields()+field("Observação (opcional)","notes","textarea","",{max:1200}),async v=>{await api("/tutor/pets/"+S.selected+"/events","POST",v);toast("Cuidado registrado.")});return;
  case "delete-event":modal("Excluir registro",'<p>Confirme a exclusão deste registro manual do histórico. A alteração ficará auditada.</p>',async()=>{await api("/tutor/events/"+id,"DELETE");toast("Registro excluído.")},"Excluir");return;
  case "task-new":modal("Novo cuidado",field("Nome do cuidado","title","text","",{required:true,max:120})+field("Tipo","type","select","Banho",{options:kinds()})+field("Prazo","due_on","date",nowDate(),{required:true}),async v=>{await api("/tutor/pets/"+S.selected+"/tasks","POST",v);toast("Cuidado agendado.")});return;
  case "task-done":await api("/tutor/tasks/"+id+"/complete","POST");toast("Cuidado concluído!");await refresh(false);return;
  case "task-cancel":modal("Cancelar cuidado","<p>Deseja cancelar este lembrete?</p>",async()=>{await api("/tutor/tasks/"+id+"/cancel","POST");toast("Cuidado cancelado.")},"Cancelar lembrete");return;
  case "appt-new":modal("Novo compromisso",appointmentFields(),async v=>{await api("/tutor/pets/"+v.pet_id+"/appointments","POST",v);selectTutorPet(v.pet_id);toast("Compromisso agendado.")});return;
  case "appt-done":case "appt-cancel":await api("/tutor/appointments/"+id+"/status","POST",{status:act==="appt-done"?"done":"cancelled"});toast("Compromisso atualizado.");await refresh(false);return;
  case "share-new":{const cs=await api("/clinics");if(!cs.length){toast("Nenhuma clínica verificada disponível.");return}modal("Compartilhar com uma clínica",field("Clínica verificada","clinic_id","select",cs[0].id,{options:cs.map(c=>[c.id,c.name]),required:true})+field("Finalidade","purpose","text","Acompanhamento do pet",{required:true,max:200})+field("Dados autorizados","scope","select","routine",{options:[["profile","Perfil do pet"],["routine","Perfil e histórico de rotina"]]})+field("Duração em dias","duration","number","90",{min:"1",maxValue:"365",required:true})+'<div class="note">Você poderá revogar este vínculo. Registros clínicos já criados podem precisar ser mantidos pela clínica.</div>',async v=>{await api("/tutor/pets/"+S.selected+"/grants","POST",{...v,duration:Number(v.duration)});toast("Vínculo autorizado.")},"Autorizar acesso");return}
  case "grant-revoke":modal("Revogar compartilhamento",'<p>O acesso à rotina será bloqueado. Registros clínicos já mantidos pela clínica permanecem para guarda e solicitações de cópia.</p>',async()=>{await api("/tutor/grants/"+id+"/revoke","POST");toast("Compartilhamento revogado.")},"Revogar");return;
  case "copy-new":{const g=S.detail.grants;const merged=new Map(g.map(x=>[x.clinic_id,x.clinic_name]));for(const e of [...(S.detail.summaries||[]),...(S.detail.documents||[]),...(S.detail.prevention||[]),...(S.detail.treatments||[]),...(S.detail.copies||[])])if(e.clinic_id)merged.set(e.clinic_id,e.clinic_name);if(!merged.size){toast("Nenhuma clínica vinculada a este pet.");return}modal("Solicitar cópia",field("Clínica","clinic_id","select",merged.keys().next().value,{options:[...merged.entries()]})+'<div class="note">A clínica deverá confirmar a identidade do solicitante e preparar a cópia do prontuário.</div>',async v=>{await api("/tutor/pets/"+S.selected+"/copies","POST",v);toast("Solicitação protocolada.")},"Solicitar");return}
  case "chat-scope":S.chatScope=id;renderTutor();$('[data-act="chat-scope"][aria-pressed="true"]')?.focus();return;
  case "chat-clear":S.chat=S.chat.filter(m=>(m.scope||"general")!==S.chatScope);S.chatDrafts[S.chatScope]="";renderTutor();$("#chat-message")?.focus();return;
  case "ask":{
   const composer=$("#chat-message");
   if(!composer||composer.disabled)return;
   S.chatDrafts[S.chatScope]=id;
   composer.value=id;composer.focus();return;
  }
  case "proposal-confirm":{const m=S.chat.find(x=>x.proposal?.id===id);if(!m)return;modal("Confirmar registro",eventFields(m.proposal.type,m.proposal.date),async v=>{await api("/ai/suggestions/"+id+"/confirm","POST",v);m.closed="Cuidado registrado com sua confirmação.";toast("Registro confirmado.")},"Confirmar cuidado");return}
  case "proposal-cancel":{await api("/ai/suggestions/"+id+"/cancel","POST");const m=S.chat.find(x=>x.proposal?.id===id);if(m)m.closed="Sugestão cancelada.";renderTutor();return}
  case "open-patient":case "open-patient-copies":S.patient=id;S.page="patients";S.patientTab=act==="open-patient-copies"?"documents":"summary";await refresh(true);return;
  case "close-patient":S.patient=null;S.patientData=null;renderPro();return;
  case "patient-tab":S.patientTab=id;renderPro();return;
  case "pro-appt-new":if(!(S.patients||[]).some(p=>p.grant_active)){toast("Não há pacientes autorizados.");return}modal("Agendar consulta",appointmentFields(true),async v=>{await api("/pro/appointments","POST",v);toast("Consulta agendada.")});return;
  case "pro-appt-done":case "pro-appt-cancel":await api("/pro/appointments/"+id+"/status","POST",{status:act==="pro-appt-done"?"done":"cancelled"});toast("Consulta atualizada.");await refresh(false);return;
  case "enc-new":if(!(S.patients||[]).some(p=>p.grant_active)){toast("Não há pacientes autorizados.");return}modal("Novo atendimento",encFields({},id||S.patient),async v=>{await api("/pro/encounters","POST",cleanEnc(v));S.patient=v.pet_id;S.page="patients";S.patientTab="encounters";toast("Rascunho criado.")},"Salvar rascunho");return;
  case "open-enc":await openEnc(id);return;
  case "enc-edit":{const e=await getEnc(id);modal("Editar atendimento",encFields(e),async v=>{await api("/pro/encounters/"+id,"PUT",cleanEnc(v,e));toast("Rascunho atualizado.")},"Salvar alterações");return}
  case "enc-final":{const e=await getEnc(id);modal("Finalizar atendimento",'<div class="note">Revise todos os campos. A finalização preserva o registro e publica o resumo abaixo ao tutor. Não equivale à assinatura digital.</div>'+field("Resumo para o responsável","summary","textarea","",{required:true,max:2000}),async v=>{await api("/pro/encounters/"+id+"/finalize","POST",{summary:v.summary,version:e.version});toast("Atendimento finalizado e resumo publicado.")},"Finalizar e publicar resumo");return}
  case "enc-amend":modal("Adicionar adendo",'<p>O registro original não será alterado.</p>'+field("Adendo","body","textarea","",{required:true,max:3000}),async v=>{await api("/pro/encounters/"+id+"/amend","POST",v);toast("Adendo registrado.")});return;
  case "review-ai":{S.revision={id,...await api("/ai/pro/"+id,"POST")};renderPro();toast("Revisão concluída.");return}
  case "review-modal":{infoModal("Revisando rascunho","<p>Preparando revisão...</p>");const r=await api("/ai/pro/"+id,"POST");infoModal("Revisão documental",'<p>'+esc(modeLabel(r.mode))+'</p>'+(r.findings.length?r.findings.map(f=>'<article class="finding"><h3>'+esc(f.title)+'</h3><p>'+esc(f.reason)+'</p><p>'+esc(f.suggestion)+'</p></article>').join(""):'<div class="note">Nenhuma pendência detectada pelas regras. Revise antes de finalizar.</div>')+btn("Voltar ao atendimento","open-enc",id,"primary","edit"));return}
  case "prevention-new":modal("Registrar prevenção",field("Categoria","kind","select","Vacina",{options:[["Vacina","Vacina"],["Antiparasitário","Antiparasitário"],["Vermífugo","Vermífugo"]]})+field("Produto","product","text","",{required:true,max:120})+field("Lote (obrigatório para vacina)","lot","text","",{max:80})+'<div class="two">'+field("Aplicação","applied_on","date",nowDate(),{required:true,maxValue:nowDate()})+field("Próxima data (opcional)","next_on","date","")+'</div>'+field("Observações","notes","textarea","",{max:1500}),async v=>{await api("/pro/patients/"+id+"/prevention","POST",{...v,next_on:v.next_on||null});toast("Prevenção registrada.")});return;
  case "treatment-new":modal("Registrar tratamento prescrito",'<div class="note">Registre somente o tratamento definido pelo profissional. A plataforma não calcula doses.</div>'+field("Medicamento","name","text","",{required:true})+field("Dose prescrita","dose","text","",{required:true})+field("Orientações","instructions","textarea","",{required:true})+'<div class="two">'+field("Início","start_on","date",nowDate(),{required:true})+field("Fim (opcional)","end_on","date","")+'</div>',async v=>{await api("/pro/patients/"+id+"/treatments","POST",{...v,end_on:v.end_on||null});toast("Tratamento registrado.")});return;
  case "doc-new":{
   const maxMb=S.config.max_pdf_mb||4;
   modal("Adicionar documento",field("Título","title","text","",{required:true,max:120})+field("Categoria","kind","select","Exame",{options:["Exame","Laudo","Orientação","Termo","Receita registrada","Outro"].map(s=>[s,s])})+field("Observação ou texto","body","textarea","",{max:8000})+field("Anexo PDF (até "+maxMb+" MB)","attachment","file")+'<div class="note">Use PDFs de origem confiável.</div>',async(v,f)=>{const file=f.elements.attachment.files[0];let attachment="",filename="";if(file){if(file.size>maxMb*1024*1024)throw new Error("Arquivo acima de "+maxMb+" MB.");attachment=await readFile(file);filename=file.name}await api("/pro/patients/"+id+"/documents","POST",{title:v.title,kind:v.kind,body:v.body,attachment,filename});toast("Documento salvo como não publicado.")});return;
  }
  case "doc-publish":{const d=S.patientData.documents.find(x=>x.id===id);modal(d.published?"Retirar publicação":"Publicar para o responsável",'<p>'+esc(d.title)+'</p><div class="note">Confirme o que será compartilhado. Este recurso não emite documento oficial assinado.</div>',async()=>{await api("/pro/documents/"+id+"/publish","POST",{published:!d.published});toast("Publicação atualizada.")},"Confirmar");return}
  case "copy-review":modal("Confirmar identidade",'<div class="note">Confira por procedimento apropriado a identidade do responsável e sua legitimidade antes de continuar.</div><label><span><input type="checkbox" name="verified" value="yes" required> Conferi a identidade e autorização.</span></label>',async v=>{if(v.verified!=="yes")throw new Error("Confirmação necessária.");await api("/pro/copies/"+id,"POST",{status:"reviewed",reason:"Identidade conferida pelo profissional."});toast("Solicitação verificada.")},"Confirmar verificação");return;
  case "copy-deliver":modal("Disponibilizar cópia",'<p>Confirme que as informações e os anexos foram revisados para disponibilização ao responsável.</p>',async()=>{await api("/pro/copies/"+id,"POST",{status:"delivered",reason:"Exportação disponibilizada pelo profissional."});toast("Cópia disponibilizada.")},"Disponibilizar");return;
  case "copy-deny":modal("Justificar recusa",field("Motivo","reason","textarea","",{required:true,max:800}),async v=>{await api("/pro/copies/"+id,"POST",{status:"denied",reason:v.reason});toast("Decisão registrada.")},"Registrar decisão");return;
  case "admin-approve":case "admin-reject":case "admin-suspend":{
   const decision=act.split("-")[1];const cs=decision==="approve"?await api("/admin/clinics"):[];
   modal("Confirmar decisão",'<p>'+esc(decision==="approve"?"Confirme que o CRMV e o vínculo com a empresa foram verificados.":decision==="suspend"?"A suspensão bloqueará sessões e acesso clínico.":"Confirme a recusa do cadastro.")+'</p>'+ (decision==="approve"?field("Estabelecimento confirmado","clinic_id","select","",{options:[["","Aprovar novo estabelecimento"],...cs.map(x=>[x.id,x.name+(x.cnpj?" · "+x.cnpj:"")])]}):""),
   async v=>{await api("/admin/requests/"+id,"POST",{decision,clinic_id:v.clinic_id||null});toast("Decisão registrada.")},"Confirmar");return}
  default:throw new Error("Ação não reconhecida.")
 }
}
function readFile(file){return new Promise((resolve,reject)=>{const r=new FileReader();r.onload=()=>resolve(String(r.result).split(",")[1]);r.onerror=()=>reject(new Error("Falha na leitura do arquivo."));r.readAsDataURL(file)})}
async function preparePetPhoto(file){
 if(!file?.size)throw new Error("Selecione uma foto do seu pet.");
 const sendLimit=2*1024*1024;
 if(file.size<=sendLimit)return file;
 if(file.size>12*1024*1024)throw new Error("A foto precisa ter até 12 MB.");
 if(!["image/jpeg","image/png","image/webp"].includes(file.type))throw new Error("Escolha uma imagem JPEG, PNG ou WebP.");
 let image;
 try{image=await createImageBitmap(file)}catch(error){throw new Error("Não foi possível abrir a foto. Tente outra imagem.")}
 try{
  const canvas=document.createElement("canvas");
  const scale=Math.min(1,1024/Math.max(image.width,image.height));
  canvas.width=Math.max(1,Math.round(image.width*scale));
  canvas.height=Math.max(1,Math.round(image.height*scale));
  const context=canvas.getContext("2d",{alpha:false});
  if(!context)throw new Error("Não foi possível reduzir a foto. Tente uma imagem de até 2 MB.");
  context.fillStyle="#fff";
  context.fillRect(0,0,canvas.width,canvas.height);
  context.drawImage(image,0,0,canvas.width,canvas.height);
  const resized=await new Promise(resolve=>canvas.toBlob(resolve,"image/jpeg",.88));
  if(!resized||resized.size>sendLimit)throw new Error("Não foi possível reduzir a foto. Tente uma imagem de até 2 MB.");
  return resized;
 }finally{image.close()}
}
document.addEventListener("click",async e=>{const el=e.target.closest("[data-act]");if(!el||el.disabled)return;const act=el.dataset.act;const id=el.dataset.id||"";el.disabled=true;try{await action(act,id)}catch(e){toast(e.message)}finally{el.disabled=false}});
document.addEventListener("error",event=>{if(event.target.matches?.(".pet-photo img"))event.target.remove()},true);
(async()=>{setPortal("public");try{S.config=await api("/config");const r=await api("/me");setUser(r);await refresh(false)}catch(e){S.auth="choose";renderAuth()}})();
