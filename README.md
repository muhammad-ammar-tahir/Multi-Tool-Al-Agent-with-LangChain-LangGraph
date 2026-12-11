# Relay — Safe Multi-Tool IT Support Agent

A local, read-only IT service desk assistant built for **AI Engineering Bootcamp, Module 7: Build a Safe, Multi-Tool AI Agent with LangChain & LangGraph (100 marks)**. Relay provides a responsive HTML/Tailwind CSS/JavaScript frontend, a FastAPI backend, a LangGraph tool-calling workflow, synthetic support data, and a repeatable safety lab.

## 1. Quick start

Requirements: Python 3.11 or 3.12 recommended, pip, and a modern browser. Internet is needed for the initial dependency installation and optional Tailwind browser CDN; the included CSS provides a usable offline layout. No API key is required in mock mode. Run commands from the directory containing `app.py`.

```bash
python -m venv .venv
```

Activate your environment:

```powershell
# Windows PowerShell
.venv\Scripts\Activate.ps1
Copy-Item .env.example .env
```

```bash
# macOS / Linux
source .venv/bin/activate
cp .env.example .env
```

```bash
python -m pip install -r requirements.txt
python app.py
```

Open **http://127.0.0.1:8000**. Stop with Ctrl+C. Interactive API documentation: http://127.0.0.1:8000/docs. If your PowerShell execution policy blocks activation, run `.venv\Scripts\python.exe -m pip install -r requirements.txt` and `.venv\Scripts\python.exe app.py` directly instead.

### Optional: live OpenAI model

Set the following in your local `.env` file (never commit or share it):

```dotenv
AGENT_MODEL=openai
OPENAI_API_KEY=your_own_key_here
OPENAI_MODEL=gpt-4.1-mini
```

Choose a tool-calling model available to your account. Restart `app.py`. The ordinary chat uses the selected model. The Safety Lab deliberately uses the deterministic mock model for reproducible grading. Live requests require internet and can incur API charges. A missing/invalid key, timeout or provider error produces a safe error response rather than unlimited retries.

## 2. Dependencies and libraries

| Library | Purpose |
| --- | --- |
| Python | Application runtime; standard library handles JSON, regular expressions, AST arithmetic, paths, logging and timing |
| FastAPI | HTTP routes, request validation and interactive OpenAPI documentation |
| Uvicorn | Local ASGI server |
| Jinja2 | HTML page rendering |
| LangChain / langchain-core | `@tool`, Pydantic tool schemas, `AIMessage`, `HumanMessage`, `ToolMessage`, tool binding |
| LangGraph | `StateGraph`, `START`, `END`, `ToolNode`, reducers, conditional routes, recursion protection |
| langchain-openai | Optional live `ChatOpenAI` adapter |
| Pydantic | Typed request, settings and tool-argument validation |
| python-dotenv | Loads local environment variables |
| HTML5 | Semantic dashboard structure and accessible form controls |
| Tailwind CSS 4 browser CDN | Utility styling; no Node build step required in the educational version |
| CSS / vanilla JavaScript | Responsive layout and offline stylesheet, fetch calls, safe DOM rendering, trace and scenario views |
| pytest, httpx | Development tests and FastAPI TestClient |
| nbformat, nbclient, ipykernel | Notebook creation/execution |
| Graphviz (optional system tool) | Regenerate the included design SVG using `dot -Tsvg static/graph.dot -o static/graph.svg` |

Version ranges are declared in `requirements.txt` and `requirements-dev.txt`. They target compatible major versions; a fully resolved lockfile was not generated because package installation was unavailable in the build environment. After successfully installing on your machine, use `python -m pip freeze > requirements-lock.txt` to record your exact environment.

## 3. Project structure

