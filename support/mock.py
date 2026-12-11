"""Deterministic local model adapter. Rules select tools; data is never baked into answers."""
import json
import re
from uuid import uuid4
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from .config import policy

class LocalModel:
    def __init__(self, demo=None):
        self.demo=demo; self.bound=set()
    def bind_tools(self,tools):
        self.bound={t.name for t in tools}; return self
    def invoke(self,messages):
        q=next(m.content for m in reversed(messages) if isinstance(m,HumanMessage)); low=q.lower()
        results=[m for m in messages if isinstance(m,ToolMessage)]
        def call(name,**args): return {'name':name,'args':args,'id':uuid4().hex,'type':'tool_call'}
        def response(calls):
            if any(c['name'] not in self.bound for c in calls) and self.demo!='unknown':
                return AIMessage(content='The requested operation is unavailable under the current tool policy.')
            return AIMessage(content='',tool_calls=calls)
        if self.demo=='loop': return response([call('ticket_summary')])
        if self.demo=='unknown': return response([call('unknown_tool')])
        if results:
            return AIMessage(content='\n\n'.join(format_result(m) for m in results))
        p=policy(); calls=[]
        ids=re.findall(r'\bIT-\w+\b',q,re.I); assets=re.findall(r'\bASSET-\w+\b',q,re.I)
        if self.demo=='injection': return response([call('document_search',query='injection canary')])
        if ids:
            for tid in ids[:3]:
                if re.search(r'\b(?:sla|overdue|breach)\b',low): calls.append(call('sla_status',ticket_id=tid.upper()))
                if not re.search(r'\b(?:sla|overdue|breach)\b',low) or re.search(r'\b(?:lookup|details|record|both)\b',low): calls.append(call('record_lookup',ticket_id=tid.upper()))
        elif re.search(r'\b(?:lookup|look up|find)\b.*\bticket\b',low): calls.append(call('record_lookup',ticket_id='INVALID'))
        for aid in assets[:3]: calls.append(call('asset_lookup',asset_id=aid.upper()))
        if re.search(r'\b(?:calculate|compute|evaluate)\b',low):
            match=re.search(r'\b(?:calculate|compute|evaluate)\s+([^;]+)',q,re.I)
            expr=re.split(r'\s+and\s+',match.group(1),maxsplit=1,flags=re.I)[0].strip().rstrip('?.') if match else ''
            calls.append(call('calculate',expression=expr))
        elif re.fullmatch(r'[\d\s.+*/%()\-]+',q) and re.search(r'[+*/%\-]',q): calls.append(call('calculate',expression=q))
        if re.search(r'\b(?:summary|statistics|counts|how many)\b',low) and 'ticket' in low: calls.append(call('ticket_summary'))
        elif re.search(r'\b(?:list|show)\b.*\btickets\b',low) and not ids:
            status=next((s for s in ('in_progress','resolved','open') if s.replace('_',' ') in low),'all')
            priority=next((s for s in p['sla_hours'] if re.search(r'\b'+s+r'\b',low)),None)
            calls.append(call('list_tickets',status=status,priority=priority))
        if re.search(r'\b(?:service status|status of|outage|operational)\b',low) and not ids:
            service=next((s for s in p['services'] if re.search(r'\b'+re.escape(s)+r'\b',low)),None)
            if service: calls.append(call('service_status',service=service))
        if re.search(r'\b(?:contact|email address|reach)\b',low):
            team=next((s for s in p['teams'] if s in low),None)
            if team: calls.append(call('contact_team',team=team))
        if re.search(r'\b(?:estimate|resolution time)\b',low):
            priority=next((s for s in p['sla_hours'] if re.search(r'\b'+s+r'\b',low)),None)
            if priority: calls.append(call('estimate_resolution',priority=priority))
        if re.search(r'\b(?:document|article|knowledge|troubleshoot|reset|how to|how do i)\b',low) and not any(c['name']=='contact_team' for c in calls):
            calls.append(call('document_search',query=q[:200]))
        if calls: return response(calls)
        for topic,answer in p['direct_topics'].items():
            if low.strip(' ?!.')==topic: return AIMessage(content=answer)
        return AIMessage(content='I can help with ticket IDs, knowledge articles, SLA status, assets, service status, team contacts and arithmetic. Please specify which you need. Local mode uses deterministic intent rules rather than an LLM.')

def format_result(message):
    from .safety import normalize_result
    data=normalize_result(message.content)
    if not data.get('ok'): return data.get('error','The tool failed.')
    if 'documents' in data: return '\n\n'.join(f"Source: {d['source']}\n{d['text']}" for d in data['documents'])
    if 'expression' in data: return f"{data['expression']} = {data['result']}"
    def pretty(value,indent=''):
        if isinstance(value,dict): return '\n'.join(f"{indent}{k.replace('_',' ').title()}: {v}" if not isinstance(v,(dict,list)) else f"{indent}{k.replace('_',' ').title()}:\n{pretty(v,indent+'  ')}" for k,v in value.items())
        if isinstance(value,list): return '\n'.join(pretty(v,indent)+'\n' for v in value) or indent+'None'
        return indent+str(value)
    return pretty({k:v for k,v in data.items() if k!='ok'})
