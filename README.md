# SafeDesk AI | Module 7
Read-only synthetic IT support agent. Python 3.10+; no API key. The local mock uses deterministic command routing, not general natural-language reasoning. All data is fictional.

## Run
From this directory: `python -m venv .venv`, activate it (Windows: `.venv\Scripts\activate`; macOS/Linux: `source .venv/bin/activate`), then `pip install -r requirements.txt`. Run `python demo.py` or open `SafeDesk.ipynb` using `jupyter notebook` and Run All. The demo generates actual outputs.json and graph.mmd. No live execution evidence is claimed before running.

## Rubric mapping
- Setup: requirements and eight records, three ordinary knowledge documents plus one injection fixture.
- Tools: ten decorated tools, two explicit Pydantic schemas, bounded AST arithmetic.
- Agent: local bind_tools interface, AIMessage tool calls, ToolNode execution and audit records.
- Graph: custom state, entry guard, agent, guarded ToolNode, conditional edges and fallback.
- Bounds: four model turns; separate recursion-limit demonstration.
- Safety: read-only tools, allowlist, keyword screening and controlled errors. Keyword screening is illustrative, not comprehensive production security.
- Evidence: demo.py covers all eight required scenarios plus extra negative cases; notebook displays results and diagram.

## Example commands
`ticket IT-001`, `document vpn`, `calculate 12*5`, `ticket IT-001 sla high`, `list open`, `device PC-001`, `sla high`, `troubleshoot wifi`, `service vpn`, `hours monday`, `escalate high`.
