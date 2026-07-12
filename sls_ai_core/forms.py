from django import forms


class AIWorkspacePromptForm(forms.Form):
    prompt = forms.CharField(
        label="Запит",
        max_length=12000,
        widget=forms.Textarea(attrs={
            "rows": 5,
            "placeholder": "Напишіть тестовий запит до SLS AI Core…",
        }),
    )
    context_scope = forms.ChoiceField(
        label="Контекст",
        choices=[
            ("none", "Без контексту"),
            ("case", "Судова справа"),
            ("client", "Клієнт"),
            ("document", "Документ"),
        ],
        required=False,
    )
    context_object_id = forms.CharField(
        label="ID об’єкта",
        max_length=80,
        required=False,
    )
