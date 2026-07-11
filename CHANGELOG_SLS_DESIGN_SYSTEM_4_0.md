# CHANGELOG — SLS Design System 4.0

## Додано
- Єдину дизайн-систему SLS для Django Admin.
- Новий Wizard 4.0 для досьє, звернень, судових справ і разових послуг.
- Сучасні картки вибору сценарію.
- Кращу типографіку, контрастність і відступи.

## Змінено
- `templates/admin/base_site.html` підключає лише актуальний `sls-wizard.js`.
- `static/sls/css/sls-ui.css` очищено від старих Smart Forms/Wizard блоків і переписано як єдину систему.
- `static/sls/js/sls-wizard.js` переписано як стабільний progressive enhancement.

## Вимкнено
- Старий `sls-smart-forms.js` замінено на безпечну порожню заглушку.

## Не змінювалося
- Моделі.
- Міграції.
- Фінансова логіка.
- NumberingService / FolderService / PaymentService.
