from __future__ import annotations
import tempfile
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from sls_document_engine.scenario_engine import get_scenarios,iter_fields
from sls_document_engine.enterprise_document_engine import render_definition,EnterpriseRenderError

class Command(BaseCommand):
    help='Render-test every canonical SLS scenario through Sprint 5.5C Enterprise Document Engine.'
    def add_arguments(self,p): p.add_argument('--strict',action='store_true')
    def handle(self,*a,**o):
        failures=[]; scenarios=get_scenarios()
        with tempfile.TemporaryDirectory(prefix='sls55c_') as td:
            for code,sc in sorted(scenarios.items()):
                data={}
                for f in iter_fields(sc):
                    t=f.get('type'); data[f['key']]= True if t in ('boolean','checkbox') else ([{'name':'Тест','value':'Тест'}] if t=='repeater' else 'Тест')
                data.update({'document_date_ua':'11 липня 2026 року','outgoing_number':'TEST-1','client_full_name':'Тестовий клієнт','contract_number':'TEST','contract_date':'11 липня 2026','request_facts':'Тестові обставини','request_demands':'Надати інформацію','recipient_name':'Тестовий адресат','delivery_post':'Тестова адреса','delivery_email':'test@example.com','include_order':True,'include_certificate':True})
                template=Path(settings.BASE_DIR)/'document_scenarios'/sc['template']; output=Path(td)/f'{code}.docx'
                try:
                    r=render_definition(template,output,sc,data); self.stdout.write(self.style.SUCCESS(f'[OK] {code}: scalars={r.scalars}, blocks={r.blocks}, computed={r.computed}'))
                except Exception as exc:
                    failures.append((code,str(exc))); self.stdout.write(self.style.ERROR(f'[FAIL] {code}: {exc}'))
        if failures and o['strict']: raise CommandError(f'Enterprise Document Engine failed for {len(failures)} scenario(s).')
        self.stdout.write(self.style.SUCCESS('Sprint 5.5C render acceptance passed.') if not failures else self.style.WARNING(f'Failures: {len(failures)}'))
