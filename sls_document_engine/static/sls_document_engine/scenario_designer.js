(() => {
  'use strict';
  const byId = id => document.getElementById(id);
  const qs = (selector, root=document) => root.querySelector(selector);
  const qsa = (selector, root=document) => [...root.querySelectorAll(selector)];
  const definitionNode = byId('scenario-definition');
  const fieldTypesNode = byId('scenario-field-types');
  if (!definitionNode || !fieldTypesNode) return;
  const definition = JSON.parse(definitionNode.textContent || '{}');
  const fieldTypes = JSON.parse(fieldTypesNode.textContent || '[]');
  const panels = qsa('.sd-panel');
  const steps = qsa('.sd-step');
  let activeStep = 1;

  function setStep(step){
    activeStep = Math.max(1, Math.min(7, Number(step) || 1));
    steps.forEach(button => button.classList.toggle('active', Number(button.dataset.step) === activeStep));
    panels.forEach(panel => panel.classList.toggle('active', Number(panel.dataset.panel) === activeStep));
    byId('step-prev').disabled = activeStep === 1;
    byId('step-next').disabled = activeStep === 7;
    const counter=byId('step-counter'); if(counter) counter.textContent=`Крок ${activeStep} із 7`;
    const bar=byId('progress-bar'); if(bar) bar.style.width=`${(activeStep/7)*100}%`;
    window.scrollTo({top:0, behavior:'smooth'});
  }
  steps.forEach(button => button.addEventListener('click', () => setStep(button.dataset.step)));
  byId('step-prev').addEventListener('click', () => setStep(activeStep - 1));
  byId('step-next').addEventListener('click', () => setStep(activeStep + 1));
  setStep(1);

  function esc(value){
    return String(value ?? '').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
  }
  function markerFor(key){ return '{{' + (key || 'field') + '}}'; }

  function fieldHtml(field={}){
    const typeOptions = fieldTypes.map(type => `<option value="${esc(type)}" ${type === (field.type || 'text') ? 'selected' : ''}>${esc(type)}</option>`).join('');
    const validation = field.validation || {};
    return `<div class="sd-field">
      <div class="sd-field-grid">
        <div><label>Key<input class="f-key" value="${esc(field.key || '')}"></label><label>Label<input class="f-label" value="${esc(field.label || '')}"></label></div>
        <div><label>Тип<select class="f-type">${typeOptions}</select></label><label><input type="checkbox" class="f-required" ${field.required ? 'checked' : ''}> Обов'язкове</label><label><input type="checkbox" class="f-readonly" ${field.readonly_when_autofilled ? 'checked' : ''}> Read-only після autofill</label></div>
        <div><label>Rows<input class="f-rows" type="number" min="1" value="${esc(field.rows || '')}"></label><label>Min length<input class="f-min" type="number" min="0" value="${esc(validation.min_length || '')}"></label></div>
        <div><label>Autofill paths<textarea class="f-autofill" placeholder="case.number&#10;client.full_name">${esc((field.autofill || []).join('\n'))}</textarea></label></div>
        <div><label>DOCX marker<input class="f-marker" value="${esc(field.marker || markerFor(field.key))}"></label><label>Placeholder<input class="f-placeholder" value="${esc(field.placeholder || '')}"></label><label>Visible if<input class="f-visible" value="${esc(field.visible_if || '')}"></label><label>Regex<input class="f-regex" value="${esc(validation.regex || '')}"></label></div>
        <button type="button" class="sd-icon-btn remove-field" title="Видалити поле">×</button>
      </div>
    </div>`;
  }

  function groupElement(group={}){
    const wrapper = document.createElement('section');
    wrapper.className = 'sd-group';
    wrapper.innerHTML = `<div class="sd-group-head"><input class="g-key" value="${esc(group.key || 'group')}"><input class="g-title" value="${esc(group.title || 'Нова група')}"><button type="button" class="sd-btn sd-btn-danger remove-group">Видалити</button></div>
      <div class="sd-grid sd-grid-2"><label>Опис<textarea class="g-description" rows="2">${esc(group.description || '')}</textarea></label><label>Visible if<input class="g-visible" value="${esc(group.visible_if || '')}"></label></div>
      <div class="sd-field-list">${(group.fields || []).map(fieldHtml).join('')}</div>
      <button type="button" class="sd-btn sd-btn-light add-field">+ Поле</button>`;
    qs('.add-field', wrapper).addEventListener('click', () => qs('.sd-field-list', wrapper).insertAdjacentHTML('beforeend', fieldHtml()));
    qs('.remove-group', wrapper).addEventListener('click', () => { if (confirm('Видалити групу з усіма полями?')) { wrapper.remove(); updateGroupsEmpty(); } });
    wrapper.addEventListener('click', event => {
      if (event.target.classList.contains('remove-field')) event.target.closest('.sd-field').remove();
    });
    return wrapper;
  }

  const groupsBuilder = byId('groups-builder');
  function updateGroupsEmpty(){ const e=byId('groups-empty'); if(e) e.hidden=groupsBuilder.children.length>0; }
  (definition.groups || []).forEach(group => groupsBuilder.appendChild(groupElement(group))); updateGroupsEmpty();
  byId('add-group').addEventListener('click', () => { groupsBuilder.appendChild(groupElement({key:`group_${groupsBuilder.children.length + 1}`, title:`${groupsBuilder.children.length + 1}. Нова група`, fields:[]})); updateGroupsEmpty(); });

  function addScalar(marker='', source=''){
    byId('scalars-builder').insertAdjacentHTML('beforeend', `<tr><td><input class="s-marker" value="${esc(marker)}"></td><td><input class="s-source" value="${esc(source)}"></td><td><button type="button" class="sd-icon-btn row-remove">×</button></td></tr>`);
  }
  Object.entries((definition.render || {}).scalars || {}).forEach(([marker, source]) => addScalar(marker, source));
  byId('add-scalar').addEventListener('click', () => addScalar());

  function addComputed(item={}){
    byId('computed-builder').insertAdjacentHTML('beforeend', `<tr><td><input class="c-key" value="${esc(item.key || '')}"></td><td><textarea class="c-template">${esc(item.template || item.text || '')}</textarea></td><td><input class="c-when" value="${esc(item.when || '')}"></td><td><button type="button" class="sd-icon-btn row-remove">×</button></td></tr>`);
  }
  ((definition.render || {}).computed || []).forEach(addComputed);
  byId('add-computed').addEventListener('click', () => addComputed());

  function addBlock(block={}){
    const extra = {...block}; delete extra.marker; delete extra.source; delete extra.transform;
    const transforms = ['lines','numbered_list','conditional_items','repeater'];
    byId('blocks-builder').insertAdjacentHTML('beforeend', `<tr><td><input class="b-marker" value="${esc(block.marker || '')}"></td><td><input class="b-source" value="${esc(block.source || '')}"></td><td><select class="b-transform">${transforms.map(v=>`<option ${v === block.transform ? 'selected' : ''}>${v}</option>`).join('')}</select></td><td><textarea class="b-extra">${esc(JSON.stringify(extra, null, 2))}</textarea></td><td><button type="button" class="sd-icon-btn row-remove">×</button></td></tr>`);
  }
  ((definition.render || {}).blocks || []).forEach(addBlock);
  byId('add-block').addEventListener('click', () => addBlock());
  document.addEventListener('click', event => { if (event.target.classList.contains('row-remove')) event.target.closest('tr').remove(); });
  byId('validation-editor').value = JSON.stringify((definition.validation || {}).rules || [], null, 2);

  function collectGroups(){
    return qsa('.sd-group', groupsBuilder).map(group => ({
      key: qs('.g-key', group).value.trim(),
      title: qs('.g-title', group).value.trim(),
      description: qs('.g-description', group).value.trim(),
      visible_if: qs('.g-visible', group).value.trim(),
      fields: qsa('.sd-field', group).map(row => {
        const key = qs('.f-key', row).value.trim();
        const validation = {};
        if (qs('.f-min', row).value) validation.min_length = Number(qs('.f-min', row).value);
        if (qs('.f-regex', row).value) validation.regex = qs('.f-regex', row).value;
        const result = {
          key,
          label: qs('.f-label', row).value.trim() || key,
          type: qs('.f-type', row).value,
          required: qs('.f-required', row).checked,
          readonly_when_autofilled: qs('.f-readonly', row).checked,
          autofill: qs('.f-autofill', row).value.split(/\n|,/).map(v => v.trim()).filter(Boolean),
          marker: qs('.f-marker', row).value.trim() || markerFor(key),
          placeholder: qs('.f-placeholder', row).value.trim(),
          visible_if: qs('.f-visible', row).value.trim(),
          validation,
        };
        if (qs('.f-rows', row).value) result.rows = Number(qs('.f-rows', row).value);
        return result;
      }),
    }));
  }

  byId('designer-form').addEventListener('submit', event => {
    try {
      byId('groups-json').value = JSON.stringify(collectGroups());
      const scalars = {};
      qsa('#scalars-builder tr').forEach(row => {
        const marker = qs('.s-marker', row).value.trim();
        const source = qs('.s-source', row).value.trim();
        if (marker) scalars[marker] = source;
      });
      byId('scalars-json').value = JSON.stringify(scalars);
      byId('computed-json').value = JSON.stringify(qsa('#computed-builder tr').map(row => ({key:qs('.c-key',row).value.trim(), template:qs('.c-template',row).value, when:qs('.c-when',row).value.trim()})).filter(item => item.key));
      byId('blocks-json').value = JSON.stringify(qsa('#blocks-builder tr').map(row => {
        const raw = qs('.b-extra', row).value.trim();
        const extra = raw ? JSON.parse(raw) : {};
        return {...extra, marker:qs('.b-marker',row).value.trim(), source:qs('.b-source',row).value.trim(), transform:qs('.b-transform',row).value};
      }).filter(item => item.marker));
      byId('validation-json').value = JSON.stringify(JSON.parse(byId('validation-editor').value || '[]'));
    } catch (error) {
      event.preventDefault();
      alert('Scenario Designer: ' + error.message);
    }
  });
})();
