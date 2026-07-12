(()=>{"use strict";
const app=document.getElementById("di-review");
const buildButton=document.getElementById("di-build");
const status=document.getElementById("di-build-status");
const csrf=()=>document.cookie.split("; ").find(x=>x.startsWith("csrftoken="))?.split("=")[1]||"";
const esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));

function showError(payload){
  const issues=payload?.blocking_issues||[];
  status.innerHTML=`<div class="di-inline-error"><b>${esc(payload?.message||"Помилка")}</b>${issues.length?`<ul>${issues.map(x=>`<li>${esc(x)}</li>`).join("")}</ul>`:""}</div>`;
}

if(!buildButton) return;

buildButton.addEventListener("click",async()=>{
  buildButton.disabled=true;
  status.textContent="Створення marked DOCX і draft scenario…";
  try{
    const response=await fetch(app.dataset.buildUrl,{
      method:"POST",
      headers:{
        "Content-Type":"application/json",
        "X-CSRFToken":csrf(),
        "Accept":"application/json"
      },
      body:JSON.stringify({
        title:document.getElementById("di-title").value,
        code:document.getElementById("di-code").value,
        category:document.getElementById("di-category").value,
        analysis:window.SLS_ANALYSIS
      })
    });
    const payload=await response.json();
    if(!response.ok||payload.ok===false){
      showError(payload);
      buildButton.disabled=false;
      return;
    }

    status.innerHTML=`
      <div class="di-inline-success">
        <b>Draft готовий.</b>
        <span>Quality: ${esc(payload.quality?.score??"—")}</span>
        <button id="save-draft" type="button">Зберегти у Document Platform</button>
      </div>`;

    document.getElementById("save-draft").addEventListener("click",async event=>{
      const saveButton=event.currentTarget;
      saveButton.disabled=true;
      saveButton.textContent="Збереження…";
      try{
        const saveResponse=await fetch(payload.save_url,{
          method:"POST",
          headers:{
            "X-CSRFToken":csrf(),
            "Accept":"application/json"
          }
        });
        const saved=await saveResponse.json();
        if(!saveResponse.ok||saved.ok===false){
          showError(saved);
          saveButton.disabled=false;
          saveButton.textContent="Повторити збереження";
          return;
        }

        status.innerHTML=`
          <div class="di-inline-success">
            <b>${esc(saved.message)}</b>
            <span>Сценарій: ${esc(saved.scenario_code)}</span>
            <a class="di-open-editor" href="${esc(saved.edit_url)}">
              Відкрити Scenario Editor →
            </a>
          </div>`;

        window.setTimeout(()=>{
          window.location.assign(saved.edit_url);
        },700);
      }catch(error){
        showError({message:`Помилка збереження: ${error.message}`});
        saveButton.disabled=false;
        saveButton.textContent="Повторити збереження";
      }
    });
  }catch(error){
    showError({message:`Помилка створення draft: ${error.message}`});
    buildButton.disabled=false;
  }
});
})();