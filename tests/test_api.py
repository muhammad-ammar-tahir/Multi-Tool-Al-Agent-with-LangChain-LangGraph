from fastapi.testclient import TestClient
from app import app
import pytest
import importlib.util
client=TestClient(app)

def test_home_static_records():
    assert client.get('/').status_code==200
    assert 'Agent chat' in client.get('/').text
    assert client.get('/static/app.js').status_code==200
    assert len(client.get('/api/records').json())>=8

def test_validation_and_missing_scenario():
    assert client.post('/api/chat',json={'message':' '}).status_code==422
    assert client.post('/api/chat',json={'message':'x','demo':'loop'}).status_code==422
    assert client.post('/api/scenarios/nonexistent').status_code==404

@pytest.mark.skipif(importlib.util.find_spec('langgraph') is None,reason='LangGraph not installed')
def test_agent_endpoints(monkeypatch):
    monkeypatch.setenv('AGENT_MODEL','mock')
    assert len(client.get('/api/config').json()['tools'])==10
    assert client.post('/api/chat',json={'message':'Calculate 2+2'}).json()['trace'][0]['result']['result']==4
    assert client.post('/api/scenarios/loop').json()['status']=='limit'
    assert 'fallback' in client.get('/api/graph').text
