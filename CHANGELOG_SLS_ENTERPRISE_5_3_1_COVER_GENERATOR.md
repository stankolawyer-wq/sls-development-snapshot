# CHANGELOG — SLS Enterprise 5.3.1 Cover Generator + Participants

## Added

- Додано модель `CaseParticipant` для інших учасників судової справи.
- Додано inline-редагування учасників у картці судової справи.
- Додано кнопку `🗂 Обкладинка` у картці судової справи.
- Додано генератор DOCX-обкладинки судової справи у форматі A4.
- Додано таблицю інших учасників справи на обкладинці.
- Додано дорожню карту судової справи на обкладинці.
- Додано блок першої інстанції, апеляції, касації, статусу та завершення справи.
- Додано QR-блок для майбутнього переходу до Client 360 / картки справи.

## Changed

- Розширено `CaseAdmin`: додано `CaseParticipantInline` та новий admin URL `generate-cover`.
- Розширено `document_generation.services`: додано `generate_case_cover()`.
- Розширено `search_fields` судової справи полями учасників.

## Database

- Додано міграцію `cases/migrations/0018_caseparticipant.py`.
- Потрібно виконати `python manage.py migrate`.
