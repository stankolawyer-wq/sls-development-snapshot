from .registry import AIInstruction, instruction_registry


instruction_registry.register(AIInstruction(
    code="foundation.echo",
    title="Перевірка AI Core",
    version="1.0",
    system_instruction=(
        "Підтвердь отримання запиту, коротко опиши обраний контекст і не роби "
        "жодних змін у SLS."
    ),
    allowed_context_scopes=("none", "case", "client", "document"),
    response_schema={
        "type": "object",
        "properties": {
            "status": {"type": "string"},
            "feature": {"type": "string"},
            "context_scope": {"type": "string"},
            "context_object_count": {"type": "integer"},
            "received_text": {"type": "string"},
            "next_stage": {"type": "string"},
        },
        "required": [
            "status", "feature", "context_scope",
            "context_object_count", "received_text", "next_stage",
        ],
        "additionalProperties": False,
    },
    external_transfer_allowed=False,
    tags=("foundation", "health"),
))

instruction_registry.register(AIInstruction(
    code="foundation.context_preview",
    title="Перегляд контексту",
    version="1.0",
    system_instruction=(
        "Опиши лише структуру переданого SLS-контексту. Не роби юридичних "
        "висновків та не пропонуй автоматичних дій."
    ),
    allowed_context_scopes=("case", "client", "document"),
    external_transfer_allowed=False,
    tags=("foundation", "context"),
))

from .workspace_final import register_workspace_final_instruction
register_workspace_final_instruction()