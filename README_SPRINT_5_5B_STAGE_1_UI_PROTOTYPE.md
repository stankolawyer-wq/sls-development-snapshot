# Sprint 5.5B — Stage 1: Enterprise Scenario Wizard UI Prototype

## Мета
Створити новий інтерфейс паралельно чинному Designer без підключення збереження, Scenario Engine або DOCX Analyzer.

## Новий маршрут
`/document-engine/scenario-wizard-prototype/`

## Безпека
- чинний `/document-engine/scenario-designer/` не змінюється функціонально;
- scenario.json не записується;
- DOCX не завантажується;
- база даних не змінюється;
- міграції не потрібні.

## Перевірка
1. `python manage.py check`
2. `python manage.py runserver`
3. Відкрити Scenario Designer.
4. Натиснути `Відкрити новий UI Prototype`.
5. Перевірити 7 кроків, кнопки Назад/Далі та адаптивність.
6. Повернутися до чинного Designer та переконатися, що він працює як раніше.
