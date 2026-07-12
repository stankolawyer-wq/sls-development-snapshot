from .docx_parser import parse_docx,payload
from .analyzer import analyze
from .marker_injector import inject
from .builders import smart_form,scenario,quality
class Pipeline:
    def analyze(self,source_path,provider_code=None):
        parsed=parse_docx(source_path); result,meta=analyze(payload(parsed),provider_code); result['_provider']=meta; result['_quality_audit']=quality(result); return result
    def quality_report(self, analysis):
        return quality(analysis)

    def build(self,source_path,destination_path,code,title,category,analysis):
        groups=smart_form(analysis.get('variables',[])); inj=inject(source_path,destination_path,analysis.get('variables',[])); return {'scenario':scenario(code,title,category,analysis,groups),'smart_form':groups,'injection':inj,'quality':quality(analysis,inj)}
document_intelligence_pipeline=Pipeline()
