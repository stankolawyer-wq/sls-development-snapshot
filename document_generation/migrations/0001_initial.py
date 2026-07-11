# Generated manually for SLS Sprint 4.2 Document Builder Core

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion
import document_generation.models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='DocumentTemplate',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=255, verbose_name='Назва шаблону')),
                ('code', models.SlugField(max_length=120, unique=True, verbose_name='Код шаблону')),
                ('object_type', models.CharField(choices=[('case', 'Судова справа'), ('service', 'Разова послуга'), ('client', 'Досьє клієнта'), ('contract', 'Договір'), ('intake', 'Звернення / консультація'), ('universal', 'Універсальний шаблон')], default='case', max_length=30, verbose_name="Тип об'єкта")),
                ('category', models.CharField(choices=[('procedural', 'Процесуальні документи'), ('applications', 'Заяви / клопотання'), ('letters', 'Листування / запити'), ('contracts', 'Договори'), ('internal', 'Внутрішні документи SLS'), ('other', 'Інше')], default='procedural', max_length=30, verbose_name='Категорія')),
                ('template_file', models.FileField(help_text='Шаблон має бути у форматі .docx і може містити змінні docxtpl, наприклад {{ client_full_name }}.', max_length=1000, storage=document_generation.models.document_template_storage, upload_to='docx/', verbose_name='DOCX-шаблон')),
                ('output_title_template', models.CharField(blank=True, help_text='Наприклад: Відзив {{ case_code }} {{ client_full_name }}. Якщо порожньо — використовується назва шаблону.', max_length=255, verbose_name='Шаблон назви готового документа')),
                ('description', models.TextField(blank=True, verbose_name='Опис / призначення')),
                ('variables_help', models.TextField(blank=True, help_text='Службове поле для фіксації змінних, які використовує цей шаблон.', verbose_name='Підказка щодо змінних')),
                ('is_active', models.BooleanField(default=True, verbose_name='Активний')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Створено')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='Оновлено')),
            ],
            options={
                'verbose_name': 'Шаблон документа',
                'verbose_name_plural': 'Document Builder — шаблони',
                'ordering': ['object_type', 'category', 'name'],
            },
        ),
        migrations.CreateModel(
            name='GeneratedDocument',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('object_type', models.CharField(choices=[('case', 'Судова справа'), ('service', 'Разова послуга'), ('client', 'Досьє клієнта'), ('contract', 'Договір'), ('intake', 'Звернення / консультація'), ('universal', 'Універсальний шаблон')], max_length=30, verbose_name="Тип об'єкта")),
                ('object_id', models.PositiveIntegerField(verbose_name="ID об'єкта")),
                ('object_label', models.CharField(blank=True, max_length=500, verbose_name="Об'єкт")),
                ('title', models.CharField(max_length=500, verbose_name='Назва документа')),
                ('output_path', models.CharField(max_length=1200, verbose_name='Шлях до файлу')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Дата створення')),
                ('note', models.TextField(blank=True, verbose_name='Примітка')),
                ('created_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to=settings.AUTH_USER_MODEL, verbose_name='Створив')),
                ('template', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='generated_documents', to='document_generation.documenttemplate', verbose_name='Шаблон')),
            ],
            options={
                'verbose_name': 'Згенерований документ',
                'verbose_name_plural': 'Document Builder — журнал генерації',
                'ordering': ['-created_at'],
            },
        ),
    ]
