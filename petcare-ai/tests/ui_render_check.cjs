// Render tests, not a browser test: exercise the actual markup functions against API payloads.
const vm=require("node:vm"), fs=require("node:fs"), assert=require("node:assert/strict");
const {execFileSync}=require("node:child_process");
const fixture=JSON.parse(execFileSync(process.env.PYTHON||"python",["tests/ui_fixtures.py"],{encoding:"utf8"}));
const nodes=new Map();
function node(){return {innerHTML:"",textContent:"",addEventListener(){},classList:{contains(){return false},add(){},toggle(){}},scrollHeight:0};}
const document={querySelector(s){if(!nodes.has(s))nodes.set(s,node());return nodes.get(s)},body:node(),addEventListener(){}};
const ctx=vm.createContext({document,localStorage:{getItem(){return null}},fetch:async()=>({ok:false,json:async()=>({detail:"offline"})}),window:{scrollTo(){}},URL,setTimeout,clearTimeout,console});
const code=fs.readFileSync("static/app.js","utf8");
vm.runInContext(code.slice(0,code.lastIndexOf("(async()=>{try{if(localStorage")),ctx);
ctx.fixture=fixture;
let count=0;
function check(expr,marker){
 vm.runInContext(expr,ctx);const html=nodes.get("#app").innerHTML;
 assert(html.includes(marker),marker);assert(!html.includes("undefined"),"undefined rendered");assert(!html.includes("[object Object]"),"bad object rendered");count++;
}
check('S.config=fixture.config;S.auth="choose";renderAuth()',"Testar tutor");
check('S.config.demo=false;S.auth="login";renderAuth()',"Entrar como tutor");
check('S.auth="register";S.role="vet";renderAuth()',"Empresa / estabelecimento");
check('S.auth="verify";renderAuth()',"Confirme seu e-mail");
check('S.auth="forgot";renderAuth()',"Solicitar código");
check('S.auth="reset";renderAuth()',"Alterar senha");
check('S.auth="resend";renderAuth()',"Solicitar novo código");
check('S.auth="login";S.config.registration_available=false;renderAuth()',"envio de e-mail está inativo");
check('S.user={name:"Vet",status:"pending",verified:true,crm:"123",uf:"PE"};renderGate()',"Cadastro em análise");
check('S.user.status="active";renderGate()',"autenticação em dois fatores");
check('S.user=fixture.tutor.user;S.pets=fixture.tutor.pets;S.selected=S.pets[0].id;S.detail=fixture.tutor.detail;S.page="home";renderTutor()',"Último banho");
check('S.page="pets";S.petOpen=false;renderTutor()',"Meus pets");
for(const [tab,m] of [["routine","Cuidados"],["history","Histórico de cuidados"],["clinic","Clínicas vinculadas"]])check('S.petOpen=true;S.petTab="'+tab+'";renderTutor()',m);
check('S.page="agenda";renderTutor()',"Compromissos");
check('S.page="assistant";S.chat=[{role:"user",text:"<img src=x onerror=alert(1)>"},{role:"answer",text:"Confira",proposal:{id:"example",type:"Banho",date:fixture.tutor.detail.today}}];renderTutor()',"&lt;img src=x");
check('S.chat=[{scope:"general",role:"answer",text:"Leia 【1】 【2】",sources:[{title:"Guia de cuidados",url:"https://example.com/guia"},{title:"Teste",url:"javascript:alert(1)"}]}];renderTutor()','class="chat-citation" href="https://example.com/guia"');
assert(!nodes.get("#app").innerHTML.includes("javascript:alert"),"unsafe citation URL rendered");
check('S.selected=null;S.pets=[];S.detail=null;S.chat=[];renderTutor()',"O que você quer saber?");
check('S.chatScope="routine";renderTutor()',"Seu pet ainda não tem um perfil");
check('S.user=fixture.vet.user;S.overview=fixture.vet.overview;S.patients=fixture.vet.patients;S.patientData=fixture.vet.detail;S.patient=null;S.page="home";renderPro()',"Bom trabalho,");
check('S.page="patients";renderPro()',"Buscar paciente");
for(const [tab,m] of [["summary","Histórico da clínica"],["encounters","Atendimentos"],["prevention","Tratamentos prescritos"],["documents","Solicitações de cópia"]])check('S.patient=S.patientData.pet.id;S.patientTab="'+tab+'";renderPro()',m);
check('S.page="agenda";renderPro()',"Agenda da clínica");
check('S.page="review";renderPro()',"Revisão IA");
check('S.user=fixture.admin.user;S.admin=fixture.admin.requests;S.metrics=fixture.admin.metrics;S.page="home";renderAdmin()',"Verificação profissional");
check('S.page="metrics";renderAdmin()',"Observabilidade");
console.log(count+" renderizações de interface verificadas com dados sintéticos da API; escape XSS verificado. Não substitui teste visual.");
