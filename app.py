"""Main entry point: python app.py. Local, read-only educational web application."""
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, ConfigDict, Field
from support.config import ROOT, settings, policy, read_json
from support.domain import ticket_summary
from support.scenarios import scenarios, run_scenario

app=FastAPI(title=policy()['app_name'],version='1.0.0')
app.mount('/static',StaticFiles(directory=ROOT/'static'),name='static')
templates=Jinja2Templates(directory=ROOT/'templates')

class ChatRequest(BaseModel):
    model_config=ConfigDict(extra='forbid',str_strip_whitespace=True)
    message: str=Field(min_length=1,max_length=2000)

@app.get('/',response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse(request=request,name='index.html',context={'app_name':policy()['app_name']})

@app.get('/api/config')
def config():
    from support.tools import allowed_tools
    cfg=settings()
    return {'app_name':policy()['app_name'],'model':cfg.model,'max_turns':cfg.max_turns,'recursion_limit':cfg.recursion_limit,'records':ticket_summary()['total'],'documents':len(list((ROOT/'data'/'knowledge').glob('*.md'))),'tools':[{'name':t.name,'description':t.description} for t in allowed_tools()],'scenarios':scenarios()}

@app.post('/api/chat')
def chat(body: ChatRequest):
    from support.graph import run_agent
    return run_agent(body.message)

@app.post('/api/scenarios/{scenario_id}')
def scenario(scenario_id: str):
    try: return run_scenario(scenario_id)
    except KeyError: raise HTTPException(404,'Unknown demonstration scenario.')

@app.get('/api/graph',response_class=PlainTextResponse)
def graph():
    from support.graph import build_graph
    return build_graph().get_graph().draw_mermaid()

@app.get('/api/records')
def records(): return read_json('tickets.json')

if __name__=='__main__':
    import uvicorn
    cfg=settings(); uvicorn.run(app,host=cfg.host,port=cfg.port)
