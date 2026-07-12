from django.apps import apps
from django.core.management.base import BaseCommand,CommandError
from django.db import connection
from sls_ai_core.document_intelligence.catalog import CANONICAL_FIELDS
from sls_ai_core.providers import provider_registry
class Command(BaseCommand):
 def add_arguments(self,p):p.add_argument('--strict',action='store_true')
 def handle(self,*a,**o):
  tables=set(connection.introspection.table_names());checks={'app':apps.is_installed('sls_ai_core'),'mock':'mock' in provider_registry.codes(),'openai':'openai' in provider_registry.codes(),'catalog':len(CANONICAL_FIELDS)>=20,'analysis_table':'sls_ai_core_aidocumentanalysis' in tables,'draft_table':'sls_ai_core_aidocumentscenariodraft' in tables};fail=[];self.stdout.write('SLS AI Document Intelligence — Enterprise 1.0')
  for k,v in checks.items():self.stdout.write(('[OK] ' if v else '[FAIL] ')+k);fail.append(k) if not v else None
  if fail and o['strict']:raise CommandError('; '.join(fail))
