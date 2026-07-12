(()=>{"use strict";
const csrf=()=>document.cookie.split("; ").find(x=>x.startsWith("csrftoken="))?.split("=")[1]||"";

document.querySelectorAll(".li-proposal button[data-action]").forEach(button=>{
  button.addEventListener("click",async()=>{
    const card=button.closest(".li-proposal");
    const action=button.dataset.action;
    const url=card.dataset[`${action}Url`];

    if(!url){
      alert(`Не визначено URL для дії ${action}.`);
      return;
    }

    button.disabled=true;
    try{
      const response=await fetch(url,{
        method:"POST",
        headers:{
          "X-CSRFToken":csrf(),
          "Accept":"application/json"
        }
      });
      const text=await response.text();
      let payload;
      try{
        payload=JSON.parse(text);
      }catch{
        throw new Error(text.slice(0,500));
      }
      if(!response.ok||payload.ok===false){
        throw new Error(payload.message||`HTTP ${response.status}`);
      }
      window.location.reload();
    }catch(error){
      alert("Помилка: "+error.message);
      button.disabled=false;
    }
  });
});
})();