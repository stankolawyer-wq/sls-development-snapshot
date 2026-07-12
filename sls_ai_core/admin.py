from django.contrib import admin

from .models import (
    AIActionProposal,
    AIProviderProfile,
    AIRequest,
    AIWorkspaceMessage,
    AIWorkspaceSession,
)


@admin.register(AIProviderProfile)
class AIProviderProfileAdmin(admin.ModelAdmin):
    list_display = ("title", "code", "provider_type", "model_name", "enabled", "is_default", "updated_at")
    list_filter = ("provider_type", "enabled", "is_default")
    search_fields = ("title", "code", "model_name")


@admin.register(AIRequest)
class AIRequestAdmin(admin.ModelAdmin):
    list_display = ("created_at", "feature_code", "provider_code", "model_name", "status", "user", "usage_total_units")
    list_filter = ("status", "provider_code", "feature_code", "contains_personal_data")
    search_fields = ("id", "feature_code", "instruction_code", "input_hash", "error_message")
    readonly_fields = (
        "id", "created_at", "started_at", "completed_at",
        "input_hash", "input_payload", "output_payload",
    )
    date_hierarchy = "created_at"


@admin.register(AIActionProposal)
class AIActionProposalAdmin(admin.ModelAdmin):
    list_display = ("created_at", "title", "tool_code", "status", "approved_by")
    list_filter = ("status", "tool_code")
    search_fields = ("title", "description")


class AIWorkspaceMessageInline(admin.TabularInline):
    model = AIWorkspaceMessage
    extra = 0
    readonly_fields = ("role", "content", "created_at", "request")


@admin.register(AIWorkspaceSession)
class AIWorkspaceSessionAdmin(admin.ModelAdmin):
    list_display = ("updated_at", "title", "user", "context_scope", "is_archived")
    list_filter = ("context_scope", "is_archived")
    search_fields = ("title", "user__username")
    inlines = (AIWorkspaceMessageInline,)


from .models import AIKnowledgeChunk, AILegalAnalysis


@admin.register(AIKnowledgeChunk)
class AIKnowledgeChunkAdmin(admin.ModelAdmin):
    list_display = (
        "title", "source_type", "effective_date",
        "is_active", "updated_at",
    )
    list_filter = ("source_type", "is_active")
    search_fields = ("title", "content", "source_reference")


@admin.register(AILegalAnalysis)
class AILegalAnalysisAdmin(admin.ModelAdmin):
    list_display = (
        "created_at", "analysis_type", "case_object_id",
        "provider_code", "model_name", "status", "user",
    )
    list_filter = ("analysis_type", "status", "provider_code")
    search_fields = ("case_object_id", "error_message")
    readonly_fields = (
        "context_json", "knowledge_json", "result_json",
        "usage_json", "created_at", "updated_at",
    )
