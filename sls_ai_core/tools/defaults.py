from .registry import AITool, tool_registry


def _preview_context(payload):
    return {
        "ok": True,
        "mode": "preview",
        "context": payload.get("context") or {},
        "message": "Контекст підготовлено без зміни даних SLS.",
    }


tool_registry.register(AITool(
    code="foundation.preview_context",
    title="Переглянути AI-контекст",
    description="Показує структурований контекст без зовнішньої передачі даних.",
    execute=_preview_context,
    requires_approval=False,
    read_only=True,
))


from sls_ai_core.legal_intelligence.actions import (
    execute_create_task,
    preview_create_task,
)

tool_registry.register(AITool(
    code="legal.create_task_proposal",
    title="Створити задачу",
    description="Створює задачу SLS лише після підтвердження користувача.",
    execute=execute_create_task,
    requires_approval=True,
    read_only=False,
))
