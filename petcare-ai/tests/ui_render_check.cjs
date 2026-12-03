// Render tests, not a browser test: exercise the actual markup functions against API payloads.
const vm=require("node:vm"), fs=require("node:fs"), assert=require("node:assert/strict");
const {execFileSync}=require("node:child_process");
const fixture=JSON.parse(execFileSync(process.env.PYTHON||"python",["tests/ui_fixtures.py"],{encoding:"utf8"}));
const nodes=new Map();
function node(){return {innerHTML:"",textContent:"",dataset:{},events:{},addEventListener(name,handler){this.events[name]=handler},querySelector(){return this.submitButton??={}},setAttribute(){},focus(){},classList:{contains(){return false},add(){},toggle(){}},scrollHeight:0};}
const document={querySelector(s){if(!nodes.has(s))nodes.set(s,node());return nodes.get(s)},body:node(),addEventListener(){}};
class MockFormData{constructor(form){this.form=form}entries(){return Object.entries(this.form.fields)}}
const ctx=vm.createContext({document,localStorage:{getItem(){return null}},fetch:async()=>({ok:false,json:async()=>({detail:"offline"})}),FormData:MockFormData,window:{scrollTo(){}},URL,setTimeout,clearTimeout,console});
const code=fs.readFileSync("static/app.js","utf8");
vm.runInContext(code.slice(0,code.lastIndexOf("(async()=>{try{if(localStorage")),ctx);
ctx.fixture=fixture;
let count=0;
function check(expr,marker){
 vm.runInContext(expr,ctx);const html=nodes.get("#app").innerHTML;
 assert(html.includes(marker),marker);assert(!html.includes("undefined"),"undefined rendered");assert(!html.includes("[object Object]"),"bad object rendered");count++;
}
check('S.config=fixture.config;S.auth="choose";renderAuth()',"Testar tutor");
check('S.config.demo=false;S.auth="choose";renderAuth()',"Sou veterinário");
assert.equal((nodes.get("#app").innerHTML.match(/data-act="choose-role"/g)||[]).length,2);
check('S.config.demo=false;S.auth="login";renderAuth()',"Entrar como tutor");
assert.doesNotMatch(nodes.get("#app").innerHTML,/Esqueci minha senha|Confirme seu e-mail/);
check('S.auth="register";S.role="tutor";renderAuth()',"Criar conta de tutor");
assert.deepEqual([...nodes.get("#app").innerHTML.matchAll(/<input\s+name="([^"]+)"/g)].map(match=>match[1]),["name","email","password"]);
check('S.auth="register";S.role="vet";renderAuth()',"Criar conta de veterinário");
assert.deepEqual([...nodes.get("#app").innerHTML.matchAll(/<input\s+name="([^"]+)"/g)].map(match=>match[1]),["name","email","password"]);
check('S.user={name:"Vet",role:"vet",status:"pending",clinic_id:null};renderGate()',"Complete seu perfil profissional");
check('S.user.clinic_id="clinic";S.user.crm="123";S.user.uf="PE";renderGate()',"Cadastro em análise");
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

async function checkSignup(){
 const formFields={name:"Conta de teste",email:"teste@example.invalid",password:"Senha-teste-123"};
 const requests=[];
 const session={user:null,csrf:"csrf-teste",mfa_ok:false};
 ctx.fetch=async (path,options)=>{
  requests.push(path);
  let result;
  if(path==="/api/auth/register"){
   const {role,...fields}=JSON.parse(options.body);
   assert.deepEqual(fields,formFields);
   session.user={id:role,name:fields.name,role,status:role==="vet"?"pending":"active",clinic_id:null};
   result=session;
  }else if(path==="/api/me")result=session;
  else if(path==="/api/tutor/pets")result=[];
  else if(path==="/api/auth/professional-profile"){
   assert.equal(options.headers["X-CSRF-Token"],session.csrf);
   const {crm,uf,company}=JSON.parse(options.body);
   Object.assign(session.user,{crm,uf,clinic_id:"vet-clinic",clinic_name:company});
   result=session;
  }else throw new Error("Rota inesperada no teste: "+path);
  return {ok:true,json:async()=>result};
 };
 const submit=async (selector,fields)=>{
  const form=nodes.get(selector);
  form.fields=fields;
  await form.events.submit({preventDefault(){}});
 };
 vm.runInContext('S.role="tutor";S.auth="register";renderAuth()',ctx);
 await submit("#auth-form",formFields);
 assert.equal(vm.runInContext("S.user.role",ctx),"tutor");
 assert.match(nodes.get("#app").innerHTML,/Meus pets/);
 assert.deepEqual(requests.splice(0),["/api/auth/register","/api/me","/api/tutor/pets"]);
 vm.runInContext('S.role="vet";S.auth="register";renderAuth()',ctx);
 await submit("#auth-form",formFields);
 assert.equal(vm.runInContext("S.user.role",ctx),"vet");
 assert.match(nodes.get("#app").innerHTML,/Complete seu perfil profissional/);
 await submit("#professional-profile-form",{crm:"123",uf:"PE",company:"Clínica de teste",cnpj:""});
 assert.match(nodes.get("#app").innerHTML,/Cadastro em análise/);
 assert.deepEqual(requests,["/api/auth/register","/api/me","/api/auth/professional-profile","/api/me"]);
}
checkSignup().then(()=>{
 console.log(count+" renderizações com dados sintéticos, cadastro de tutor e veterinário, envio do perfil profissional e escape de HTML verificados.");
}).catch(error=>{console.error(error);process.exitCode=1});