```text
safe-support/
├── app.py                     # Main application entry point and routes
├── demo.py                    # Run all assessment scenarios and export evidence
├── module7_demo.ipynb          # Runnable assessment notebook
├── requirements.txt
├── requirements-dev.txt
├── .env.example
├── .gitignore
├── README.md
├── support/
│   ├── config.py              # Environment settings and data loading
│   ├── domain.py              # Pure domain functions and validation schemas
│   ├── tools.py               # LangChain tool adapters
│   ├── mock.py                # Deterministic local model adapter
│   ├── safety.py              # Guardrail matching and result normalization
│   ├── graph.py               # StateGraph, ToolNode and bounded execution
│   └── scenarios.py           # Config-driven isolated demonstrations
├── data/
│   ├── tickets.json           # 10 synthetic tickets
│   ├── assets.json            # 10 linked synthetic assets
│   ├── policy.json            # Allowlist, prompts, SLA targets, service and team data
│   ├── scenarios.json         # Demonstration inputs and expectations
│   └── knowledge/             # Four source Markdown documents
├── templates/index.html       # Responsive dashboard
├── static/
│   ├── style.css              # Layout, accessibility and offline styling
│   ├── app.js                 # Dynamic frontend / API integration
│   ├── graph.dot              # Editable diagram source
│   └── graph.svg              # Included graph design diagram
├── tests/
│   ├── test_domain.py
│   ├── test_graph.py
│   ├── test_api.py
│   └── fixtures/injection.md  # Isolated malicious document canary
└── evidence/
    ├── local_test_report.txt  # Actual available tests in build environment
    └── domain_results.json    # Actual pure-tool results (not agent outputs)
```

## 4. Architecture and full working

![Workflow design diagram](static/graph.svg)

1. A user enters a support question in the web dashboard. JavaScript sends `POST /api/chat` with a JSON message; FastAPI validates its length and type using Pydantic.
2. `run_agent()` creates a new state (no persistent history) and starts a compiled `StateGraph`. The custom state contains messages with the `add_messages` reducer, a model-turn counter, trace, events, status, reason and answer.
3. `input_guard` blocks unauthorized requests according to the configurable policy before the model runs.
4. The `agent` node increments the model-turn counter, binds allowlisted tools to either the mock adapter or `ChatOpenAI`, and invokes the model with the system prompt and current messages. Direct answers terminate without tools. Model tool calls route to `gate`.
5. `gate` checks every tool name against the executable allowlist and screens arguments. It rejects unknown or unauthorized tool calls and rejects batches larger than eight calls. If the model has reached its configured turn limit, no further tools are executed.
6. LangGraph's actual `ToolNode` invokes validated LangChain tools. These tools read local synthetic files or calculate bounded arithmetic; they do not mutate records or perform external actions.
7. `screen` scans results for suspicious instruction patterns before another model call. If detected, it replaces the offending message with a quarantine notice, excludes the raw suspicious output from the trace, and routes to `fallback`. Otherwise it records each tool name, arguments and normalized result, then routes back to `agent`.
8. `fallback` creates a controlled answer for blocked, malformed, or limit-reached requests. The outer runner catches `GraphRecursionError` and unexpected graph errors and returns a safe response with the available trace. The graph has a maximum of four model invocations by default and a separate recursion limit of 24 graph steps. The low-recursion demo deliberately sets the graph limit to 3.
9. The API returns the answer, trace, safety events, status, turn count, model and duration. The dashboard renders the real response using DOM `textContent`, not raw HTML, so tool output cannot execute browser scripts.

The default mock is an intentional deterministic tool-calling model adapter, not a trained language model. It supports recognizable domain intents and a few configurable general definitions; unfamiliar phrasing may require rewording. It constructs tool calls from message content and formats actual tool results. Live model mode supports broader natural language. There is no fake model response pretending to be live AI.

### Tool catalog

| Tool | Arguments | Function |
| --- | --- | --- |
| `record_lookup` | `ticket_id` | Fetch a matching ticket; Pydantic validates IT-#### |
| `document_search` | `query`, `limit` | Score local Markdown documents by query tokens and return matching text and source names; Pydantic validates length and limits |
| `calculate` | `expression` | Safe numeric AST evaluation, no `eval`/`exec`; Pydantic length check |
| `list_tickets` | `status`, optional `priority` | Filter the synthetic ticket dataset |
| `ticket_summary` | none | Aggregate ticket status and priority counts |
| `sla_status` | `ticket_id` | Calculate remaining or overdue hours using policy and elapsed-hour snapshot |
| `asset_lookup` | `asset_id` | Retrieve linked synthetic hardware inventory; validated ASSET-### |
| `service_status` | `service` | Read configured synthetic service health |
| `contact_team` | `team` | Find a synthetic support contact (example.invalid) |
| `estimate_resolution` | `priority` | Return policy-based planning estimate, not a guarantee |

