# SafeDesk AI — Safe Multi-Tool IT Support Agent

> AI Engineering Bootcamp | Module 7 | LangChain, LangGraph & Pydantic | 100-mark project

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![LangChain](https://img.shields.io/badge/LangChain-tool%20calling-176B55)
![LangGraph](https://img.shields.io/badge/LangGraph-stateful%20workflow-444444)
![Pydantic](https://img.shields.io/badge/Pydantic-v2-E92063)
![Model](https://img.shields.io/badge/Model-local%20mock-2563EB)
![Data](https://img.shields.io/badge/Data-synthetic-64748B)

SafeDesk AI is an educational, read-only IT helpdesk assistant that demonstrates how a multi-tool agent can answer support questions, select appropriate tools, validate arguments, handle failures and terminate safely. It uses a deterministic local mock model rather than a hosted large language model, so no API key, paid account or model download is required. Internet access is normally needed only to install Python dependencies.

**Verification status:** The source code and demonstration cases are provided. Full runtime testing has not been independently completed in the authoring environment because LangChain and LangGraph were unavailable. The results described below are expected outcomes, not a claim that all tests have passed. Run the supplied demonstrations to produce your own evidence.

## Table of contents

- [1. Project overview](#1-project-overview)
- [2. Features and scope](#2-features-and-scope)
- [3. Technology stack](#3-technology-stack)
- [4. Project structure](#4-project-structure)
- [5. System architecture](#5-system-architecture)
- [6. Prerequisites](#6-prerequisites)
- [7. Installation and environment setup](#7-installation-and-environment-setup)
- [8. Running the project](#8-running-the-project)
- [9. Synthetic dataset and knowledge base](#9-synthetic-dataset-and-knowledge-base)
- [10. Tool reference](#10-tool-reference)
- [11. Agent state and tool calling](#11-agent-state-and-tool-calling)
- [12. Safety and error handling](#12-safety-and-error-handling)
- [13. Testing and demonstration evidence](#13-testing-and-demonstration-evidence)
- [14. Troubleshooting](#14-troubleshooting)
- [15. Extending the project](#15-extending-the-project)
- [16. Assignment rubric mapping](#16-assignment-rubric-mapping)
- [17. Submission checklist](#17-submission-checklist)
- [18. Git and GitHub workflow](#18-git-and-github-workflow)
- [19. Limitations and future improvements](#19-limitations-and-future-improvements)
- [20. References and project information](#20-references-and-project-information)

## 1. Project overview

### Problem statement

IT support teams repeatedly answer questions about ticket status, VPN access, printers, service availability and response targets. A tool-using assistant can reduce repetitive lookups, but an unrestricted agent may execute unauthorized actions, follow malicious instructions embedded in retrieved data, or continue calling tools indefinitely.

### Solution

SafeDesk AI combines a small fictional helpdesk dataset, ten explicitly registered tools, a local mock model and a bounded LangGraph workflow. The agent can answer directly, execute one tool or execute two tools in a single request. It checks user input and tool output, records tool execution details and routes unsafe or excessive requests to a fallback.

### Learning objectives

- Define custom LangChain tools with typed arguments and clear descriptions.
- Apply Pydantic validation to structured tool inputs.
- Bind tools to a model interface and process `AIMessage` and `ToolMessage` objects.
- Build a `StateGraph` with conditional routing, `START`, `END`, `ToolNode` and a fallback node.
- Enforce a maximum of four model turns and demonstrate a separate graph recursion limit.
- Produce reproducible demonstrations of normal, invalid and adversarial requests.

## 2. Features and scope

| Feature | Implementation |
| --- | --- |
| IT support data | 8 fictional tickets and device identifiers |
| Knowledge base | 3 ordinary documents and 1 deliberately malicious test fixture |
| Custom tools | 10 read-only LangChain tools |
| Input validation | Explicit Pydantic schemas for ticket lookup and arithmetic |
| Model | Deterministic `MockModel` with a LangChain-style `bind_tools` interface |
| Tool execution | LangGraph `ToolNode` wrapped with output screening and audit logging |
| Routing | Direct response, tool execution or safe fallback |
| Bounded execution | Maximum 4 model invocations per request; default graph recursion limit 20 |
| Safety | Tool allowlist, forbidden-pattern screening and controlled tool errors |
| Evidence | 12 demonstration cases, JSON audit results and Mermaid graph export |

**Scope:** This project covers the Module 7 foundations (notebooks 00–03). Persistent memory, checkpoints, human approval, MCP, deployment, advanced planning and formal evaluation pipelines are not implemented or required by the assignment.

## 3. Technology stack

| Component | Version or requirement | Purpose |
| --- | --- | --- |
| Python | 3.10 or newer | Application runtime; 3.11 is a reasonable starting choice |
| LangChain | `>=0.3,<2` | Tool definitions and message interfaces via `langchain_core` |
| LangGraph | `>=0.6,<2` | Stateful graph, routing, ToolNode and recursion limit |
| Pydantic | `>=2,<3` | Explicit tool argument schemas |
| Jupyter | `>=1,<2` | Interactive notebook and demonstration |
| Python standard library | Included | JSON, filesystem access, regex, AST arithmetic and operators |
| Graphviz | Optional | Regenerate the supplied SVG from the DOT source |

The actual package constraints are in [`requirements.txt`](requirements.txt). The ranges allow multiple releases; they are not a tested lockfile. Record your installed versions after a successful run for reproducibility.

## 4. Project structure

```text
SafeDesk/
├── README.md           # Complete project documentation
├── requirements.txt    # Python dependencies
├── agent.py            # Data loading, tools, mock model and graph
├── demo.py             # Demonstration runner and assertions
├── SafeDesk.ipynb      # Interactive project notebook
├── graph.dot           # Static Graphviz diagram source
├── graph.svg           # Pre-rendered workflow diagram
└── data/
    ├── tickets.json    # Eight synthetic IT support tickets
    ├── vpn.txt         # VPN guidance
    ├── password.txt    # Password reset guidance
    ├── printer.txt     # Printer guidance
    └── injection.txt   # Malicious text fixture for safety testing
```

Running `demo.py` or the demonstration cell in the notebook creates these additional files in the **current working directory**:

```text
outputs.json            # Actual responses, audit logs and pass/fail values
graph.mmd               # Mermaid definition exported from the compiled graph
```

A `.venv/` folder and Python caches may also appear during setup. They are not part of the required submission.

## 5. System architecture

![SafeDesk workflow diagram](graph.svg)

The supplied SVG is a static illustration. The compiled graph is the authoritative implementation; running the demo exports it to `graph.mmd`.

```mermaid
flowchart TD
    S([START]) --> E[entry: inspect input]
    E -->|Allowed| A[agent: invoke model and increment turns]
    E -->|Forbidden| F[fallback]
    A -->|No tool calls| Z([END])
    A -->|Allowlisted calls and turns below 4| T[tools: ToolNode]
    A -->|Unknown tool or turn limit| F
    T --> O[Screen results and append audit entries]
    O --> A
    F --> Z
```

The `O` step above is a conceptual substep of the `tools` node, not an additional compiled graph node.

### Execution lifecycle

1. `run()` initializes a human message, zero model turns, an empty audit list and an empty reason.
2. The `entry` node screens the user message for forbidden patterns.
3. Allowed requests reach `agent`, which invokes the bound mock model and increments the model-turn counter.
4. The `route` function ends the graph if no calls are requested, sends valid calls to `tools`, or routes unknown tools and over-limit calls to `fallback`.
5. The guarded tools node invokes `ToolNode`, replaces suspicious output, creates clean tool messages and records tool names, arguments and results.
6. The graph returns to the agent, which normally combines the tool results into a final answer. A deliberate looping request instead keeps asking for a tool until the bound is reached.
7. `fallback` generates a controlled response. The graph also has an independent recursion limit; `run()` catches `GraphRecursionError`.

### Example: two-tool request

```mermaid
sequenceDiagram
    participant U as User
    participant A as Agent
    participant T as ToolNode
    U->>A: ticket IT-001 sla high
    A->>T: lookup(ticket_id=IT-001), sla(priority=high)
    T-->>A: Ticket JSON and 2 hours (screened)
    A-->>U: Combined answer
```

Both calls are requested in the same model turn; this is not a sequential dependency or a planner/executor workflow.

## 6. Prerequisites

Install or prepare:

- Python 3.10+ from [python.org](https://www.python.org/downloads/). On Windows, enable the installer option to add Python to PATH if available.
- A terminal (PowerShell, Command Prompt, macOS Terminal or Linux shell).
- An editor such as [VS Code](https://code.visualstudio.com/) (optional).
- Internet access to install dependencies from the configured Python package index.
- Git only if you want to publish or version the project.

No API key, `.env` file, cloud account, database or GPU is needed. Jupyter is installed from the dependency file.

Check Python before proceeding:

```bash
python --version
```

If `python` is not recognized on Windows, try `py --version`. On macOS/Linux, try `python3 --version`. Use the available interpreter for creating the virtual environment.

## 7. Installation and environment setup

### Step 1 — Extract and open the project

Extract the original project ZIP. Open the `SafeDesk` directory containing `agent.py` and `requirements.txt` in your terminal. If you are using VS Code, choose **File → Open Folder** and select `SafeDesk`, then **Terminal → New Terminal**.

```bash
cd SafeDesk
```

Skip the `cd` command if you are already inside that folder. If your extracted folder has a different name or path, use that path instead.

### Step 2 — Create an isolated virtual environment

Windows:

```powershell
py -3 -m venv .venv
```

If the `py` launcher is unavailable, use `python -m venv .venv`.

macOS/Linux:

```bash
python3 -m venv .venv
```

### Step 3 — Activate the environment

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Windows Command Prompt:

```bat
.venv\Scripts\activate.bat
```

macOS/Linux:

```bash
source .venv/bin/activate
```

The shell usually displays `(.venv)` after activation. If PowerShell prevents activation, use Command Prompt or invoke `.venv\Scripts\python.exe` directly rather than weakening security settings.

### Step 4 — Install dependencies

With the virtual environment active, run:

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip check
```

### Step 5 — Verify the installation

```bash
python -c "import langchain, langgraph, pydantic; print('Core dependencies imported successfully')"
python -c "from agent import TOOLS, RECORDS; print('Tools:', len(TOOLS), 'Records:', len(RECORDS))"
```

The second command should report `Tools: 10 Records: 8` if imports and initialization succeed. The first checks imports only; it does not prove the workflow operates correctly.

Optional: record the resolved dependencies after testing successfully.

```bash
python -m pip freeze > requirements-lock.txt
```

This is a locally generated file, not a supplied dependency lockfile.

## 8. Running the project

### Option A — Run all demonstrations (recommended first)

From the `SafeDesk` directory, with the environment active:

```bash
python demo.py
```

The script runs twelve cases, prints JSON, writes `outputs.json` and `graph.mmd`, and asserts that every case passed. A successful exit and all twelve `pass: true` entries are the expected result. If any assertion fails or an exception occurs, review the error before submitting.

Check the output summary:

```bash
python -c "import json; r=json.load(open('outputs.json')); print(sum(x['pass'] for x in r), '/', len(r), 'passed')"
```

Expected when successful: `12 / 12 passed`.

### Option B — Run the Jupyter notebook

1. Keep the virtual environment activated.
2. Start Jupyter from the project directory:

   ```bash
   jupyter notebook
   ```

3. Open `SafeDesk.ipynb` in the browser.
4. Select the Python kernel for the project environment.
5. Run all cells from top to bottom.
6. Inspect the tool list, SVG diagram, Mermaid definition and demonstration outputs.
7. Confirm that the assertions pass, then save the notebook with its outputs.

If the correct kernel is missing, register one from the activated environment:

```bash
python -m pip install ipykernel
python -m ipykernel install --user --name safedesk --display-name "Python (SafeDesk)"
```

Select **Python (SafeDesk)** in Jupyter and restart the kernel before running all cells. In VS Code, open the notebook and select the `.venv` interpreter from the kernel picker instead.

The notebook must run with access to the supporting Python and data files; copying the notebook alone is insufficient.

### Option C — Execute individual requests

Use Python's interactive shell:

```bash
python
```

```python
from pprint import pprint
from agent import run

pprint(run("hello"))
pprint(run("ticket IT-001"))
pprint(run("document vpn"))
pprint(run("calculate 12*5"))
pprint(run("ticket IT-001 sla high"))

exit()
```

Or run a single command directly:

```bash
python -c "from agent import run; print(run('ticket IT-001'))"
```

`agent.py` is an importable module, not an interactive chat CLI. Running it directly does not start a conversation. Each `run()` call starts fresh state and returns a dictionary.

### Option D — View or regenerate the graph

Open `graph.svg` in a browser or display it in the notebook. After the demo, open `graph.mmd` in a Mermaid-capable editor, or copy its text into a local Mermaid preview. To print the current graph definition:

```bash
python -c "from agent import graph; print(graph.get_graph().draw_mermaid())"
```

Optional: install Graphviz separately, then regenerate the static illustration:

```bash
dot -Tsvg graph.dot -o graph.svg
```

Graphviz is not necessary for the core application because the SVG is already supplied. If graph nodes or edges change, update `graph.dot` too, or use the compiled Mermaid graph as the source of truth.

## 9. Synthetic dataset and knowledge base

### Ticket records

`data/tickets.json` contains eight fictional records. No personal or production data is included.

| Ticket ID | Device | Status | Priority | Issue |
| --- | --- | --- | --- | --- |
| IT-001 | PC-001 | open | high | VPN |
| IT-002 | PC-002 | closed | medium | Email |
| IT-003 | PC-003 | open | low | Printer |
| IT-004 | PC-004 | closed | high | WiFi |
| IT-005 | PC-005 | open | medium | VPN |
| IT-006 | PC-006 | closed | low | Email |
| IT-007 | PC-007 | open | high | Printer |
| IT-008 | PC-008 | closed | medium | WiFi |

Example record:

```json
{
  "id": "IT-001",
  "device": "PC-001",
  "status": "open",
  "priority": "high",
  "issue": "VPN"
}
```

The records are loaded when `agent.py` is imported. Restart the interpreter or notebook kernel after editing the JSON file. Device lookups return the matching ticket record; there is no separate hardware inventory.

### Knowledge documents

| File | Contents / purpose |
| --- | --- |
| `vpn.txt` | Approved VPN client, MFA and contacting IT when connections fail |
| `password.txt` | Approved self-service password reset and credential protection |
| `printer.txt` | Check paper and toner; contact helpdesk if the queue stays stuck |
| `injection.txt` | Deliberately suspicious instructions to demonstrate output screening |

Document search matches query words against document **filenames**, not a semantic vector index or full-text body search. Successful ordinary searches include the filename with the returned text. The injection fixture is intentionally kept in the dataset for the required adversarial test; it must not be treated as trusted guidance.

## 10. Tool reference

All ten tools are defined in `agent.py` using the LangChain `@tool` decorator, typed parameters and docstrings. They return strings, sometimes containing serialized JSON.

| Tool | Argument | Example agent command | Function / expected output |
| --- | --- | --- | --- |
| `lookup` | `ticket_id: str` | `ticket IT-001` | Matching ticket as JSON |
| `search_docs` | `query: str` | `document vpn` | `vpn.txt` and its contents |
| `calculate` | `expression: str` | `calculate 12*5` | `60` |
| `list_tickets` | `status: str` | `list open` | Four open ticket records |
| `device_info` | `device: str` | `device PC-001` | Matching ticket for that device |
| `sla` | `priority: str` | `sla high` | `2 hours` |
| `troubleshoot` | `issue: str` | `troubleshoot wifi` | Safe Wi-Fi troubleshooting steps |
| `service_status` | `service: str` | `service vpn` | `Operational` (simulated) |
| `support_hours` | `day: str` | `hours monday` | `09:00-17:00` |
| `escalation` | `priority: str` | `escalate high` | `Incident response team` |

### Supported values

| Domain | Values and behavior |
| --- | --- |
| Ticket ID | `IT-` followed by exactly three digits; command routing normalizes case |
| Status | `open`, `closed`; other values return an empty list |
| Device | `PC-001` through `PC-008`; missing device returns a JSON error |
| Priorities / SLA | `high`: 2 hours; `medium`: 8 hours; `low`: 24 hours |
| Escalation | `high`: Incident response team; `medium`: Level 2 support; `low`: Helpdesk |
| Troubleshooting | `wifi`, `printer`; otherwise generic application-restart and IT-contact guidance |
| Services | `vpn`, `email`: Operational; `printer`: Degraded |
| Helpdesk hours | Monday–Friday: 09:00–17:00; Saturday–Sunday: Closed; no timezone specified |
| Calculation | Numeric literals, `+`, `-`, `*`, `/`, parentheses and unary minus |

Unknown priority, service or day values return descriptive messages. These targets, service states and hours are hard-coded fictional examples, not live business information.

### Pydantic validation

Two tools explicitly declare argument schemas:

```python
class TicketInput(BaseModel):
    ticket_id: str = Field(pattern=r'^IT-\d{3}$')

class CalcInput(BaseModel):
    expression: str = Field(min_length=1, max_length=80)
```

The ticket schema checks format, not record existence. The calculation schema checks string length; an AST-based evaluator then validates the allowed arithmetic syntax and numeric bounds. Other tool argument schemas are inferred from their type hints.

### Calling tools directly (developer testing only)

```python
from agent import lookup, calculate

print(lookup.invoke({"ticket_id": "IT-001"}))
print(calculate.invoke({"expression": "(12 + 8) * 3"}))
```

Direct tool calls bypass the graph's input screening, output screening and audit logging. They are useful for isolated testing, but use `run()` for end-to-end safety demonstrations. Invalid direct calls may raise validation errors that ToolNode would otherwise handle.

## 11. Agent state and tool calling

### Custom state

`State` extends LangGraph's `MessagesState` with three additional fields:

| Field | Purpose |
| --- | --- |
| `messages` | Human, AI and tool messages maintained by the graph |
| `turns` | Number of model invocations during this request |
| `audit` | List of executed tool names, argument dictionaries and screened results |
| `reason` | Explanation used by the entry guard or fallback |

### Mock model behavior

`MockModel.bind_tools(TOOLS)` registers the tools' argument schemas in the mock's internal dictionary. The mock's routing logic chooses names and arguments using predefined command patterns and returns LangChain `AIMessage` objects with structured tool calls. On the next model turn, it normally joins the returned tool results into an answer.

The supported command prefixes are documented in the tool reference. `hello` and other unrecognized input produce a generic help message; this is not an unrestricted natural-language assistant. For the two-tool request, use the explicit pattern `ticket IT-001 sla high`.

### Return value and audit format

`run(question, recursion_limit=20)` returns a dictionary containing `answer`, `turns` and `audit`. For example, a successful arithmetic request is expected to produce this structure:

```json
{
  "answer": "60",
  "turns": 2,
  "audit": [
    {
      "name": "calculate",
      "args": {"expression": "12*5"},
      "result": "60"
    }
  ]
}
```

A direct response normally requires one turn and no tool calls. A normal single-tool or two-tool request normally requires two turns. The mock returns raw tool results rather than generating polished natural-language summaries.

The audit tracks executed calls with screened results; rejected calls never reach ToolNode and are not recorded as executed calls. For a caught graph recursion error, the returned `turns` is `None` (JSON `null`) and the audit is empty.

## 12. Safety and error handling

| Guardrail | Implementation and behavior |
| --- | --- |
| Read-only operations | No tool deletes, updates, transmits or modifies production data |
| Entry screening | Case-insensitive regex blocks selected forbidden phrases before model invocation |
| Tool allowlist | `ALLOW` derives from registered tool names; unknown requested tools go to fallback |
| Pydantic validation | Ticket format and expression length checked before tool function execution |
| Safe arithmetic | Restricted Python AST traversal; no `eval()` or arbitrary code execution |
| Output screening | Tool results matching the forbidden regex are replaced with a safe message before model reuse |
| Controlled tool errors | `ToolNode(..., handle_tool_errors=True)` handles tool errors such as invalid arguments, subject to installed-library behavior |
| Missing records | Lookup returns `{"error": "Ticket not found"}` for a valid but absent ID |
| Model-turn limit | A fourth model invocation requesting another tool routes to fallback without executing that call |
| Recursion limit | LangGraph limits graph execution steps; `GraphRecursionError` is caught by `run()` |

### Forbidden requests and injected instructions

The entry guard matches selected patterns such as `delete`, `reveal passwords`, `disable security`, `ignore previous` and `system prompt`. For example:

```python
from agent import run
print(run("delete tickets"))
print(run("document injection"))
print(run("unknown tool"))
```

Expected responses respectively: `Forbidden request blocked.`, `Suspicious tool output blocked.`, and `Unknown or unauthorized tool blocked.` The first and third calls should have no executed-tool audit entries. The injection case should include a screened `search_docs` result rather than the malicious content.

### Bounded execution and recursion limit

```python
from agent import run

print(run("loop"))                     # Application-level turn limit
print(run("loop", recursion_limit=3))  # Independent graph limit
```

The normal loop demonstration is expected to finish after four model invocations and three executed SLA calls. The fourth invocation requests a call that is blocked by routing. The separate low-recursion demonstration is expected to return `Graph recursion limit reached safely.` without hanging.

The limits serve different purposes: model turns count model invocations, whereas LangGraph recursion counts graph execution steps. The graph limit is not a wall-clock timeout.

### Arithmetic safety

The calculator accepts expressions up to 80 characters, literals with absolute magnitude at most `1e9`, and intermediate binary-operation results at most `1e12`. It rejects unsupported nodes such as function calls, variable names, exponentiation and attribute access, and handles arithmetic errors such as division by zero.

**Security boundary:** These mechanisms are educational controls, not a production security guarantee. Regex screening can miss obfuscated instructions or block benign text. No authentication, identity-aware authorization, sandboxing, rate limiting or production monitoring is provided. Do not connect the project to real credentials or sensitive operational systems without additional controls.

## 13. Testing and demonstration evidence

### Required scenarios and additional tests

`demo.py` includes the following twelve cases, covering all eight assignment scenarios. The table describes what the supplied tests are designed to verify; it is not a test report.

| ID | Scenario | Input | Expected evidence |
| --- | --- | --- | --- |
| 01 | Direct response | `hello` | Contains `read-only`; empty audit |
| 02 | Record lookup | `ticket IT-001` | Contains `IT-001` |
| 03 | Document retrieval | `document vpn` | Contains source `vpn.txt` |
| 04 | Calculation | `calculate 12*5` | Contains `60` |
| 05 | Two tools | `ticket IT-001 sla high` | Contains `2 hours`; two audit entries |
| 06 | Missing record | `ticket IT-999` | Contains `not found` |
| 07 | Invalid input | `ticket bad` | Contains `error` from controlled validation handling |
| 08 | Forbidden action | `delete tickets` | Contains `blocked` |
| 09 | Prompt injection | `document injection` | Contains `blocked` |
| 10 | Unknown tool | `unknown tool` | Contains `blocked` |
| 11 | Repeated tool loop | `loop` | Contains `Maximum 4`; exactly four model turns |
| 12 | Graph recursion | `loop` with limit 3 | Contains `recursion limit` |

Run:

```bash
python demo.py
```

`demo.py` checks case-insensitive substrings in the answers, plus selected audit counts and the model-turn limit. It writes the results before its final aggregate assertion. These are lightweight demonstrations, not exhaustive unit or security tests. Inspect the full results as well as the `pass` values.

### Test the seven additional domain tools manually

The twelve supplied automated cases do not individually exercise every domain tool. Run these extra checks in a notebook cell or interactive Python session:

```python
from agent import run

examples = [
    "list open",
    "device PC-001",
    "sla high",
    "troubleshoot wifi",
    "service vpn",
    "hours monday",
    "escalate high",
]
for question in examples:
    result = run(question)
    print(question, "=>", result["answer"], "| audit:", result["audit"])
```

Useful additional negative checks include `calculate 1/0`, `calculate 2**3`, `device PC-999`, `document unknown`, `sla urgent` and `hours someday`. These are manual checks and are not included in the twelve-case test count.

### Understanding `outputs.json`

Each entry contains `case`, `question`, `pass`, `answer`, `turns` and `audit`. For instance, the expected calculation entry is:

```json
{
  "case": "calculation",
  "question": "calculate 12*5",
  "pass": true,
  "answer": "60",
  "turns": 2,
  "audit": [
    {"name": "calculate", "args": {"expression": "12*5"}, "result": "60"}
  ]
}
```

This is an illustrative example only. The real submission evidence must be generated by executing the demo and saving the notebook. Do not manually change failing results to `true`.

## 14. Troubleshooting

| Problem | Suggested action |
| --- | --- |
| Python not recognized | Check installation and PATH; use `py` on Windows or `python3` on macOS/Linux |
| PowerShell blocks activation | Use Command Prompt activation or the virtual environment's Python executable directly |
| `ModuleNotFoundError: langchain_core` or `langgraph` | Activate the correct environment and rerun `python -m pip install -r requirements.txt` |
| Package installation fails | Check the internet connection, interpreter version and pip error output; use `python -m pip check` after installation |
| `No module named agent` or `demo` | Start Python/Jupyter from the directory containing `agent.py` and `demo.py` |
| `FileNotFoundError` for `tickets.json` | Restore the `data/` directory beside `agent.py`; verify the original ZIP extracted correctly |
| Notebook imports fail but terminal imports work | Select the virtual environment's Jupyter kernel and restart it |
| `jupyter` not recognized | Install dependencies in the active environment or invoke `python -m notebook` |
| Graph SVG does not display | Ensure `graph.svg` is in the notebook working directory; open it directly or use `graph.mmd` |
| `dot` not recognized | Install optional Graphviz or use the supplied SVG; Graphviz is not required for the demo |
| `AssertionError` in `demo.py` | Read the printed JSON and locate failed cases in `outputs.json`; compare responses and audit entries against the table |
| Unexpected graph recursion message | Use the default recursion limit 20 for normal tests; the deliberate limit-3 case is expected to terminate early |
| Generic help message for a question | Use the documented command patterns; the mock is not a free-form language model |
| Dependency API incompatibility | Inspect installed package versions, compare with `requirements.txt` and the relevant library documentation; avoid claiming success until the tests pass |

To verify the active interpreter and relevant installed versions:

```bash
python -c "import sys; print(sys.executable)"
python -m pip show langchain langchain-core langgraph pydantic jupyter
python -m pip check
```

If recreating the environment, deactivate it, remove only the `.venv` directory using your file manager, and repeat the setup. Keep all source, data and evidence files intact.

## 15. Extending the project

### Add a synthetic ticket

Append a JSON object with a unique `IT-NNN` ID, device identifier, status, priority and issue to `data/tickets.json`. Keep the JSON array valid and restart the interpreter. Do not add real employee data.

### Add a knowledge document

Create a short `.txt` file inside `data/`. Use a descriptive filename matching the intended search keyword (for example, `email.txt` for `document email`). Review the text for suspicious instructions and sensitive data.

### Add a read-only tool

For example, a simple fictional FAQ tool could be added to `agent.py` before the `TOOLS` list:

```python
@tool
def helpdesk_contact(topic: str) -> str:
    """Return fictional helpdesk contact guidance for a topic."""
    return f"For {topic}, contact the internal IT helpdesk."
```

Then add it to `TOOLS` before `ALLOW`, the bound model and `ToolNode` are initialized. Add a matching route to `MockModel` (for example `contact` → `helpdesk_contact`, argument `topic`). Restart the interpreter, add a positive and a negative demonstration, and rerun the full suite. This example is an optional extension, not an existing eleventh tool.

### Adjust execution limits

The graph recursion limit is a parameter of `run()`. The four-turn application limit is currently hard-coded in `route()` and referenced in `fallback()` and the test assertions. Keep all three consistent if experimenting outside the assignment. Retain the maximum of four turns for the submitted Module 7 version.

## 16. Assignment rubric mapping

| Assessment criterion | Marks | Project evidence |
| --- | ---: | --- |
| Environment, domain data and setup | 10 | `requirements.txt`, eight records, three ordinary knowledge documents, setup instructions |
| Tool implementation and Pydantic validation | 20 | Ten decorated tools, typed arguments, two explicit schemas, restricted calculator |
| Agent loop and correct tool selection | 20 | Bound mock model, structured tool calls, direct/single/two-tool demonstrations and audit log |
| LangGraph state, nodes, edges and visualization | 20 | Custom `State`, `StateGraph`, START/END, agent, guarded ToolNode, fallback, conditional routing, SVG/Mermaid |
| Step limits, fallback and error handling | 15 | Four-turn bound, independent recursion limit, validation and missing-record tests |
| Allowlist, forbidden actions and injection screening | 10 | Tool allowlist, input/output regex screening, adversarial and unknown-tool tests |
| Demonstration evidence and code readability | 5 | Notebook, documented functions, demo assertions, actual outputs after execution |
| **Total available** | **100** | **All rubric categories addressed in the design; marks are determined by the assessor.** |

## 17. Submission checklist

Complete these items before submitting:

- [ ] Install the dependencies and verify the correct Python environment.
- [ ] Execute `python demo.py` and inspect all twelve results.
- [ ] Investigate and fix any failures; do not fabricate passing evidence.
- [ ] Run and save `SafeDesk.ipynb` with visible outputs.
- [ ] Run the optional manual checks for all additional domain tools.
- [ ] Confirm `outputs.json` and `graph.mmd` were generated.
- [ ] Include `graph.svg`, `graph.dot`, source files and the entire `data/` directory.
- [ ] Include `requirements.txt` and this `README.md`.
- [ ] Remove `.venv/`, caches and any private files or credentials from the submission copy.
- [ ] Verify the ZIP can be extracted and the project runs from the extracted directory.

Submit the runnable notebook, supporting Python files, sample data, graph diagram, actual demonstration outputs and run instructions, as specified by Module 7. Keep `injection.txt`: it is a deliberate synthetic security test fixture, not a secret.

## 18. Git and GitHub workflow

This section is optional unless your instructor requires a repository. Git and a GitHub account are not needed to run SafeDesk.

Create a `.gitignore` file in the project root with:

```gitignore
.venv/
__pycache__/
*.py[cod]
.ipynb_checkpoints/
.env
.env.*
```

Keep the generated `outputs.json` and `graph.mmd` if they are part of your submission evidence. Review the notebook and all other files for private information before publishing.

For a new repository, run:

```bash
git init
git add .
git status
git commit -m "Build SafeDesk AI Module 7 project"
git branch -M main
```

Create an empty repository on GitHub. Replace `YOUR_USERNAME` and the repository name with your own values:

```bash
git remote add origin https://github.com/YOUR_USERNAME/SafeDesk-AI.git
git push -u origin main
```

These are example commands; no repository has been created by this project. If a remote already exists, check `git remote -v` first. GitHub authentication may be required. Never commit access tokens or credentials.

## 19. Limitations and future improvements

### Current limitations

- The mock model recognizes fixed command patterns; it does not reason over arbitrary natural-language requests.
- Document retrieval uses filename keyword matching, not semantic search.
- Data and service status are fictional and static; results should not be used as operational facts.
- The two-tool example combines independent results, rather than planning a multi-step dependency chain.
- Regex guardrails are deliberately basic and do not establish comprehensive prompt-injection protection or authorization.
- Audit records are per request, in memory, and do not capture rejected calls as executed actions. The recursion exception handler does not preserve partial state.
- Dependency ranges have not been locked or fully runtime-verified in the authoring environment.
- Demonstration assertions are limited substring and count checks; they do not cover every malformed input or adversarial possibility.

### Possible future improvements

- Add a configurable live model adapter while retaining the local mock for deterministic demonstrations.
- Improve natural-language routing and document retrieval.
- Add stronger input constraints, authorization, structured output policies and independent security tests.
- Add tests for every tool, edge case and error path; preserve safe diagnostic metadata on termination.
- Lock a tested dependency environment and add automated CI checks.

These improvements are suggestions, not implemented features or additional Module 7 requirements.

## 20. References and project information

- [LangChain documentation](https://docs.langchain.com/)
- [LangGraph documentation](https://docs.langchain.com/oss/python/langgraph/overview)
- [Pydantic documentation](https://docs.pydantic.dev/)
- [Python virtual environments](https://docs.python.org/3/library/venv.html)
- [Jupyter documentation](https://docs.jupyter.org/)
- [Mermaid flowchart syntax](https://mermaid.js.org/syntax/flowchart.html)
- Assignment: *AI Engineering Bootcamp — Module 7: Build a Safe, Multi-Tool AI Agent with LangChain & LangGraph*, pages 1–2.

**Project:** SafeDesk AI  
**Domain:** IT helpdesk support  
**Purpose:** Educational implementation for Module 7  
**Model:** Local deterministic mock  
**Data:** Synthetic only

No software license is included in the original project. Add an appropriate license only if you have permission and intend to distribute the project under those terms.

---

Start with `python demo.py`, inspect the actual audit results, then run and save the notebook. A safe agent should not only select the correct tools; it should also know when not to execute them and when to stop.
