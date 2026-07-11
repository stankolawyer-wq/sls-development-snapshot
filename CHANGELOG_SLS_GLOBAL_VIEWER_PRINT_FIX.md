# SLS Global Document Viewer — Preview/Print Fix

## Що виправлено
- Додано/оновлено глобальний додаток `sls_document_viewer`.
- PDF-відповідь тепер віддається як `inline`, а не як вкладення.
- Для PDF встановлено `X-Frame-Options: SAMEORIGIN`, щоб Chrome/Edge могли показувати PDF у Viewer та на сторінці друку.
- Додано глобальний маршрут `/sls-viewer/`.
- `sls_document_studio` тепер використовує глобальний Viewer для preview / print / download.
- Сторінка друку більше не залежить від окремих локальних генераторів документів.

## Важливо
Для точного PDF-preview потрібен LibreOffice або Microsoft Word + pywin32. Якщо LibreOffice встановлений у типовий шлях, SLS знайде його автоматично.
