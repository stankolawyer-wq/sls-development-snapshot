import json,re
from .catalog import CANONICAL_FIELDS
from .mock_analyzer import analyze as mock_analyze
from .schemas import DOCUMENT_ANALYSIS_SCHEMA
from sls_ai_core.services.provider_config import resolve_provider
from sls_ai_core.providers import provider_registry
SYSTEM='''Ти — SLS AI Document Intelligence для українського адвокатського бюро. Класифікуй DOCX, визнач лише справді змінні фрагменти, зістав їх із canonical SLS paths, exact_text має бути дослівним підрядком segment, не вигадуй фактів, не замінюй сталий юридичний текст, поверни strict JSON.'''
def analyze(rows,provider_code=None):
    resolved=resolve_provider(provider_code)
    if resolved.provider_type=='mock': return mock_analyze(rows),{'provider':'mock','model':resolved.model_name,'external':False}
    provider=provider_registry.create(resolved.provider_type,model_name=resolved.model_name,settings=resolved.settings)
    prompt='CANONICAL PATHS:\n'+'\n'.join('- '+x for x in sorted(CANONICAL_FIELDS))+'\n\nSEGMENTS:\n'+json.dumps(rows,ensure_ascii=False)
    result=provider.complete(instruction={'code':'document_intelligence.analyze','system_instruction':SYSTEM},messages=[{'role':'user','content':prompt}],context={'scope':'document_import','objects':[]},response_schema=DOCUMENT_ANALYSIS_SCHEMA,options={'store':False})
    if not result.structured: raise RuntimeError('AI provider не повернув structured result.')
    return result.structured,{'provider':resolved.code,'model':result.model,'external':provider.external,'usage':result.usage}
