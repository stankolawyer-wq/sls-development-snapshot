SLS – Stanko Legal System | Stage 3 RC

Файли для заміни:

cases/models.py
cases/admin.py
contracts/models.py
contracts/admin.py
payments/models.py
payments/admin.py
clients/models.py
clients/admin.py
intakes/models.py
intakes/admin.py
calendar_events/models.py
calendar_events/admin.py
dashboard/views.py
templates/dashboard/home.html
document_generation/services.py

Після заміни виконати:

python manage.py makemigrations
python manage.py migrate
python manage.py runserver

Що змінено:
- Stanko CRM перейменовано на SLS – Stanko Legal System у Dashboard.
- Договір більше не є фінансовою сутністю: сума договору прибрана.
- Фінанси рахуються через Payments.
- Судовий збір винесений окремо в судову справу і не входить у доходи бюро.
- У досьє підсумки рахуються з оплат без судового збору.
- У договорі підсумки рахуються з пов’язаних судових справ.
- У справі підсумки рахуються з платежів конкретної справи.
- У досьє додані кнопки відкриття судової справи та папки справи.
- Результати справ розширені для цивільних, адміністративних, господарських, кримінальних та КУпАП.
- Результати апеляції/касації розширені.
- Dashboard виправлено для правильного відображення номера справи/досьє/послуги.
- Події календаря отримали допоміжні методи для правильного відображення суду та сторони.
- У зверненнях/консультаціях/послугах додано ручне відображення року реєстру.

Увага:
- Після міграції поле amount у Contract буде видалене.
- Фінансові суми потрібно вести через Payments.
