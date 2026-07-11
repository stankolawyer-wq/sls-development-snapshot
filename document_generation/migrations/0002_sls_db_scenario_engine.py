# Generated for SLS Document Builder Scenario Engine

from django.db import migrations, models
import django.db.models.deletion
from django.conf import settings


def seed_scenarios(apps, schema_editor):
    DocumentScenario = apps.get_model("document_generation", "DocumentScenario")
    scenarios = [
        {
            "code": "claim-divorce",
            "name": "Позовна заява про розірвання шлюбу",
            "document_type": "claim",
            "subject": "про розірвання шлюбу",
            "source_type": "case",
            "description": "Сценарій запитує сторони, реквізити шлюбу, дітей, обставини, докази, судовий збір і додатки.",
            "field_schema": [{'default_from': 'court_name', 'key': 'court_name', 'label': 'Найменування суду', 'required': True, 'type': 'text'},
 {'default': '', 'key': 'court_address', 'label': 'Адреса суду', 'type': 'text'},
 {'default_from': 'plaintiff_full_name', 'key': 'plaintiff_full_name', 'label': 'Позивач: ПІБ', 'required': True, 'type': 'text'},
 {'default_from': 'plaintiff_birth_date', 'key': 'plaintiff_birth_date', 'label': 'Позивач: дата народження', 'type': 'text'},
 {'default_from': 'plaintiff_address', 'key': 'plaintiff_address', 'label': 'Позивач: зареєстроване місце проживання', 'rows': 2, 'type': 'textarea'},
 {'default_from': 'plaintiff_identifier', 'key': 'plaintiff_identifier', 'label': 'Позивач: РНОКПП', 'type': 'text'},
 {'default_from': 'plaintiff_phone', 'key': 'plaintiff_phone', 'label': 'Позивач: телефон', 'type': 'text'},
 {'default': 'відсутня', 'default_from': 'plaintiff_email', 'key': 'plaintiff_email', 'label': 'Позивач: email', 'type': 'text'},
 {'default': 'не має зареєстрованого Електронного кабінету в підсистемі Електронний суд ЄСІТС',
  'key': 'plaintiff_ecourt',
  'label': 'Позивач: електронний кабінет',
  'type': 'text'},
 {'default_from': 'defendant_full_name', 'key': 'defendant_full_name', 'label': 'Відповідач: ПІБ', 'required': True, 'type': 'text'},
 {'default_from': 'defendant_birth_date', 'key': 'defendant_birth_date', 'label': 'Відповідач: дата народження', 'type': 'text'},
 {'default_from': 'defendant_address', 'key': 'defendant_address', 'label': 'Відповідач: зареєстроване місце проживання', 'rows': 2, 'type': 'textarea'},
 {'default_from': 'defendant_identifier', 'key': 'defendant_identifier', 'label': 'Відповідач: РНОКПП', 'type': 'text'},
 {'default_from': 'defendant_phone', 'key': 'defendant_phone', 'label': 'Відповідач: телефон', 'type': 'text'},
 {'default': 'відсутня', 'default_from': 'defendant_email', 'key': 'defendant_email', 'label': 'Відповідач: email', 'type': 'text'},
 {'default': 'не має зареєстрованого Електронного кабінету в підсистемі Електронний суд ЄСІТС',
  'key': 'defendant_ecourt',
  'label': 'Відповідач: електронний кабінет',
  'type': 'text'},
 {'key': 'marriage_date_text', 'label': 'Дата реєстрації шлюбу', 'required': True, 'type': 'text'},
 {'key': 'marriage_place', 'label': 'Місце реєстрації шлюбу', 'required': True, 'type': 'text'},
 {'key': 'marriage_record_number', 'label': 'Актовий запис №', 'type': 'text'},
 {'key': 'marriage_certificate', 'label': 'Свідоцтво про шлюб: серія, номер, дата видачі, ким видано', 'rows': 3, 'type': 'textarea'},
 {'key': 'children_list', 'label': 'Діти (кожна дитина з нового рядка: ПІБ, дата народження, реквізити свідоцтва)', 'rows': 4, 'type': 'textarea'},
 {'default': 'Підставою для розірвання шлюбу є ті обставини, що у сторін відсутні спільні інтереси, наявні різні погляди на життя, відсутнє взаєморозуміння. '
             'Сторони втратили почуття любові та поваги один до одного, спільного господарства не ведуть. Подальше спільне життя і збереження шлюбу неможливе.',
  'key': 'circumstances_text',
  'label': 'Виклад обставин',
  'rows': 6,
  'type': 'textarea'},
 {'key': 'surname_after_divorce', 'label': 'Прізвище після розірвання шлюбу', 'type': 'text'},
 {'key': 'maiden_surname', 'label': 'Дошлюбне прізвище (якщо актуально)', 'type': 'text'},
 {'default': '1211,20 грн.', 'key': 'court_fee_amount', 'label': 'Судовий збір', 'type': 'text'},
 {'key': 'court_fee_receipt', 'label': 'Квитанція про сплату судового збору', 'type': 'text'},
 {'key': 'evidence_list', 'label': 'Докази (кожний з нового рядка)', 'rows': 5, 'type': 'textarea'},
 {'key': 'attachments_list', 'label': 'Додатки (кожний з нового рядка)', 'rows': 6, 'type': 'textarea'},
 {'default_from': 'today_text', 'key': 'document_date_text', 'label': 'Дата документа', 'type': 'text'}],
            "preview_template": '\n<div class="doc-right">\n<p><strong>Найменування суду, до якого подається заява:</strong><br>{{ court_name }}<br>{% if court_address %}що знаходиться за адресою:<br>{{ court_address }}{% endif %}</p>\n<p><strong>Позивач:</strong><br>{{ plaintiff_full_name }}<br>{{ plaintiff_birth_date }}<br>зареєстроване місце проживання:<br>{{ plaintiff_address|linebreaksbr }}<br>Реєстраційний номер облікової картки платника податків {{ plaintiff_identifier }}<br>Номер засобу зв’язку: {{ plaintiff_phone }}<br>Адреса електронної пошти: {{ plaintiff_email|default:"відсутня" }}<br>Електронний кабінет: {{ plaintiff_ecourt }}</p>\n<p><strong>Відповідач:</strong><br>{{ defendant_full_name }}<br>{{ defendant_birth_date }}<br>зареєстроване місце проживання:<br>{{ defendant_address|linebreaksbr }}<br>Реєстраційний номер облікової картки платника податків {{ defendant_identifier }}<br>Номер засобу зв’язку: {{ defendant_phone }}<br>Адреса електронної пошти: {{ defendant_email|default:"відсутня" }}<br>Електронний кабінет: {{ defendant_ecourt }}</p>\n<p><strong>Ціна позову:</strong> позов немайнового характеру, ціна позову відсутня</p>\n</div>\n<h1>Позовна заява<br><span style="text-transform:none">про розірвання шлюбу</span></h1>\n<h2>1. Щодо підсудності</h2>\n<p>Предметом даного позову є розірвання шлюбу, отже даний позов виник з сімейних правовідносин.</p>\n<p>Зареєстроване у встановленому законом порядку місце проживання відповідача знаходиться за адресою: {{ defendant_address|linebreaksbr }}.</p>\n<p>З огляду на вищевказане, дана заява подається на розгляд до {{ court_name }}, оскільки належить до предметної, суб’єктної, інстанційної та територіальної юрисдикції вказаного місцевого загального суду.</p>\n<h2>2. Виклад обставин, якими позивач обґрунтовує свої вимоги</h2>\n<p>{{ marriage_date_text }} позивач з відповідачем зареєстрували шлюб{% if marriage_place %} у {{ marriage_place }}{% endif %}{% if marriage_record_number %}, про що зроблено актовий запис № {{ marriage_record_number }}{% endif %}{% if marriage_certificate %}, що стверджується {{ marriage_certificate }}{% endif %}.</p>\n{% if children_list_items %}<p>Від даного шлюбу сторони мають дітей:</p><ol>{% for child in children_list_items %}<li>{{ child }}</li>{% endfor %}</ol>{% endif %}\n<p>{{ circumstances_text|linebreaksbr }}</p>\n<p>Таким чином, сім’я фактично перестала існувати, а шлюб зареєстрований між сторонами має лише формальний характер.</p>\n<p>Відповідно до частини 2 статті 112 СК України суд постановляє рішення про розірвання шлюбу, якщо буде встановлено, що подальше спільне життя подружжя і збереження шлюбу суперечило б інтересам одного з них, інтересам їхніх дітей, що мають істотне значення.</p>\n{% if surname_after_divorce %}<p>Після розірвання шлюбу позивач має намір надалі іменуватись під прізвищем «{{ surname_after_divorce }}»{% if maiden_surname %}, і не відновлювати своє дошлюбне прізвище «{{ maiden_surname }}»{% endif %}.</p>{% endif %}\n<h2>3. Зазначення доказів</h2>\n{% if evidence_list_items %}<ol>{% for item in evidence_list_items %}<li>{{ item }}</li>{% endfor %}</ol>{% else %}<p>Письмові докази будуть додані до позовної заяви.</p>{% endif %}\n<h2>4. Судові витрати</h2>\n<p>За подання до суду даної позовної заяви позивач сплачує судовий збір у розмірі {{ court_fee_amount }}{% if court_fee_receipt %}, що підтверджується {{ court_fee_receipt }}{% endif %}.</p>\n<h2>ПРОШУ СУД:</h2>\n<p>Розірвати шлюб між {{ plaintiff_full_name }} та {{ defendant_full_name }}, який зареєстрований {{ marriage_date_text }}{% if marriage_place %} у {{ marriage_place }}{% endif %}{% if marriage_record_number %}, актовий запис № {{ marriage_record_number }}{% endif %}.</p>\n<h2>Додатки:</h2>\n{% if attachments_list_items %}<ol>{% for item in attachments_list_items %}<li>{{ item }}</li>{% endfor %}</ol>{% else %}<p>Додатки формуються відповідно до документів справи.</p>{% endif %}\n<p style="margin-top:36px">З повагою</p>\n<p>{{ document_date_text }} __________________ позивач {{ plaintiff_full_name }}</p>\n',
            "output_title_template": "Позовна заява про розірвання шлюбу { plaintiff_full_name }",
        },
        {
            "code": "advocate-request-universal",
            "name": "Адвокатський запит",
            "document_type": "advocate_request",
            "subject": "універсальний",
            "source_type": "case",
            "description": "Сценарій запитує адресата, вихідний номер, клієнтів/договори, обставини та перелік запитуваної інформації.",
            "field_schema": [{'default_from': 'today_text', 'key': 'request_date_text', 'label': 'Дата адвокатського запиту', 'required': True, 'type': 'text'},
 {'default': '', 'key': 'outgoing_number', 'label': 'Вихідний номер', 'required': True, 'type': 'text'},
 {'key': 'recipient_name', 'label': 'Кому адресується запит', 'required': True, 'rows': 2, 'type': 'textarea'},
 {'key': 'recipient_address', 'label': 'Адреса адресата', 'rows': 2, 'type': 'textarea'},
 {'key': 'recipient_emails', 'label': 'Електронна адреса адресата (кожна з нового рядка)', 'rows': 2, 'type': 'textarea'},
 {'help': 'Наприклад: з Іваненко Іваном Івановичем договору № 0001 від 01.01.2026 року',
  'key': 'clients_contracts_text',
  'label': 'Клієнт/клієнти і договори',
  'rows': 4,
  'type': 'textarea'},
 {'default': 'здійснюються заходи з представництва та захисту прав, свобод та законних інтересів Клієнта',
  'key': 'representation_text',
  'label': 'Суть представництва',
  'rows': 3,
  'type': 'textarea'},
 {'default_from': 'case_subject', 'key': 'case_context_text', 'label': 'Контекст справи / провадження', 'rows': 5, 'type': 'textarea'},
 {'key': 'circumstances_text', 'label': 'Виклад обставин для запиту', 'rows': 5, 'type': 'textarea'},
 {'key': 'request_items', 'label': 'Що має бути надано за адвокатським запитом (кожний пункт з нового рядка)', 'required': True, 'rows': 7, 'type': 'textarea'},
 {'default': '80300, Львівська область, місто Жовква, площа Вічева, буд. 15, кв.2; Одержувач: Адвокатське бюро Юрія Станька',
  'key': 'response_post_address',
  'label': 'Адреса для відповіді поштою',
  'rows': 2,
  'type': 'textarea'},
 {'default': 'yurastanko@ukr.net або stankolawyer@gmail.com', 'key': 'response_email', 'label': 'Email для відповіді', 'type': 'text'},
 {'default': 'Оригінал ордеру на надання правової допомоги', 'key': 'order_info', 'label': 'Додаток: ордер', 'type': 'text'},
 {'default': 'Належним чином посвідчена копія свідоцтва про право на заняття адвокатською діяльністю № 000752 видана 05.10.2017 року Радою адвокатів '
             'Львівської області',
  'key': 'certificate_info',
  'label': 'Додаток: свідоцтво адвоката',
  'type': 'text'}],
            "preview_template": '\n<p style="text-align:center"><strong>{{ bureau_name }}</strong><br>LAW FIRM OF YURIY STANKO</p>\n<p style="text-align:center">{{ bureau_address }}; код за ЄДРПОУ {{ bureau_edrpou }}<br>Номер засобу зв’язку: {{ bureau_phone }}<br>Адреси електронної пошти: {{ bureau_email_1 }}; {{ bureau_email_2 }}</p>\n<p>{{ request_date_text }} Вих. № {{ outgoing_number }}</p>\n<div class="doc-right"><p>{{ recipient_name|linebreaksbr }}<br>{% if recipient_address %}адреса місцезнаходження:<br>{{ recipient_address|linebreaksbr }}{% endif %}<br>{% if recipient_emails_items %}Адреса електронної пошти:<br>{% for email in recipient_emails_items %}{{ email }}<br>{% endfor %}{% endif %}</p></div>\n<h1>Адвокатський запит</h1>\n<p style="text-align:center">(в порядку статей 20, 24 Закону України «Про адвокатуру та адвокатську діяльність»)</p>\n<p>На виконання укладеного {% if clients_contracts_text %}{{ clients_contracts_text|linebreaksbr }}{% else %}з Клієнтом договору про надання правової допомоги{% endif %}, мною, адвокатом {{ lawyer_full_name }}, {{ representation_text }}.</p>\n{% if case_context_text %}<p>Встановлено, що {{ case_context_text|linebreaksbr }}</p>{% endif %}\n{% if circumstances_text %}<p>{{ circumstances_text|linebreaksbr }}</p>{% endif %}\n<p>З огляду на вищенаведене, керуючись статтями 20, 24 Закону України «Про адвокатуру та адвокатську діяльність» від 05.07.2012 року № 5076-VI, Прошу Вас:</p>\n{% if request_items_items %}<ol>{% for item in request_items_items %}<li>{{ item }}</li>{% endfor %}</ol>{% endif %}\n<p>Запитувану інформацію та копії документів прошу надіслати рекомендованою кореспонденцією за адресою: {{ response_post_address|linebreaksbr }}.</p>\n<p>Також, запитувану інформацію прошу надіслати за адресами електронної пошти: {{ response_email }}.</p>\n<p>У відповідності до статті 24 Закону України «Про адвокатуру та адвокатську діяльність» інформацію та запитувані документи у даному адвокатському запиті прошу надати не пізніше 5 (п’яти) робочих днів з дня отримання запиту.</p>\n<p>Поряд із цим, додатково повідомляю, відмова в наданні інформації на адвокатський запит, несвоєчасне або неповне надання інформації, надання інформації, що не відповідає дійсності, тягнуть за собою адміністративну відповідальність, передбачену статтею 212-3 КУпАП.</p>\n<h2>ДОДАТКИ:</h2>\n<ol><li>{{ order_info }}</li><li>{{ certificate_info }}</li></ol>\n<p style="margin-top:36px">З повагою</p>\n<p>Керуючий бюро - Адвокат __________________ Юрій СТАНЬКО</p>\n',
            "output_title_template": "Адвокатський запит { outgoing_number }",
        },
    ]
    for data in scenarios:
        DocumentScenario.objects.update_or_create(code=data["code"], defaults=data)


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("document_generation", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="DocumentScenario",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=255, verbose_name="Назва сценарію")),
                ("code", models.SlugField(max_length=140, unique=True, verbose_name="Код сценарію")),
                ("document_type", models.CharField(choices=[("claim", "Позовна заява"), ("advocate_request", "Адвокатський запит"), ("response", "Відзив"), ("application", "Заява / клопотання"), ("appeal", "Апеляційна скарга"), ("cassation", "Касаційна скарга"), ("other", "Інший документ")], default="claim", max_length=40, verbose_name="Тип документа")),
                ("subject", models.CharField(blank=True, max_length=255, verbose_name="Предмет / підвид документа")),
                ("source_type", models.CharField(choices=[("case", "Судова справа"), ("service", "Разова послуга"), ("client", "Досьє клієнта"), ("contract", "Договір"), ("intake", "Звернення / консультація"), ("universal", "Універсальний шаблон")], default="case", max_length=30, verbose_name="Базове джерело даних")),
                ("description", models.TextField(blank=True, verbose_name="Опис сценарію")),
                ("field_schema", models.JSONField(blank=True, default=list, verbose_name="Схема полів")),
                ("preview_template", models.TextField(blank=True, verbose_name="HTML-шаблон попереднього перегляду")),
                ("output_title_template", models.CharField(blank=True, max_length=255, verbose_name="Шаблон назви готового документа")),
                ("is_active", models.BooleanField(default=True, verbose_name="Активний")),
                ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="Створено")),
                ("updated_at", models.DateTimeField(auto_now=True, verbose_name="Оновлено")),
            ],
            options={"verbose_name": "SLS DB — сценарій документа", "verbose_name_plural": "SLS DB — сценарії документів", "ordering": ["document_type", "name"]},
        ),
        migrations.CreateModel(
            name="DocumentBuild",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("object_type", models.CharField(choices=[("case", "Судова справа"), ("service", "Разова послуга"), ("client", "Досьє клієнта"), ("contract", "Договір"), ("intake", "Звернення / консультація"), ("universal", "Універсальний шаблон")], max_length=30, verbose_name="Тип джерела")),
                ("object_id", models.PositiveIntegerField(blank=True, null=True, verbose_name="ID джерела")),
                ("object_label", models.CharField(blank=True, max_length=500, verbose_name="Джерело")),
                ("title", models.CharField(max_length=500, verbose_name="Назва документа")),
                ("input_data", models.JSONField(blank=True, default=dict, verbose_name="Дані анкети")),
                ("preview_html", models.TextField(blank=True, verbose_name="HTML попереднього перегляду")),
                ("output_path", models.CharField(blank=True, max_length=1200, verbose_name="Шлях до DOCX")),
                ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="Дата створення")),
                ("created_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to=settings.AUTH_USER_MODEL, verbose_name="Створив")),
                ("scenario", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="builds", to="document_generation.documentscenario", verbose_name="Сценарій")),
            ],
            options={"verbose_name": "SLS DB — згенерований документ", "verbose_name_plural": "SLS DB — журнал генерації", "ordering": ["-created_at"]},
        ),
        migrations.RunPython(seed_scenarios, migrations.RunPython.noop),
    ]
