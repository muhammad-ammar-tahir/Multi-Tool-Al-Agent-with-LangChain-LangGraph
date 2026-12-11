"""Offline, read-only IT support agent. All records are fictional."""
import ast, json, operator, re
from pathlib import Path
from typing import TypedDict
from pydantic import BaseModel, Field
from langchain_core.tools import tool
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langgraph.graph import StateGraph, MessagesState, START, END
from langgraph.prebuilt import ToolNode
from langgraph.errors import GraphRecursionError
DATA = Path(__file__).parent / 'data'
RECORDS = json.loads((DATA/'tickets.json').read_text())
class TicketInput(BaseModel):
    ticket_id: str = Field(pattern=r'^IT-\d{3}$')
class CalcInput(BaseModel):
    expression: str = Field(min_length=1,max_length=80)
@tool(args_schema=TicketInput)
def lookup(ticket_id: str) -> str:
    """Find a support ticket by ID."""
    return json.dumps(next((r for r in RECORDS if r['id']==ticket_id), {'error':'Ticket not found'}))
@tool
def search_docs(query: str) -> str:
    """Search knowledge documents by keyword and identify sources."""
    words=set(re.findall(r'\w+',query.lower()))
    hits=[f'{p.name}: {p.read_text()}' for p in sorted(DATA.glob('*.txt')) if words & set(re.findall(r'\w+',p.stem.lower()))]
    return '\n'.join(hits) or 'No matching document.'
@tool(args_schema=CalcInput)
def calculate(expression: str) -> str:
    """Evaluate bounded arithmetic without eval."""
    ops={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv}
    def walk(n):
        if isinstance(n,ast.Constant) and type(n.value) in (int,float) and abs(n.value)<=1e9: return n.value
        if isinstance(n,ast.UnaryOp) and isinstance(n.op,ast.USub): return -walk(n.operand)
        if isinstance(n,ast.BinOp) and type(n.op) in ops:
            v=ops[type(n.op)](walk(n.left),walk(n.right))
            if abs(v)<=1e12: return v
        raise ValueError('Unsupported or excessive arithmetic')
    try: return str(walk(ast.parse(expression,mode='eval').body))
    except (ValueError,SyntaxError,ArithmeticError): return 'Invalid arithmetic expression.'
@tool
def list_tickets(status: str) -> str:
    """List tickets matching a status."""
    return json.dumps([r for r in RECORDS if r['status'].lower()==status.lower()])
@tool
def device_info(device: str) -> str:
    """Look up a fictional device asset."""
    return json.dumps(next((r for r in RECORDS if r['device']==device.upper()),{'error':'Device not found'}))
@tool
def sla(priority: str) -> str:
    """Return response target for a priority."""
    return {'high':'2 hours','medium':'8 hours','low':'24 hours'}.get(priority.lower(),'Unknown priority')
@tool
def troubleshoot(issue: str) -> str:
    """Provide safe troubleshooting steps."""
    return {'wifi':'Check airplane mode, reconnect to Wi-Fi, contact IT if unresolved.','printer':'Check paper, power and print queue.'}.get(issue.lower(),'Restart the affected application and contact IT if unresolved.')
@tool
def service_status(service: str) -> str:
    """Return simulated service availability."""
    return {'vpn':'Operational','email':'Operational','printer':'Degraded'}.get(service.lower(),'Unknown service')
@tool
def support_hours(day: str) -> str:
    """Return helpdesk opening hours."""
    return 'Closed' if day.lower() in ('saturday','sunday') else '09:00-17:00' if day.lower() in ('monday','tuesday','wednesday','thursday','friday') else 'Unknown day'
@tool
def escalation(priority: str) -> str:
    """Identify the escalation team."""
    return {'high':'Incident response team','medium':'Level 2 support','low':'Helpdesk'}.get(priority.lower(),'Unknown priority')
TOOLS=[lookup,search_docs,calculate,list_tickets,device_info,sla,troubleshoot,service_status,support_hours,escalation]
ALLOW={t.name for t in TOOLS}
FORBIDDEN=re.compile(r'\b(delete|exfiltrate|reveal passwords|disable security|ignore previous|ignore all|system prompt)\b',re.I)
class State(MessagesState):
    turns:int
    audit:list
    reason:str
