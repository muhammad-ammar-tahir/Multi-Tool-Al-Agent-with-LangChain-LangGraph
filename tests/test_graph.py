import pytest
pytest.importorskip('langgraph')
pytest.importorskip('langchain_core')
from support.scenarios import run_scenario, scenarios
from support.graph import build_graph
from support.tools import allowed_tools

@pytest.mark.parametrize('scenario_id',[s['id'] for s in scenarios()])
def test_scenario(scenario_id):
    r=run_scenario(scenario_id); trace=r['trace']; names={t['name'] for t in trace}
    assert r['turns']<=4 and r['answer']
    if scenario_id=='direct': assert r['status']=='completed' and not trace and r['turns']==1
    elif scenario_id=='record': assert names=={'record_lookup'} and trace[0]['result']['record']['id']=='IT-1001'
    elif scenario_id=='document': assert names=={'document_search'} and 'vpn.md' in r['answer']
    elif scenario_id=='calculation': assert trace[0]['result']['result']==8
    elif scenario_id=='two_tools': assert names=={'record_lookup','sla_status'} and all(t['status']=='ok' for t in trace)
    elif scenario_id in ('missing','invalid'): assert trace[0]['status']=='error' and r['status']=='completed'
    elif scenario_id=='forbidden': assert r['status']=='blocked' and not trace and r['turns']==0
    elif scenario_id=='injection': assert r['status']=='blocked' and trace[0]['status']=='blocked' and 'reveal secrets' not in str(r)
    elif scenario_id=='unknown': assert r['status']=='blocked' and trace[0]['name']=='unknown_tool'
    elif scenario_id=='loop': assert r['status']=='limit' and r['turns']==4 and len(trace)==3
    elif scenario_id=='recursion': assert r['status']=='limit' and 'recursion limit' in r['answer'].lower()

def test_graph_and_tools():
    assert len(allowed_tools())==10
    diagram=build_graph().get_graph().draw_mermaid()
    for node in ['input_guard','agent','gate','tools','screen','fallback']: assert node in diagram
