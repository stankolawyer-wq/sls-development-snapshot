from django.core.management.base import BaseCommand

from sls_ai_core.models import AIKnowledgeChunk


class Command(BaseCommand):
    help = "Seed safe internal SLS AI knowledge instructions."

    def handle(self, *args, **options):
        items = [
            {
                "title": "Правило розмежування фактів і висновків",
                "source_type": "internal",
                "source_reference": "SLS internal policy",
                "content": (
                    "Фактами є лише дані SLS або текст наданого документа. "
                    "AI-висновок повинен бути прямо позначений як висновок. "
                    "Відсутні факти не можна вигадувати."
                ),
            },
            {
                "title": "Правило контрольованих дій",
                "source_type": "internal",
                "source_reference": "SLS approval policy",
                "content": (
                    "Створення задач, подій, документів або зміна даних SLS "
                    "виконується лише після явного підтвердження користувача."
                ),
            },
        ]
        for item in items:
            AIKnowledgeChunk.objects.update_or_create(
                title=item["title"],
                defaults=item,
            )
        self.stdout.write(self.style.SUCCESS("[OK] SLS AI knowledge seeded."))
