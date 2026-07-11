(() => {
'use strict';
const app=document.getElementById('fields-editor');
if(!app)return;
const csrf=()=>document.cookie.split('; ').find(x=>x.startsWith('csrftoken='))?.split('=')[1]||'';
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let groups=JSON.parse(document.getElementById('fe-data').textContent||'[]');
const types=JSON.parse(document.getElementById('fe-types').textContent||'[]');
const root=document.getElementById('fe-groups');
const status=document.getElementById('fe-status');

function fieldRow(f,gi,fi){
 const opts=types.map(t=>`<option value="${esc(t)}"${t===f.type?' selected':''}>${esc(t)}</option>`).join('');
 return `<div class="fe-field" data-gi="${gi}" data-fi="${fi}">
   <div class="fe-drag">↕</div>
   <label>Назва<input data-k="label" value="${esc(f.label)}"></label>
   <label>Ключ<input data-k="key" value="${esc(f.key)}" ${f.used_in_docx?'readonly':''}></label>
   <label>Тип<select data-k="type">${opts}</select></label>
   <label class="fe-check"><input type="checkbox" data-k="show_in_workspace" ${f.show_in_workspace?'checked':''}>Показувати</label>
   <label class="fe-check"><input type="checkbox" data-k="required" ${f.required?'checked':''}>Обов’язкове</label>
   <label class="fe-check"><input type="checkbox" data-k="editable" ${f.editable?'checked':''}>Редаговане</label>
   <div class="fe-field-actions">
     <button type="button" data-up>↑</button><button type="button" data-down>↓</button>
     ${f.used_in_docx?'<span title="Поле використовується в DOCX">DOCX</span>':'<button type="button" data-delete>Видалити</button>'}
   </div>
 </div>`;
}
function render(){
 root.innerHTML=groups.map((g,gi)=>`<section class="fe-group" data-gi="${gi}">
   <div class="fe-group-head">
    <input class="fe-group-title" value="${esc(g.title)}" placeholder="Назва групи">
    <div><button type="button" data-add-field>＋ Поле</button><button type="button" data-group-up>↑</button><button type="button" data-group-down>↓</button></div>
   </div>
   <div>${(g.fields||[]).map((f,fi)=>fieldRow(f,gi,fi)).join('')}</div>
 </section>`).join('');
 bind();
}
function read(){
 document.querySelectorAll('.fe-group').forEach(sec=>{
   const gi=+sec.dataset.gi;
   groups[gi].title=sec.querySelector('.fe-group-title').value.trim()||'Дані документа';
   sec.querySelectorAll('.fe-field').forEach(row=>{
     const fi=+row.dataset.fi, f=groups[gi].fields[fi];
     row.querySelectorAll('[data-k]').forEach(el=>f[el.dataset.k]=el.type==='checkbox'?el.checked:el.value);
   });
 });
}
function move(arr,from,to){if(to<0||to>=arr.length)return;arr.splice(to,0,arr.splice(from,1)[0]);}
function bind(){
 document.querySelectorAll('[data-add-field]').forEach(b=>b.onclick=()=>{read();const gi=+b.closest('.fe-group').dataset.gi;groups[gi].fields.push({key:`custom_${Date.now()}`,label:'Нове поле',type:'text',required:false,editable:true,show_in_workspace:true,rows:3,marker:'',used_in_docx:false});render()});
 document.querySelectorAll('[data-delete]').forEach(b=>b.onclick=()=>{read();const r=b.closest('.fe-field'),gi=+r.dataset.gi,fi=+r.dataset.fi;groups[gi].fields.splice(fi,1);render()});
 document.querySelectorAll('[data-up]').forEach(b=>b.onclick=()=>{read();const r=b.closest('.fe-field'),gi=+r.dataset.gi,fi=+r.dataset.fi;move(groups[gi].fields,fi,fi-1);render()});
 document.querySelectorAll('[data-down]').forEach(b=>b.onclick=()=>{read();const r=b.closest('.fe-field'),gi=+r.dataset.gi,fi=+r.dataset.fi;move(groups[gi].fields,fi,fi+1);render()});
 document.querySelectorAll('[data-group-up]').forEach(b=>b.onclick=()=>{read();const gi=+b.closest('.fe-group').dataset.gi;move(groups,gi,gi-1);render()});
 document.querySelectorAll('[data-group-down]').forEach(b=>b.onclick=()=>{read();const gi=+b.closest('.fe-group').dataset.gi;move(groups,gi,gi+1);render()});
}
document.getElementById('fe-add-group').onclick=()=>{read();groups.push({key:`group_${Date.now()}`,title:'Нова група',description:'',fields:[]});render()};
document.getElementById('fe-save').onclick=async()=>{read();status.textContent='Збереження…';try{const r=await fetch(app.dataset.saveUrl,{method:'POST',headers:{'Content-Type':'application/json','X-CSRFToken':csrf(),'Accept':'application/json'},body:JSON.stringify({groups})});const d=await r.json();if(!r.ok)throw new Error(d.message||`HTTP ${r.status}`);status.innerHTML=`<div class="dp-success">${esc(d.message)}</div>`}catch(e){status.innerHTML=`<div class="dp-error">${esc(e.message)}</div>`}};
render();
})();