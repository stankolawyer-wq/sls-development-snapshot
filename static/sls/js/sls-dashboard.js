(function(){
  'use strict';
  function tick(){
    var el=document.querySelector('[data-sls-clock]');
    if(!el) return;
    var now=new Date();
    el.textContent=now.toLocaleDateString('uk-UA',{weekday:'long',day:'2-digit',month:'long',year:'numeric'})+' · '+now.toLocaleTimeString('uk-UA',{hour:'2-digit',minute:'2-digit',hour12:false});
  }
  tick();
  setInterval(tick,30000);
})();

