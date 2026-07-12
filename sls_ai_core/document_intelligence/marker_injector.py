from pathlib import Path
from .docx_parser import parse_docx

def _replace(p,exact,replacement):
    if exact not in p.text:return False
    text=p.text.replace(exact,replacement,1)
    if p.runs:
        p.runs[0].text=text
        for r in p.runs[1:]:r.text=''
    else:p.add_run(text)
    return True

def inject(source,destination,variables):
    parsed=parse_docx(source); by={s.id:s for s in parsed.segments}; applied=[]; skipped=[]
    for item in sorted(variables,key=lambda x:(x.get('segment_id',''),-len(x.get('exact_text','')))):
        seg=by.get(item.get('segment_id')); exact=item.get('exact_text',''); marker=item.get('marker','')
        if seg and exact and marker and _replace(seg.paragraph,exact,'{{ '+marker+' }}'): applied.append(item)
        else: skipped.append(item)
    destination=Path(destination); destination.parent.mkdir(parents=True,exist_ok=True); parsed.document.save(str(destination))
    return {'applied_count':len(applied),'skipped_count':len(skipped),'applied':applied,'skipped':skipped}
