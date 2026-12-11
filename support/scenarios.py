from .config import read_json, settings

def scenarios(): return read_json('scenarios.json')

def run_scenario(scenario_id):
    row=next((s for s in scenarios() if s['id']==scenario_id),None)
    if row is None: raise KeyError(scenario_id)
    from .graph import run_agent
    cfg=settings().model_copy(update={'model':'mock','max_turns':4,'recursion_limit':24})
    return run_agent(row['question'],cfg,demo=row.get('demo'),recursion_limit=row.get('recursion_limit'))
