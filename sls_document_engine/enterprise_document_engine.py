"""Enterprise DOCX render pipeline for SLS Sprint 5.5C."""
from __future__ import annotations
from dataclasses import dataclass,field,asdict
from pathlib import Path
from typing import Any,Mapping
from docx import Document
from .expression_engine import evaluate,render_text,value_at
from .transform_engine import apply_transform,numbered_list,lines

@dataclass
class RenderIssue:
    level:str; code:str; message:str; marker:str=''
@dataclass
class RenderReport:
    scenario:str; template:str; output:str
    computed:int=0; scalars:int=0; blocks:int=0; conditionals:int=0; repeats:int=0
    unresolved:list[str]=field(default_factory=list); issues:list[RenderIssue]=field(default_factory=list)
    def to_dict(self):
        d=asdict(self); d['ok']=not self.unresolved and not any(i.level=='error' for i in self.issues); return d

class EnterpriseRenderError(ValueError):
    def __init__(self,message,report=None): super().__init__(message); self.report=report

def _compile(scenario:Mapping[str,Any],data:Mapping[str,Any],report:RenderReport):
    values=dict(data); render=scenario.get('render',{}) or {}
    pending=list(render.get('computed',[]) or [])
    # multi-pass computed dependencies
    for _ in range(max(1,len(pending)+1)):
        changed=False
        for item in pending:
            key=str(item.get('key') or '')
            if not key: continue
            if not bool(evaluate(item.get('when'),values,True)):
                values[key]=''; continue
            value=render_text(str(item.get('template',item.get('text',''))),values)
            if values.get(key)!=value: values[key]=value; changed=True
        if not changed: break
    report.computed=len(pending)
    scalars={}
    for marker,raw in (render.get('scalars',{}) or {}).items():
        if isinstance(raw,Mapping):
            source=raw.get('field') or raw.get('path') or raw.get('source') or ''
            val=value_at(values,str(source),'')
            val=apply_transform(val,str(raw.get('transform') or ''),dict(raw))
        else: val=value_at(values,str(raw),'')
        scalars[str(marker)]= '' if val is None else str(val)
    report.scalars=len(scalars)
    blocks={}
    for block in render.get('blocks',[]) or []:
        marker=str(block.get('marker') or '')
        if not marker or not bool(evaluate(block.get('when'),values,True)): continue
        transform=str(block.get('transform') or 'lines')
        rows=[]
        if transform=='conditional_items':
            for item in block.get('items',[]) or []:
                if not bool(evaluate(item.get('when'),values,True)): continue
                if item.get('source'):
                    v=value_at(values,str(item['source']),'')
                    v=apply_transform(v,str(item.get('transform') or 'lines'),dict(item))
                    rows.extend(v if isinstance(v,list) else [str(v)] if str(v) else [])
                else:
                    t=render_text(str(item.get('template') or item.get('text') or ''),values)
                    if t.strip(): rows.append(t)
        elif transform in ('repeater','repeat'):
            source=value_at(values,str(block.get('source') or ''),[]) or []
            tpl=str(block.get('row_template') or block.get('template') or '')
            for idx,item in enumerate(source,1):
                ctx={**values,'item':item,'index':idx}
                if isinstance(item,Mapping): ctx.update(item)
                rows.append(render_text(tpl,ctx))
            report.repeats+=1
        else:
            v=value_at(values,str(block.get('source') or ''),'')
            v=apply_transform(v,transform,dict(block))
            rows=v if isinstance(v,list) else [str(v)] if str(v) else []
        if block.get('numbered'): rows=numbered_list(rows)
        blocks[marker]=[str(x) for x in rows if str(x).strip()]
    report.blocks=len(blocks)
    return values,scalars,blocks

def render_definition(template_path:Path,output_path:Path,scenario:Mapping[str,Any],data:Mapping[str,Any]):
    from .template_engine import replace_scalar_in_paragraph,replace_scalar_in_table,iter_header_footer_paragraphs,iter_all_tables,replace_block_marker,find_unresolved_markers,_remove_paragraph,_paragraph_contains
    report=RenderReport(str(scenario.get('code') or ''),str(template_path),str(output_path))
    if not template_path.is_file(): raise EnterpriseRenderError(f'DOCX template not found: {template_path}',report)
    doc=Document(template_path); values,scalars,blocks=_compile(scenario,data,report)
    # declarative conditionals represented by marker paragraphs
    for item in (scenario.get('render',{}) or {}).get('conditionals',[]) or []:
        marker=str(item.get('marker') or '')
        if not marker: continue
        keep=bool(evaluate(item.get('when') or item.get('expression'),values,False))
        for p in list(doc.paragraphs):
            if _paragraph_contains(p,marker):
                if not keep: _remove_paragraph(p)
                else: replace_scalar_in_paragraph(p,{marker:render_text(str(item.get('template') or item.get('text') or ''),values)})
        report.conditionals+=1
    for p in doc.paragraphs: replace_scalar_in_paragraph(p,scalars)
    for p in iter_header_footer_paragraphs(doc): replace_scalar_in_paragraph(p,scalars)
    for t in iter_all_tables(doc): replace_scalar_in_table(t,scalars)
    for marker,rows in blocks.items(): replace_block_marker(doc,marker,rows)
    report.unresolved=find_unresolved_markers(doc)
    if report.unresolved:
        report.issues.append(RenderIssue('error','unresolved_markers','DOCX contains unresolved markers'))
        raise EnterpriseRenderError('DOCX contains unresolved markers: '+', '.join(report.unresolved),report)
    output_path.parent.mkdir(parents=True,exist_ok=True); doc.save(output_path)
    return report

def render_enterprise_docx(template_path:Path,output_path:Path,data:Mapping[str,Any],scenario_code:str):
    from .scenario_engine import get_scenario
    return render_definition(Path(template_path),Path(output_path),get_scenario(scenario_code),data)
