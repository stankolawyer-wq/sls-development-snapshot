(()=>{"use strict";
const app=document.getElementById("ai-workspace");
const form=document.getElementById("ai-form");
const prompt=document.getElementById("ai-prompt");
const messages=document.getElementById("ai-messages");
const status=document.getElementById("ai-status");
const provider=document.getElementById("ai-provider");
const scope=document.getElementById("ai-context-scope");
const searchWrap=document.getElementById("context-search-wrap");
const search=document.getElementById("ai-context-search");
const results=document.getElementById("ai-context-results");
const active=document.getElementById("active-context");
const activeType=document.getElementById("active-context-type");
const activeLabel=document.getElementById("active-context-label");
const activeMeta=document.getElementById("active-context-meta");
const consentWrap=document.getElementById("external-consent");
const consent=document.getElementById("external-transfer-confirmed");
const health=document.getElementById("provider-health");
let sessionId=null,selectedContext=null,searchTimer=null;

const csrf=()=>document.cookie.split("; ").find(x=>x.startsWith("csrftoken="))?.split("=")[1]||"";
const esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const scopeLabel=value=>({case:"Судова справа",client:"Клієнт",document:"Документ",contract:"Договір",service:"Послуга"}[value]||"Контекст");

async function jsonFetch(url,options={}){
  const response=await fetch(url,options);
  const text=await response.text();
  let payload;
  try{payload=JSON.parse(text)}catch{throw new Error(text.slice(0,700)||`HTTP ${response.status}`)}
  if(!response.ok||payload.ok===false)throw new Error(payload.message||`HTTP ${response.status}`);
  return payload;
}

function addMessage(role,content,meta=""){
  const element=document.createElement("article");
  element.className=`ai-message ${role}`;
  element.innerHTML=`<div class="role">${role==="user"?"ВИ":role==="error"?"ПОМИЛКА":"SLS AI"}</div><div>${esc(content).replace(/\n/g,"<br>")}</div>${meta?`<small class="message-meta">${esc(meta)}</small>`:""}`;
  messages.appendChild(element);
  messages.scrollTop=messages.scrollHeight;
}

function updateExternalUI(){
  const option=provider.selectedOptions[0];
  const external=option?.dataset.external==="1";
  consentWrap.classList.toggle("hidden",!external);
  if(!external)consent.checked=false;
  const notice=document.getElementById("mode-notice");
  notice.className=`ai-notice ${external?"external":"local"}`;
  notice.innerHTML=external
    ? "<b>Зовнішній AI:</b> перед надсиланням потрібне підтвердження передачі запиту та вибраного контексту."
    : "<b>Локальний режим:</b> Mock Provider не передає дані назовні.";
}

async function updateHealth(){
  try{
    const payload=await jsonFetch(`${app.dataset.healthUrl}?provider=${encodeURIComponent(provider.value)}`);
    const item=payload.health||{};
    health.className=`ai-health ${item.ok?"ok":"bad"}`;
    health.innerHTML=`<b>${esc(item.provider||provider.value)}</b><span>${esc(item.message||"")}</span>`;
  }catch(error){
    health.className="ai-health bad";
    health.innerHTML=`<b>${esc(provider.value)}</b><span>${esc(error.message)}</span>`;
  }
}

function clearContext(){
  selectedContext=null;
  active.classList.add("hidden");
  search.value="";
  results.innerHTML="";
}

function chooseContext(item){
  selectedContext=item;
  activeType.textContent=scopeLabel(item.scope);
  activeLabel.textContent=item.label;
  const meta=Object.entries(item.metadata||{}).filter(([,v])=>v).map(([k,v])=>`${k}: ${v}`).join(" · ");
  activeMeta.textContent=meta;
  active.classList.remove("hidden");
  search.value=item.label;
  results.innerHTML="";
}

async function runSearch(){
  if(scope.value==="none"||!search.value.trim()){results.innerHTML="";return}
  try{
    const payload=await jsonFetch(`${app.dataset.contextSearchUrl}?scope=${encodeURIComponent(scope.value)}&q=${encodeURIComponent(search.value.trim())}`);
    results.innerHTML="";
    for(const item of payload.results||[]){
      const button=document.createElement("button");
      button.type="button";
      button.className="ai-context-result";
      const meta=Object.values(item.metadata||{}).filter(Boolean).join(" · ");
      button.innerHTML=`<b>${esc(item.label)}</b>${meta?`<small>${esc(meta)}</small>`:""}`;
      button.onclick=()=>chooseContext(item);
      results.appendChild(button);
    }
  }catch(error){
    results.innerHTML=`<div class="ai-context-result"><b>Помилка пошуку</b><small>${esc(error.message)}</small></div>`;
  }
}

scope.addEventListener("change",()=>{
  clearContext();
  const enabled=scope.value!=="none";
  searchWrap.classList.toggle("hidden",!enabled);
  if(enabled)search.focus();
});
search.addEventListener("input",()=>{
  clearTimeout(searchTimer);
  searchTimer=setTimeout(runSearch,250);
});
document.getElementById("clear-context").onclick=clearContext;
provider.addEventListener("change",()=>{updateExternalUI();updateHealth()});
document.getElementById("new-session").onclick=()=>{
  sessionId=null;clearContext();scope.value="none";searchWrap.classList.add("hidden");
  messages.innerHTML='<article class="ai-message assistant"><div class="role">SLS AI</div><p>Нова сесія. Опишіть завдання.</p></article>';
};

document.querySelectorAll(".ai-session").forEach(button=>{
  button.addEventListener("click",async()=>{
    try{
      const url=app.dataset.sessionUrlTemplate.replace("__ID__",button.dataset.sessionId);
      const payload=await jsonFetch(url);
      sessionId=payload.session.id;
      document.querySelectorAll(".ai-session").forEach(x=>x.classList.remove("active"));
      button.classList.add("active");
      messages.innerHTML="";
      for(const item of payload.session.messages||[])addMessage(item.role==="user"?"user":"assistant",item.content);
      const objects=payload.session.context_objects||[];
      scope.value=payload.session.context_scope||"none";
      searchWrap.classList.toggle("hidden",scope.value==="none");
      if(objects[0])chooseContext(objects[0]);else clearContext();
    }catch(error){addMessage("error",error.message)}
  });
});

form.addEventListener("submit",async event=>{
  event.preventDefault();
  const text=prompt.value.trim();
  if(!text)return;
  if(scope.value!=="none"&&!selectedContext){
    addMessage("error","Оберіть конкретний об’єкт зі списку результатів пошуку.");
    return;
  }
  const external=provider.selectedOptions[0]?.dataset.external==="1";
  if(external&&!consent.checked){
    addMessage("error","Підтвердьте зовнішню передачу даних.");
    return;
  }

  addMessage("user",text,selectedContext?`${scopeLabel(selectedContext.scope)}: ${selectedContext.label}`:"Без контексту");
  prompt.value="";
  status.textContent="AI обробляє запит…";
  document.getElementById("send-button").disabled=true;

  try{
    const payload=await jsonFetch(app.dataset.runUrl,{
      method:"POST",
      headers:{"Content-Type":"application/json","X-CSRFToken":csrf(),"Accept":"application/json"},
      body:JSON.stringify({
        prompt:text,
        provider_code:provider.value,
        context_scope:scope.value,
        context_object:selectedContext,
        external_transfer_confirmed:external&&consent.checked,
        session_id:sessionId
      })
    });
    sessionId=payload.session_id;
    const usage=payload.usage?.total_units||0;
    addMessage("assistant",payload.content,`${payload.provider} · ${payload.model} · usage ${usage}`);
    status.textContent=`Готово · ${payload.provider} · ${payload.model}`;
  }catch(error){
    addMessage("error",error.message);
    status.textContent="Запит завершився помилкою.";
  }finally{
    document.getElementById("send-button").disabled=false;
  }
});

updateExternalUI();
updateHealth();
})();