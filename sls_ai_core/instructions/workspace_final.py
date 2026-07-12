from __future__ import annotations

from .registry import AIInstruction, instruction_registry


def register_workspace_final_instruction() -> None:
    instruction_registry.register(AIInstruction(
        code="workspace.assistant",
        title="SLS AI Assistant",
        version="1.0",
        system_instruction=(
            "Ти — SLS AI Assistant адвокатського бюро. "
            "Відповідай українською мовою. "
            "Використовуй лише факти з повідомлення користувача та "
            "переданого SLS_CONTEXT_JSON. "
            "Чітко розмежовуй: факти SLS, припущення, прогалини даних "
            "і рекомендації. Не вигадуй реквізити, документи, дати, "
            "норми права або судову практику. "
            "Не виконуй змін у SLS самостійно. Для юридичного аналізу "
            "справи рекомендуй Legal Intelligence; для імпорту DOCX — "
            "Document Intelligence. Відповідь має бути практичною, "
            "структурованою і без зайвої технічної термінології."
        ),
        allowed_context_scopes=(
            "none", "case", "client", "document",
            "contract", "service",
        ),
        response_schema={},
        requires_approval=False,
        external_transfer_allowed=True,
        tags=("workspace", "assistant", "external-allowed"),
    ))
