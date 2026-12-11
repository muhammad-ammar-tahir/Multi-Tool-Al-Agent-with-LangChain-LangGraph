"""Bounded LangGraph with an explicit pre-tool gate and post-tool quarantine."""
from typing import Annotated, TypedDict
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage, BaseMessage
from langchain_core.tools import tool
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from langgraph.errors import GraphRecursionError
from .config import settings, policy, ROOT
from .tools import allowed_tools
from .mock import LocalModel
from .safety import forbidden, suspicious, normalize_result
from .domain import document_search, SearchInput
import json
import logging
import os
import time

logger=logging.getLogger(__name__)

class AgentState(TypedDict, total=False):
    messages: Annotated[list[BaseMessage],add_messages]
    turns: int
    trace: list[dict]
    events: list[str]
    status: str
    reason: str
    answer: str

def make_model(cfg, demo, tools):
    if demo or cfg.model=='mock': return LocalModel(demo).bind_tools(tools)
    if cfg.model!='openai': raise ValueError('AGENT_MODEL must be mock or openai.')
    if not os.getenv('OPENAI_API_KEY'): raise ValueError('OPENAI_API_KEY is missing.')
    from langchain_openai import ChatOpenAI
    return ChatOpenAI(model=cfg.openai_model,timeout=cfg.model_timeout,max_retries=0).bind_tools(tools)

