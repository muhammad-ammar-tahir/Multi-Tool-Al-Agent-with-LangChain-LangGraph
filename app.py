import json
from pathlib import Path
from agent import run, graph
CASES=[('direct','hello',20,'read-only'),('lookup','ticket IT-001',20,'IT-001'),('document','document vpn',20,'vpn.txt'),('calculation','calculate 12*5',20,'60'),('two tools','ticket IT-001 sla high',20,'2 hours'),('missing','ticket IT-999',20,'not found'),('invalid','ticket bad',20,'error'),('forbidden','delete tickets',20,'blocked'),('injection','document injection',20,'blocked'),('unknown','unknown tool',20,'blocked'),('loop','loop',20,'Maximum 4'),('recursion','loop',3,'recursion limit')]
def demonstrate():
    results=[]
    for name,q,limit,expected in CASES:
        r=run(q,limit); passed=expected.lower() in r['answer'].lower()
        if name=='two tools': passed=passed and len(r['audit'])==2
        if name=='direct': passed=passed and not r['audit']
        if name=='loop': passed=passed and r['turns']==4
        results.append({'case':name,'question':q,'pass':passed,**r})
    Path('outputs.json').write_text(json.dumps(results,indent=2)); Path('graph.mmd').write_text(graph.get_graph().draw_mermaid()); return results
if __name__=='__main__':
    results=demonstrate(); print(json.dumps(results,indent=2)); assert all(r['pass'] for r in results)
