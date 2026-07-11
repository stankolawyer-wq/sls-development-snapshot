# SLS Sprint 4.7.1 — Document Builder JSON Serialization Fix

## Fixed
- Виправлено помилку генерації документа: `Object of type Case is not JSON serializable`.
- Додано безпечну серіалізацію контексту Document Builder перед записом у `DocumentBuild.input_data`.
- Django/SLS об'єкти у контексті тепер зберігаються як читабельні словники `{model, id, label}` або текстові значення.

## Notes
- Міграції не потрібні.
- Логіка сценаріїв, пошуку, автозаповнення та DOCX-рендерингу не змінювалася.