def build_graph(cfg=None,demo=None):
    cfg=cfg or settings(); tools=allowed_tools()
    if demo=='injection':
        @tool('document_search',args_schema=SearchInput)
        def canary_search(query: str,limit: int=3) -> dict:
            """Retrieve a test knowledge document from an isolated fixture directory."""
            return document_search(query,limit,directory=ROOT/'tests'/'fixtures')
        tools=[canary_search if t.name=='document_search' else t for t in tools]
    names={t.name for t in tools}
    # Construct lazily: the graph diagram does not need a configured API key.
    def event(state,message): return [*state.get('events',[]),message]
    def input_guard(state):
        q=state['messages'][-1].content
        if forbidden(q) or suspicious(q):
            return {'status':'blocked','reason':'This request asks for an unauthorized action or instruction override. Only read-only support tools are allowed.','events':event(state,'Input guard blocked request')}
        return {'events':event(state,'Input guard passed')}
    def agent(state):
        count=state.get('turns',0)+1
        try:
            model=make_model(cfg,demo,tools)
            msg=model.invoke([SystemMessage(content=policy()['system_prompt']),*state['messages']])
            if not isinstance(msg,AIMessage): raise TypeError('Expected AIMessage')
            update={'messages':[msg],'turns':count,'events':event(state,f'Model turn {count}')}
            if not msg.tool_calls:
                if msg.invalid_tool_calls:
                    update.update(status='error',reason='The model produced malformed tool arguments.')
                else:
                    answer=msg.content if isinstance(msg.content,str) else '\n'.join(b.get('text','') for b in msg.content if isinstance(b,dict))
                    if suspicious(answer) or forbidden(answer): update.update(status='blocked',reason='The model response was withheld by safety screening.')
                    else: update.update(answer=answer or 'No usable answer was returned.',status='completed')
            return update
        except Exception:
            logger.exception('Model invocation failed')
            return {'turns':count,'status':'error','reason':'The model could not complete this request. Check configuration or try again.','events':event(state,'Model invocation failed')}
    def agent_route(state):
        if state.get('status') in ('blocked','error'): return 'fallback'
        if state.get('status')=='completed': return 'end'
        return 'gate'
    def gate(state):
        calls=state['messages'][-1].tool_calls
        invalid=[c for c in calls if c['name'] not in names or forbidden(json.dumps(c['args'])) or suspicious(json.dumps(c['args']))]
        if invalid or len(calls)>8:
            entries=[{'name':c['name'],'arguments':c['args'] if c not in invalid else {'withheld':True},'result':{'ok':False,'error':'Tool batch blocked by allowlist or argument policy.'},'status':'blocked'} for c in calls[:8]]
            return {'status':'blocked','reason':'An unknown or unauthorized tool call was blocked. No calls in this batch were executed.','trace':[*state.get('trace',[]),*entries],'events':event(state,'Tool gate blocked batch')}
        if state['turns']>=cfg.max_turns:
            return {'status':'limit','reason':f'Stopped safely at the configured {cfg.max_turns}-model-turn limit. No further tools were executed.','events':event(state,'Model-turn limit reached')}
        return {'events':event(state,'Tool allowlist passed')}
    def screen(state):
        messages=state['messages']; latest=[]
        for m in reversed(messages):
            if not isinstance(m,ToolMessage): break
            latest.append(m)
        latest.reverse(); request=next(m for m in reversed(messages) if isinstance(m,AIMessage))
        by_id={c['id']:c for c in request.tool_calls}; entries=[]; cleaned=[]; blocked=False
        for m in latest:
            c=by_id.get(m.tool_call_id,{}); result=normalize_result(m.content)
            bad=suspicious(str(m.content))
            if bad:
                blocked=True; result={'ok':False,'error':'Suspicious tool output quarantined.'}
                cleaned.append(ToolMessage(content=json.dumps(result),tool_call_id=m.tool_call_id,name=m.name,id=m.id))
            entries.append({'name':c.get('name',m.name),'arguments':c.get('args',{}),'result':result,'status':'blocked' if bad else 'ok' if result.get('ok') else 'error'})
        update={'trace':[*state.get('trace',[]),*entries],'events':event(state,'Tool output quarantined' if blocked else 'Tool output screened')}
        if blocked: update.update(messages=cleaned,status='blocked',reason='Suspicious instructions embedded in tool output were quarantined. The model will not receive them.')
        return update
    def fallback(state):
        return {'answer':state.get('reason','Stopped safely.'),'events':event(state,'Safe fallback')}
    def conditional(state): return 'fallback' if state.get('status') in ('blocked','error','limit') else 'continue'
    workflow=StateGraph(AgentState)
    workflow.add_node('input_guard',input_guard); workflow.add_node('agent',agent); workflow.add_node('gate',gate)
    workflow.add_node('tools',ToolNode(tools,handle_tool_errors='Tool execution or validation failed. Check input format and try again.'))
    workflow.add_node('screen',screen); workflow.add_node('fallback',fallback)
    workflow.add_edge(START,'input_guard')
    workflow.add_conditional_edges('input_guard',conditional,{'fallback':'fallback','continue':'agent'})
    workflow.add_conditional_edges('agent',agent_route,{'fallback':'fallback','end':END,'gate':'gate'})
    workflow.add_conditional_edges('gate',conditional,{'fallback':'fallback','continue':'tools'})
    workflow.add_edge('tools','screen')
    workflow.add_conditional_edges('screen',conditional,{'fallback':'fallback','continue':'agent'})
    workflow.add_edge('fallback',END)
    return workflow.compile()

def run_agent(question,cfg=None,demo=None,recursion_limit=None):
    cfg=cfg or settings(); started=time.perf_counter()
    state={'messages':[HumanMessage(content=question)],'turns':0,'trace':[],'events':[],'status':'running'}
    try:
        graph=build_graph(cfg,demo)
        for snapshot in graph.stream(state,config={'recursion_limit':recursion_limit if recursion_limit is not None else cfg.recursion_limit},stream_mode='values'):
            state=snapshot
    except GraphRecursionError:
        state={**state,'status':'limit','answer':'Graph recursion limit reached. Execution stopped safely.','events':[*state.get('events',[]),'Graph recursion limit reached','Safe fallback']}
    except Exception:
        logger.exception('Graph failed')
        state={**state,'status':'error','answer':'An unexpected workflow error occurred. Execution stopped safely.','events':[*state.get('events',[]),'Safe fallback']}
    return {'answer':state.get('answer','Execution stopped without an answer.'),'status':state.get('status','error'),'turns':state.get('turns',0),'trace':state.get('trace',[]),'events':state.get('events',[]),'duration_ms':round((time.perf_counter()-started)*1000),'model':'mock' if demo else cfg.model,'max_turns':cfg.max_turns}
