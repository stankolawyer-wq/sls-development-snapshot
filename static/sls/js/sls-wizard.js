/* =========================================================
   SLS Design System 5.0 – SLS Wizard
   Stable progressive enhancement for Django Admin.
   Does not delete data. It only sets existing Django fields
   and hides irrelevant UI blocks.
   ========================================================= */
(function () {
  'use strict';

  const doc = document;
  const qs = (s, r = doc) => r.querySelector(s);
  const qsa = (s, r = doc) => Array.from(r.querySelectorAll(s));

  function isAdminForm() {
    return !!qs('#content-main form') && !doc.body.classList.contains('change-list');
  }

  function pathHas(value) {
    return window.location.pathname.indexOf(value) !== -1;
  }

  function id(name) {
    return doc.getElementById('id_' + name);
  }

  function getValue(name) {
    const el = id(name);
    if (!el) return '';
    if (el.type === 'checkbox') return el.checked ? '1' : '';
    return el.value || '';
  }

  function setValue(name, value) {
    const el = id(name);
    if (!el) return false;
    if (el.type === 'checkbox') {
      el.checked = !!value;
    } else {
      el.value = value;
    }
    el.dispatchEvent(new Event('change', { bubbles: true }));
    el.dispatchEvent(new Event('input', { bubbles: true }));
    return true;
  }

  function labelOf(name) {
    const el = id(name);
    if (!el) return '';
    if (el.tagName === 'SELECT') {
      const opt = el.options[el.selectedIndex];
      return opt ? opt.textContent.trim() : '';
    }
    return el.value || '';
  }

  function normalize(text) {
    return String(text || '').toLowerCase().replace(/\s+/g, ' ').trim();
  }

  function fieldRow(name) {
    return qs('.form-row.field-' + name) ||
           qs('.form-row[class*=" field-' + name + '"]') ||
           qs('[class*="field-' + name + '"]');
  }

  function showRow(name, visible) {
    const row = fieldRow(name);
    if (row) row.classList.toggle('sls-wizard-hidden', !visible);
  }

  function fieldsetTitle(fs) {
    const title = qs('h2, caption, .fieldset-heading', fs);
    return title ? title.textContent.trim() : '';
  }

  function findFieldset(titlePart) {
    const needle = normalize(titlePart);
    return qsa('fieldset.module, .module, .inline-group').find((fs) => normalize(fieldsetTitle(fs)).includes(needle));
  }

  function showFieldset(titlePart, visible) {
    const fs = findFieldset(titlePart);
    if (fs) fs.classList.toggle('sls-wizard-hidden', !visible);
  }

  function hasAnyValue(names) {
    return names.some((name) => {
      const el = id(name);
      if (!el) return false;
      if (el.type === 'checkbox') return el.checked;
      return String(el.value || '').trim() !== '';
    });
  }

  function markActive(field, value) {
    qsa('.sls-wizard-card[data-field="' + field + '"]').forEach((card) => {
      card.classList.toggle('active', card.dataset.value === value);
    });
  }

  function setSummary(text) {
    const el = qs('[data-sls-wizard-summary]');
    if (el) el.textContent = text || '—';
  }

  function card(option) {
    const button = doc.createElement('button');
    button.type = 'button';
    button.className = 'sls-wizard-card';
    button.dataset.field = option.field;
    button.dataset.value = option.value;
    button.innerHTML =
      '<span class="sls-wizard-card-icon">' + (option.icon || '•') + '</span>' +
      '<span class="sls-wizard-card-content">' +
        '<span class="sls-wizard-card-title">' + (option.label || '') + '</span>' +
        '<span class="sls-wizard-card-text">' + (option.text || '') + '</span>' +
      '</span>';
    button.addEventListener('click', () => {
      setValue(option.field, option.value);
      markActive(option.field, option.value);
      const firstTarget = id(option.scrollTo || option.field);
      if (firstTarget) {
        setTimeout(() => firstTarget.scrollIntoView({ behavior: 'smooth', block: 'center' }), 80);
      }
    });
    return button;
  }

  function step(stepConfig) {
    const section = doc.createElement('section');
    section.className = 'sls-wizard-step';

    const head = doc.createElement('div');
    head.className = 'sls-wizard-step-head';
    head.innerHTML = '<strong>' + stepConfig.title + '</strong><p>' + (stepConfig.text || '') + '</p>';

    const grid = doc.createElement('div');
    grid.className = 'sls-wizard-card-grid';
    (stepConfig.options || []).forEach((option) => grid.appendChild(card(option)));

    section.appendChild(head);
    section.appendChild(grid);
    return section;
  }

  function buildWizard(config) {
    const form = qs('#content-main form');
    if (!form || qs('.sls-wizard')) return;

    const wizard = doc.createElement('div');
    wizard.className = 'sls-wizard';
    wizard.innerHTML =
      '<div class="sls-wizard-hero">' +
        '<div class="sls-wizard-icon">' + (config.icon || '🧭') + '</div>' +
        '<div>' +
          '<div class="sls-wizard-kicker">' + (config.kicker || 'SLS Wizard') + '</div>' +
          '<h2 class="sls-wizard-title">' + (config.title || 'Майстер SLS') + '</h2>' +
          '<div class="sls-wizard-subtitle">' + (config.subtitle || 'Оберіть сценарій — SLS покаже лише потрібні поля.') + '</div>' +
        '</div>' +
      '</div>';

    const body = doc.createElement('div');
    body.className = 'sls-wizard-body';

    const progress = doc.createElement('div');
    progress.className = 'sls-wizard-progress';
    (config.steps || []).forEach((s, i) => {
      const item = doc.createElement('div');
      item.className = 'sls-wizard-progress-item';
      item.innerHTML = '<span>' + (i + 1) + '</span>' + s.title;
      progress.appendChild(item);
    });
    body.appendChild(progress);

    (config.steps || []).forEach((s) => body.appendChild(step(s)));

    const summary = doc.createElement('div');
    summary.className = 'sls-wizard-summary';
    summary.innerHTML = '<strong>Поточний сценарій:</strong> <span data-sls-wizard-summary>—</span>';
    body.appendChild(summary);

    wizard.appendChild(body);
    form.insertBefore(wizard, form.firstElementChild);
  }

  function updateClient() {
    const type = getValue('client_type') || 'person';
    const isPerson = type === 'person';
    const isFop = type === 'fop';
    const isCompany = type === 'company';

    showFieldset('Відомості про ФОП', isFop);
    showFieldset('Юридична особа', isCompany);
    showFieldset('Фізична особа', isPerson || isFop);
    showFieldset('Зареєстроване місце', isPerson || isFop);
    showFieldset('Фактичне місце', (isPerson || isFop) && getValue('same_address') !== '1');
    showFieldset('Додаткові відомості', isPerson || isFop);
    showFieldset('Банківські реквізити', true);

    ['last_name','first_name','middle_name','birth_date','tax_number','passport'].forEach((f) => showRow(f, isPerson || isFop));

    markActive('client_type', type);
    setSummary(labelOf('client_type'));
  }

  function initClient() {
    if (!id('client_type')) return;
    buildWizard({
      icon: '👥', kicker: 'Досьє клієнта', title: 'Майстер створення досьє',
      subtitle: 'Оберіть тип клієнта. SLS залишить на екрані лише потрібні блоки.',
      steps: [{ title: 'Кого додаємо?', text: 'Тип суб’єкта визначає структуру форми.', options: [
        { field:'client_type', value:'person', icon:'👤', label:'Фізична особа', text:'ПІБ, РНОКПП, паспорт, адреса, контакти.' },
        { field:'client_type', value:'fop', icon:'🧾', label:'ФОП', text:'Фізична особа та реєстраційні дані підприємця.' },
        { field:'client_type', value:'company', icon:'🏢', label:'Юридична особа', text:'Назва, ЄДРПОУ, адреса, керівник або представник.' },
      ]}],
    });
    ['client_type','same_address'].forEach((f) => { const el = id(f); if (el) el.addEventListener('change', updateClient); });
    updateClient();
  }

  function updateIntake() {
    const intakeType = getValue('intake_type') || 'consultation';
    const clientType = getValue('client_type') || 'person';
    const company = clientType === 'company';
    const fop = clientType === 'fop';

    showFieldset('Відомості про ФОП', fop);
    showFieldset('Юридична особа', company);
    ['last_name','first_name','middle_name'].forEach((f) => showRow(f, !company));
    showRow('requires_document_review', intakeType === 'consultation');
    showRow('consultation_number', intakeType === 'consultation');
    showRow('consultation_year', intakeType === 'consultation');
    showRow('consultation_client_number', intakeType === 'consultation');
    showRow('service_number', intakeType === 'single_service');
    showRow('service_year', intakeType === 'single_service');
    showRow('service_client_number', intakeType === 'single_service');

    markActive('intake_type', intakeType);
    markActive('client_type', clientType);
    setSummary((labelOf('intake_type') || 'Звернення') + ' · ' + (labelOf('client_type') || 'Особа'));
  }

  function initIntake() {
    if (!id('intake_type')) return;
    buildWizard({
      icon: '📥', kicker: 'Звернення', title: 'Майстер звернення',
      subtitle: 'Оберіть практичний сценарій звернення і тип особи. Далі SLS покаже лише релевантні блоки.',
      steps: [
        { title:'Що потрібно клієнту?', text:'Оберіть сценарій першої дії.', options:[
          { field:'intake_type', value:'consultation', icon:'💬', label:'Консультація', text:'Усна або письмова консультація, у тому числі з вивченням документів.' },
          { field:'intake_type', value:'single_service', icon:'📋', label:'Разова послуга', text:'Адвокатський запит, заява, позов або інший окремий документ.' },
          { field:'intake_type', value:'court_case', icon:'⚖', label:'Судова справа', text:'Коли звернення одразу переходить у судову справу.' },
        ]},
        { title:'Хто звернувся?', text:'Тип особи визначає поля для заповнення.', options:[
          { field:'client_type', value:'person', icon:'👤', label:'Фізична особа', text:'ПІБ і контактні дані.' },
          { field:'client_type', value:'fop', icon:'🧾', label:'ФОП', text:'Фізична особа-підприємець.' },
          { field:'client_type', value:'company', icon:'🏢', label:'Юридична особа', text:'Компанія, організація або установа.' },
        ]},
      ],
    });
    ['intake_type','client_type'].forEach((f) => { const el = id(f); if (el) el.addEventListener('change', updateIntake); });
    updateIntake();
  }

  function updateCase() {
    const caseType = getValue('case_type') || 'contract';
    const category = getValue('category') || 'civil';
    const stage = getValue('stage') || 'first_instance';
    const claimRelevant = ['civil','administrative','commercial'].includes(category);
    const courtFeeRelevant = ['civil','administrative','commercial','administrative_offense'].includes(category);
    const showAppeal = stage === 'appeal' || stage === 'cassation' || hasAnyValue(['appeal_court_name','appeal_judge_name','appeal_filed_date','appeal_open_date','appeal_review_date','appeal_result']);
    const showCassation = stage === 'cassation' || hasAnyValue(['cassation_court_name','cassation_judge_name','cassation_filed_date','cassation_open_date','cassation_review_date','cassation_result']);

    showRow('contract', caseType === 'contract');
    showRow('intake', caseType === 'service');
    showFieldset('Характер позову', claimRelevant);
    showFieldset('Судовий збір', courtFeeRelevant);
    showFieldset('Апеляційне провадження', showAppeal);
    showFieldset('Касаційне провадження', showCassation);

    markActive('case_type', caseType);
    markActive('category', category);
    setSummary((labelOf('case_type') || 'Судова справа') + ' · ' + (labelOf('category') || 'Категорія'));
  }

  function initCase() {
    if (!id('case_type')) return;
    buildWizard({
      icon: '⚖', kicker: 'Судова справа', title: 'Майстер судової справи',
      subtitle: 'Оберіть основу справи та категорію. SLS приховає зайві процесуальні блоки.',
      steps: [
        { title:'Підстава справи', text:'Справа ведеться за договором чи в межах разової послуги?', options:[
          { field:'case_type', value:'contract', icon:'📄', label:'За договором', text:'Повноцінне ведення справи в межах досьє і договору.' },
          { field:'case_type', value:'service', icon:'📋', label:'За разовою послугою', text:'Судова справа в межах окремої послуги.' },
        ]},
        { title:'Категорія', text:'Від категорії залежить склад полів і результатів.', options:[
          { field:'category', value:'civil', icon:'⚖', label:'Цивільна', text:'Позов, заява, наказне провадження.' },
          { field:'category', value:'administrative', icon:'🏛', label:'Адміністративна', text:'Спори з органами влади.' },
          { field:'category', value:'commercial', icon:'🏢', label:'Господарська', text:'Господарські спори.' },
          { field:'category', value:'criminal', icon:'🛡', label:'Кримінальна', text:'Кримінальне провадження.' },
          { field:'category', value:'administrative_offense', icon:'🚔', label:'КУпАП', text:'Адміністративне правопорушення.' },
        ]},
      ],
    });
    ['case_type','category','stage'].forEach((f) => { const el = id(f); if (el) el.addEventListener('change', updateCase); });
    updateCase();
  }

  function updateLegalService() {
    const type = getValue('service_type') || '';
    markActive('service_type', type);
    setSummary(labelOf('service_type') || 'Разова послуга');
  }

  function initLegalService() {
    if (!id('service_type')) return;
    buildWizard({
      icon: '📋', kicker: 'Разова послуга', title: 'Майстер разової послуги',
      subtitle: 'Оберіть тип окремої дії. Це підготує основу для майбутнього Document Builder.',
      steps: [{ title:'Тип послуги', text:'Яку юридичну дію потрібно виконати?', options:[
        { field:'service_type', value:'lawyer_request', icon:'✉️', label:'Адвокатський запит', text:'Запит у межах договору або окремої послуги.' },
        { field:'service_type', value:'application', icon:'📄', label:'Заява', text:'Процесуальна або позасудова заява.' },
        { field:'service_type', value:'claim', icon:'⚖', label:'Позов', text:'Позовна заява або пакет документів до суду.' },
        { field:'service_type', value:'other', icon:'🧩', label:'Інше', text:'Інший документ або юридична дія.' },
      ]}],
    });
    const el = id('service_type'); if (el) el.addEventListener('change', updateLegalService);
    updateLegalService();
  }

  function init() {
    if (!isAdminForm()) return;
    if (pathHas('/admin/clients/client/')) initClient();
    if (pathHas('/admin/intakes/intake/')) initIntake();
    if (pathHas('/admin/cases/case/')) initCase();
    if (pathHas('/admin/legal_services/legalservice/')) initLegalService();
  }

  if (doc.readyState === 'loading') doc.addEventListener('DOMContentLoaded', init);
  else init();
})();
