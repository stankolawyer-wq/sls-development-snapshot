"""Deterministic transforms for SLS render values."""
from __future__ import annotations
import re
from typing import Any, Iterable

def lines(v:Any): return [x.strip() for x in str(v or '').splitlines() if x.strip()]
def numbered_list(v:Any):
    src=v if isinstance(v,list) else lines(v); out=[]
    for i,x in enumerate(src,1): out.append(f"{i}. {re.sub(r'^\d+[.)]\s*','',str(x)).strip()}")
    return out
def bullets(v:Any): return [f"• {x}" for x in (v if isinstance(v,list) else lines(v))]
def apply_transform(value:Any,name:str='',options:dict|None=None):
    options=options or {}; n=(name or '').strip().lower()
    if n in ('','identity'): return value
    if n=='lines': return lines(value)
    if n=='numbered_list': return numbered_list(value)
    if n in ('bullets','bullet_list'): return bullets(value)
    if n=='upper': return str(value or '').upper()
    if n=='lower': return str(value or '').lower()
    if n=='trim': return str(value or '').strip()
    if n=='join': return str(options.get('separator',', ')).join(str(x) for x in (value or []))
    if n=='unique': return list(dict.fromkeys(value or []))
    if n=='sort': return sorted(value or [])
    return value