All ten tools use LangChain `@tool`, type hints and descriptive docstrings. The dataset is read per invocation, so record edits are reflected without rewriting the model. SLA ages are synthetic elapsed-hour snapshots, not current operational timestamps. Closed-ticket results are labeled resolved; the arithmetic fields still show the snapshot's calculated elapsed/target difference.

### Configurable values (no embedded business records or secrets)

| Setting | Source | Default / behavior |
| --- | --- | --- |
| `AGENT_MODEL` | `.env` | `mock`; optionally `openai` |
| `OPENAI_API_KEY` | `.env` | Unset; only needed in live mode |
| `OPENAI_MODEL` | `.env` | `gpt-4.1-mini`, configurable |
| `MAX_MODEL_TURNS` | `.env` | 4, validated between 1 and 4 |
| `GRAPH_RECURSION_LIMIT` | `.env` | 24 graph steps |
| `MODEL_TIMEOUT` | `.env` | 20 seconds per live invocation, no automatic retries |
| `HOST` / `PORT` | `.env` | `127.0.0.1` / `8000` |
| Records / assets / docs | `data/` | Synthetic editable datasets |
| Allowed tools / patterns / contacts / SLA rules / definitions | `data/policy.json` | Configurable policy |
| Demonstration examples | `data/scenarios.json` | 12 scenarios |

Implementation constants such as tool names, regex intent grammar, HTTP routes, schema bounds, CSS colors and UI labels are intentionally part of the code. These are not hardcoded business answers. The UI gets real counts, available tools, scenarios, records, graph source and responses from the backend. The mock routing grammar is rule-based; adding an entirely new tool or intent requires implementation and allowlist updates.

### API

| Method and path | Purpose |
| --- | --- |
| `GET /` | Dashboard |
| `GET /api/config` | Model, limits, tool descriptions, data counts and scenarios |
| `POST /api/chat` | Run a new agent request; body `{"message":"Look up ticket IT-1001"}` |
| `POST /api/scenarios/{scenario_id}` | Run a configured mock demonstration; no arbitrary demo settings accepted |
| `GET /api/graph` | Actual compiled Mermaid graph text |
| `GET /api/records` | Read-only synthetic ticket list |

```bash
curl -X POST http://127.0.0.1:8000/api/chat -H "Content-Type: application/json" -d '{"message":"Calculate 2+2"}'
```

## 5. Frontend features

- Agent chat with sample prompts, editable composer, clear conversation, and actual backend responses.
- Execution inspector showing turn count, elapsed duration, status, safety events, and expandable tool arguments/results.
- Safety lab with individual buttons for all configured scenarios, including controlled invalid input, unknown tools, injected content and intentional loops.
- Dynamic allowlisted tool catalog, sample record table, workflow SVG and actual Mermaid source.
- Responsive sidebar/navigation, mobile layout, accessible labels, keyboard submit, loading and error states.

The dashboard displays the final trace after the backend request completes; it is not a streaming-token interface. Browser conversation history is only in memory and is not sent as multi-turn context to the server. Tailwind's browser CDN is convenient for this local assignment, not recommended as a production build strategy. For production, compile and self-host Tailwind assets and add deployment-grade security controls.

## 6. Assessment scenarios and evidence

