"""Safe expression and template evaluation for SLS Enterprise Document Engine."""
from __future__ import annotations
import ast, re
from typing import Any, Mapping

class ExpressionError(ValueError): pass

def value_at(data: Mapping[str, Any], path: str, default: Any=None) -> Any:
    if not path: return default
    if path in data: return data[path]
    cur: Any=data
    for part in str(path).split('.'):
        if isinstance(cur, Mapping) and part in cur: cur=cur[part]
        elif isinstance(cur, (list,tuple)) and part.isdigit() and int(part)<len(cur): cur=cur[int(part)]
        else: return default
    return cur

_ALLOWED_FUNCS={
 'len':len,'str':str,'int':int,'float':float,'bool':bool,
 'upper':lambda v:str(v or '').upper(),'lower':lambda v:str(v or '').lower(),
 'title':lambda v:str(v or '').title(),'trim':lambda v:str(v or '').strip(),
 'join':lambda v,sep=', ':sep.join(str(x) for x in (v or [])),
 'default':lambda v,d='': d if v in (None,'',[],{}) else v,
}
_ALLOWED_NODES=(ast.Expression,ast.Constant,ast.Name,ast.Load,ast.BoolOp,ast.And,ast.Or,ast.UnaryOp,ast.Not,ast.Compare,ast.Eq,ast.NotEq,ast.In,ast.NotIn,ast.Gt,ast.GtE,ast.Lt,ast.LtE,ast.Call,ast.Attribute,ast.Subscript,ast.List,ast.Tuple,ast.Dict,ast.BinOp,ast.Add,ast.Mod,ast.IfExp)

def _env(data: Mapping[str,Any]):
    class NS(dict):
        __getattr__=dict.get
    def conv(v):
        if isinstance(v,Mapping): return NS({k:conv(x) for k,x in v.items()})
        if isinstance(v,list): return [conv(x) for x in v]
        return v
    return {**_ALLOWED_FUNCS, **{k:conv(v) for k,v in data.items() if str(k).isidentifier()}}

def evaluate(expression: str|None, data: Mapping[str,Any], default: Any=False) -> Any:
    text=str(expression or '').strip()
    if not text: return default
    # compatibility operators
    m=re.fullmatch(r'([\w.]+)\s+(truthy|falsy)',text)
    if m:
        val=value_at(data,m.group(1)); return bool(val) if m.group(2)=='truthy' else not bool(val)
    try:
        tree=ast.parse(text,mode='eval')
        for node in ast.walk(tree):
            if not isinstance(node,_ALLOWED_NODES): raise ExpressionError(f'Unsupported expression node: {type(node).__name__}')
            if isinstance(node,ast.Call) and not isinstance(node.func,ast.Name): raise ExpressionError('Only named functions are allowed')
            if isinstance(node,ast.Call) and node.func.id not in _ALLOWED_FUNCS: raise ExpressionError(f'Function not allowed: {node.func.id}')
        return eval(compile(tree,'<sls-expression>','eval'),{'__builtins__':{}},_env(data))
    except Exception:
        # fall back to direct path
        direct=value_at(data,text,None)
        return default if direct is None else direct

_TOKEN=re.compile(r'\{([A-Za-z0-9_.-]+)(?:\|([^{}]+))?\}')
def render_text(template: str, data: Mapping[str,Any]) -> str:
    def repl(m):
        val=value_at(data,m.group(1),'')
        for f in (m.group(2) or '').split('|'):
            f=f.strip()
            if not f: continue
            name,*args=[x.strip() for x in f.split(':',1)]
            if name in _ALLOWED_FUNCS:
                val=_ALLOWED_FUNCS[name](val,*args)
        return '' if val is None else str(val)
    return _TOKEN.sub(repl,str(template or ''))
