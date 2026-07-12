from __future__ import annotations

from django.db import transaction
from django.utils import timezone

from sls_ai_core.models import AIActionProposal
from sls_ai_core.tools.registry import tool_registry


class AIApprovalError(RuntimeError):
    pass


@transaction.atomic
def approve_proposal(proposal: AIActionProposal, *, user) -> AIActionProposal:
    if proposal.status != AIActionProposal.STATUS_PROPOSED:
        raise AIApprovalError("Пропозиція вже опрацьована.")
    proposal.status = AIActionProposal.STATUS_APPROVED
    proposal.approved_by = user
    proposal.approved_at = timezone.now()
    proposal.save(update_fields=("status", "approved_by", "approved_at"))
    return proposal


@transaction.atomic
def reject_proposal(proposal: AIActionProposal, *, user) -> AIActionProposal:
    if proposal.status != AIActionProposal.STATUS_PROPOSED:
        raise AIApprovalError("Пропозиція вже опрацьована.")
    proposal.status = AIActionProposal.STATUS_REJECTED
    proposal.approved_by = user
    proposal.approved_at = timezone.now()
    proposal.save(update_fields=("status", "approved_by", "approved_at"))
    return proposal


@transaction.atomic
def execute_approved_proposal(proposal: AIActionProposal) -> AIActionProposal:
    if proposal.status != AIActionProposal.STATUS_APPROVED:
        raise AIApprovalError("Спочатку підтвердьте AI-пропозицію.")
    tool_registry.autodiscover_defaults()
    tool = tool_registry.get(proposal.tool_code)
    try:
        result = tool.execute(proposal.payload or {})
    except Exception as exc:
        proposal.status = AIActionProposal.STATUS_FAILED
        proposal.error_message = str(exc)
        proposal.save(update_fields=("status", "error_message"))
        raise
    proposal.status = AIActionProposal.STATUS_EXECUTED
    proposal.executed_at = timezone.now()
    proposal.execution_result = result
    proposal.save(update_fields=("status", "executed_at", "execution_result"))
    return proposal