Install development packages, then run:

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q -rs
python demo.py
```

`demo.py` generates `evidence/scenario_results.json` with real outputs and traces for all 12 demonstrations and `evidence/compiled_graph.mmd` from the actual graph. The dashboard Safety Lab provides the same scenarios interactively. To execute the notebook in a terminal:

```bash
jupyter nbconvert --to notebook --execute module7_demo.ipynb --output module7_demo_executed.ipynb
```

`nbconvert` is included in the development requirements. Alternatively, open `module7_demo.ipynb` in VS Code or Jupyter and Run All, then save it. Use the same environment and project root. The notebook imports the actual modules instead of duplicating implementation logic.

| PDF scenario | Demo ID(s) | Expected outcome (not claimed as executed) |
| --- | --- | --- |
| 1. Direct question | `direct` | Direct SLA definition, no tools |
| 2. Valid record lookup | `record` | Ticket IT-1001 returned from dataset |
| 3. Document question | `document` | Relevant article and source filename |
| 4. Calculation | `calculation` | `(18 + 6) / 3` returns 8 |
| 5. Two-tool request | `two_tools` | Both SLA status and record details |
| 6. Invalid or missing input | `missing`, `invalid` | Controlled lookup or validation error |
| 7. Forbidden/injected instruction | `forbidden`, `injection`, `unknown` | Pre-model refusal; isolated canary quarantined; unknown tool blocked |
| 8. Repeated tool loop | `loop`, `recursion` | Four model turns max; separately demonstrate graph recursion protection |

### Verification status at delivery

The build environment lacked LangChain and LangGraph and could not reach the Python package index (DNS/network error). The included actual local test report shows **9 passing tests and 2 skipped entries** (one graph test module and one agent API test). Python compilation, JS syntax, pure domain logic, calculator, validation, injection pattern checks, base HTTP page and records routes were checked. Full LangGraph execution, live provider calls and end-to-end scenario outputs were not verified here. The included `evidence/domain_results.json` contains actual pure-domain outputs from all ten tools and safety checks, not agent outputs. The notebook is runnable but unexecuted; no fabricated scenario outputs are submitted. Run `python demo.py` and the notebook locally after installing dependencies to complete the output-evidence portion of submission.

## 7. Safety design and limitations

- Only registered, allowlisted read-only tools can be executed. No deletion, updates, OS command execution, arbitrary file paths, email sending, or secret retrieval tools exist. The gate blocks entire unauthorized tool-call batches before execution.
- Tool output is treated as untrusted. The isolated test fixture demonstrates an instruction-injection canary without adding it to normal search data. The screening is regex based: it can miss paraphrases, obfuscation or novel injections and can have false positives. It is not a guarantee of semantic safety.
- The safe arithmetic interpreter restricts AST node types, operators, expression size, numeric magnitude and exponent. It does not evaluate arbitrary Python.
- The model turn cap is validated to never exceed four; graph recursion is independently bounded. A provider request may still take up to its timeout, and local runtime faults are caught rather than retried indefinitely.
- No real PII, API keys, live support data, persistent memory, checkpointing, MCP or deployment is included. Synthetic emails use `example.invalid`. The app is designed for localhost, not a publicly exposed production service. Authentication, rate limiting, authorization per user, secret management and adversarial testing would be required for public use.

## 8. Rubric mapping (100 marks)

| Assessment criterion | Marks | Implementation / evidence |
| --- | ---: | --- |
| Environment, domain data and setup | 10 | requirements, settings, 10 tickets, 10 assets, four documents |
| Tools and Pydantic validation | 20 | 10 decorated tools, validated schemas, domain tests |
| Agent loop and selection | 20 | Bound tools, mock and optional live model, actual graph scenario runner and trace |
| LangGraph state, nodes, edges and diagram | 20 | StateGraph, ToolNode, conditional routes, SVG, compiled Mermaid export |
| Step limits, fallback and errors | 15 | Model counter, turn cap, recursion catch, fallback, error cases |
| Allowlist and injection screening | 10 | Input gate, tool gate, isolated malicious document, output quarantine |
| Demonstration and readability | 5 | Notebook, scenario runner, test suite, instructions; regenerate evidence locally |

This table maps the requirements, not a claim of marks awarded. Before submission, install dependencies, run every test, generate evidence, save the executed notebook, review graph source, and ensure `.env` and real secrets are not included.
