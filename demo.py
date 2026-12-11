"""Generate genuine demonstration evidence and the compiled Mermaid diagram."""
import json
from support.config import ROOT
from support.scenarios import scenarios,run_scenario
from support.graph import build_graph

def main():
    output=[]
    for s in scenarios():
        result=run_scenario(s['id']); output.append({'scenario':s, 'result':result})
        print(f"{s['id']:15} {result['status']:10} turns={result['turns']} tools={len(result['trace'])}")
    folder=ROOT/'evidence'; folder.mkdir(exist_ok=True)
    (folder/'scenario_results.json').write_text(json.dumps(output,indent=2,ensure_ascii=False),encoding='utf-8')
    (folder/'compiled_graph.mmd').write_text(build_graph().get_graph().draw_mermaid(),encoding='utf-8')
    print('Saved scenario_results.json and compiled_graph.mmd in evidence/')

if __name__=='__main__': main()
