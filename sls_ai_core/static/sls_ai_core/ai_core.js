(()=>{"use strict";
const app=document.getElementById("ai-workspace"),form=document.getElementById("ai-form"),
prompt=document.getElementById("ai-prompt"),messages=document.getElementById("ai-messages"),
status=document.getElementById("ai-status"),scope=document.getElementById("ai-context-scope"),
objectId=document.getElementById("ai-context-id");
let sessionId=null;
const csrf=()=>document.cookie.split("; ").find(x=>x.startsWith("csrftoken="))?.split("=")[1]||"";
const esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
function add(role,content){let el=document.createElement("article");el.className=`ai-message ${role}`;el.innerHTML=`<div class="role">${role==="user"?"ВИ":"SLS AI"}</div><div>${esc(content).replace(/\n/g,"<br>")}</div>`;messages.appendChild(el);messages.scrollTop=messages.scrollHeight}
form.addEventListener("submit",async e=>{e.preventDefault();let text=prompt.value.trim();if(!text)return;add("user",text);prompt.value="";status.textContent="Виконання через AI Gateway…";try{let r=await fetch(app.dataset.runUrl,{method:"POST",headers:{"Content-Type":"application/json","X-CSRFToken":csrf(),"Accept":"application/json"},body:JSON.stringify({prompt:text,context_scope:scope.value,context_object_id:objectId.value,session_id:sessionId})}),d=await r.json();if(!r.ok||d.ok===false)throw new Error(d.message||`HTTP ${r.status}`);sessionId=d.session_id;add("assistant",d.content);status.textContent=`${d.provider} · ${d.model} · usage ${d.usage?.total_units||0}`}catch(err){add("assistant",`Помилка: ${err.message}`);status.textContent="Запит завершився помилкою."}});
})();