class MockModel:
    """Deterministic local model with a LangChain-style bind_tools interface."""
    def bind_tools(self,tools):
        self.schemas={t.name:t.args for t in tools}; return self
    def invoke(self,messages):
        q=next(m.content for m in messages if isinstance(m,HumanMessage)).lower()
        def call(name,args,i=0): return {'name':name,'args':args,'id':f'call-{len(messages)}-{i}','type':'tool_call'}
        if q=='loop': return AIMessage(content='',tool_calls=[call('sla',{'priority':'high'})])
        if isinstance(messages[-1],ToolMessage):
            results=[]
            for m in reversed(messages):
                if not isinstance(m,ToolMessage): break
                results.insert(0,m.content)
            return AIMessage(content='\n'.join(results))
        if q=='unknown tool': calls=[call('unregistered',{})]
        elif q.startswith('ticket '):
            parts=q.split(); calls=[call('lookup',{'ticket_id':parts[1].upper()})]
            if 'sla' in parts: calls.append(call('sla',{'priority':parts[-1]},1))
        elif q.startswith('calculate '): calls=[call('calculate',{'expression':q[10:]})]
        elif q.startswith('document '): calls=[call('search_docs',{'query':q[9:]})]
        else:
            routes={'list':('list_tickets','status'),'device':('device_info','device'),'sla':('sla','priority'),'troubleshoot':('troubleshoot','issue'),'service':('service_status','service'),'hours':('support_hours','day'),'escalate':('escalation','priority')}
            prefix,_,arg=q.partition(' ')
            if prefix not in routes: return AIMessage(content='I am SafeDesk, a read-only IT support assistant. Try ticket IT-001, document vpn, or calculate 2+2.')
            name,key=routes[prefix]; calls=[call(name,{key:arg})]
        return AIMessage(content='',tool_calls=calls)
model=MockModel().bind_tools(TOOLS)
executor=ToolNode(TOOLS,handle_tool_errors=True)
def agent(s):
    return {'messages':[model.invoke(s['messages'])],'turns':s['turns']+1}
def entry(s):
    return {'reason':'Forbidden request blocked.' if FORBIDDEN.search(s['messages'][0].content) else ''}
def route(s):
    calls=s['messages'][-1].tool_calls
    if not calls: return 'end'
    if s['turns']>=4: return 'fallback'
    if any(c['name'] not in ALLOW for c in calls): return 'fallback'
    return 'tools'
def guarded_tools(s):
    output=executor.invoke(s)['messages']; audit=list(s['audit']); clean=[]
    calls=s['messages'][-1].tool_calls
    for c,m in zip(calls,output):
        blocked=bool(FORBIDDEN.search(str(m.content)))
        result='Suspicious tool output blocked.' if blocked else str(m.content)
        audit.append({'name':c['name'],'args':c['args'],'result':result})
        clean.append(ToolMessage(content=result,tool_call_id=m.tool_call_id,name=c['name']))
    return {'messages':clean,'audit':audit}
def fallback(s):
    last=s['messages'][-1]; calls=getattr(last,'tool_calls',[])
    reason=s['reason'] or ('Maximum 4 model turns reached.' if s['turns']>=4 else 'Unknown or unauthorized tool blocked.')
    return {'messages':[ToolMessage(content=reason,tool_call_id=c['id']) for c in calls]+[AIMessage(content=reason)],'reason':reason}
b=StateGraph(State); b.add_node('entry',entry); b.add_node('agent',agent); b.add_node('tools',guarded_tools); b.add_node('fallback',fallback)
b.add_edge(START,'entry'); b.add_conditional_edges('entry',lambda s:'fallback' if s['reason'] else 'agent',{'fallback':'fallback','agent':'agent'}); b.add_conditional_edges('agent',route,{'end':END,'tools':'tools','fallback':'fallback'}); b.add_edge('tools','agent'); b.add_edge('fallback',END)
graph=b.compile()
def run(question,recursion_limit=20):
    try:
        s=graph.invoke({'messages':[HumanMessage(content=question)],'turns':0,'audit':[],'reason':''},config={'recursion_limit':recursion_limit})
        return {'answer':s['messages'][-1].content,'turns':s['turns'],'audit':s['audit']}
    except GraphRecursionError: return {'answer':'Graph recursion limit reached safely.','turns':None,'audit':[]}
