"""Pure domain functions; no model, network, writes or arbitrary code execution."""
import ast
import math
import operator
import re
from pathlib import Path
from typing import Literal
from pydantic import BaseModel, Field, ConfigDict, field_validator
from .config import ROOT, policy, read_json

Priority = Literal['critical','high','medium','low']
Status = Literal['open','in_progress','resolved','all']

class StrictModel(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)

class TicketInput(StrictModel):
    ticket_id: str = Field(pattern=r'^IT-\d{4}$')
    @field_validator('ticket_id', mode='before')
    @classmethod
    def normalize(cls, value):
        return value.upper().strip() if isinstance(value,str) else value

class SearchInput(StrictModel):
    query: str = Field(min_length=2, max_length=200)
    limit: int = Field(default=3, ge=1, le=5)

class CalculationInput(StrictModel):
    expression: str = Field(min_length=1,max_length=120)

class AssetInput(StrictModel):
    asset_id: str = Field(pattern=r'^ASSET-\d{3}$')
    @field_validator('asset_id',mode='before')
    @classmethod
    def normalize(cls,value):
        return value.upper().strip() if isinstance(value,str) else value

def ok(**fields): return {'ok':True, **fields}
def error(message): return {'ok':False,'error':message}

def record_lookup(ticket_id: str):
    ticket_id=TicketInput(ticket_id=ticket_id).ticket_id
    return next((ok(record=r) for r in read_json('tickets.json') if r['id']==ticket_id), error(f'Ticket {ticket_id} was not found. Check the ID.'))

def document_search(query: str, limit: int=3, *, directory: Path|None=None):
    q=SearchInput(query=query,limit=limit)
    stop={'what','how','the','is','a','an','do','i','to','and','about','find','document','search','for','me','please','can','my','with','of','on','knowledge','article'}
    terms=set(re.findall(r'[a-z0-9]+',q.query.lower()))-stop
    results=[]
    for f in sorted((directory or ROOT/'data'/'knowledge').glob('*.md')):
        text=f.read_text(encoding='utf-8')[:6000]
        title=text.splitlines()[0].lstrip('# ').strip() if text else f.stem
        words=set(re.findall(r'[a-z0-9]+',text.lower()))
        score=len(terms&words)+2*len(terms&set(re.findall(r'[a-z0-9]+',title.lower())))
        if score: results.append((score,{'source':f.name,'title':title,'text':text}))
    matches=[r for _,r in sorted(results,key=lambda x:(-x[0],x[1]['source']))[:q.limit]]
    return ok(documents=matches) if matches else error('No matching knowledge article. Try a more specific search.')

OPS={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv,ast.Mod:operator.mod,ast.FloorDiv:operator.floordiv,ast.Pow:operator.pow}
def calculate(expression: str):
    expression=CalculationInput(expression=expression).expression
    def bounded(n):
        if type(n) not in (int,float) or not math.isfinite(n) or abs(n)>10**12: raise ValueError('Result outside supported numeric range.')
        return n
    def visit(node):
        if isinstance(node,ast.Constant): return bounded(node.value)
        if isinstance(node,ast.UnaryOp) and type(node.op) in (ast.UAdd,ast.USub):
            n=visit(node.operand); return bounded(-n if isinstance(node.op,ast.USub) else n)
        if isinstance(node,ast.BinOp) and type(node.op) in OPS:
            a,b=visit(node.left),visit(node.right)
            if isinstance(node.op,ast.Pow) and abs(b)>12: raise ValueError('Exponent must be between -12 and 12.')
            return bounded(OPS[type(node.op)](a,b))
        raise ValueError('Only arithmetic numbers and operators are allowed.')
    try:
        tree=ast.parse(expression,mode='eval')
        if sum(1 for _ in ast.walk(tree))>50: raise ValueError('Expression is too complex.')
        return ok(expression=expression,result=visit(tree.body))
    except (ValueError,ArithmeticError,SyntaxError,TypeError) as e:
        return error(f'Invalid calculation: {e}')

def list_tickets(status: Status='all', priority: Priority|None=None):
    rows=[r for r in read_json('tickets.json') if (status=='all' or r['status']==status) and (priority is None or r['priority']==priority)]
    return ok(count=len(rows),records=rows)

def ticket_summary():
    rows=read_json('tickets.json')
    from collections import Counter
    return ok(total=len(rows),by_status=dict(Counter(r['status'] for r in rows)),by_priority=dict(Counter(r['priority'] for r in rows)))

def sla_status(ticket_id: str):
    result=record_lookup(ticket_id)
    if not result['ok']: return result
    r=result['record']; target=policy()['sla_hours'][r['priority']]; remaining=target-r['elapsed_hours']
    return ok(ticket_id=r['id'],target_hours=target,elapsed_hours=r['elapsed_hours'],remaining_hours=max(0,remaining),overdue_hours=max(0,-remaining),state='resolved' if r['status']=='resolved' else 'breached' if remaining<=0 else 'within_target',basis='synthetic elapsed-hours snapshot')

def asset_lookup(asset_id: str):
    asset_id=AssetInput(asset_id=asset_id).asset_id
    return next((ok(asset=r) for r in read_json('assets.json') if r['id']==asset_id), error(f'Asset {asset_id} was not found.'))

def service_status(service: str):
    services=policy()['services']; key=service.strip().lower()
    return ok(service=key,**services[key]) if key in services else error('Unknown service. Available: '+', '.join(services))

def contact_team(team: str):
    teams=policy()['teams']; key=team.strip().lower()
    return ok(team=key,contact=teams[key]) if key in teams else error('Unknown team. Available: '+', '.join(teams))

def estimate_resolution(priority: Priority):
    estimates=policy()['resolution_hours']
    return ok(priority=priority,estimated_hours=estimates[priority],basis='synthetic planning estimate, not a guarantee') if priority in estimates else error('Unknown priority.')
