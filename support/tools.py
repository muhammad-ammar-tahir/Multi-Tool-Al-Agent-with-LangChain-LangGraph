"""LangChain tool adapters; explicit schemas protect key inputs."""
from langchain_core.tools import tool
from . import domain as d
from .config import policy

@tool(args_schema=d.TicketInput)
def record_lookup(ticket_id: str) -> dict:
    """Find one support ticket by its IT-#### identifier."""
    return d.record_lookup(ticket_id)

@tool(args_schema=d.SearchInput)
def document_search(query: str, limit: int=3) -> dict:
    """Search local IT knowledge articles and return source names and text."""
    return d.document_search(query,limit)

@tool(args_schema=d.CalculationInput)
def calculate(expression: str) -> dict:
    """Evaluate a bounded arithmetic expression, never arbitrary Python."""
    return d.calculate(expression)

@tool
def list_tickets(status: d.Status='all', priority: d.Priority|None=None) -> dict:
    """List synthetic tickets filtered by status and optional priority."""
    return d.list_tickets(status,priority)

@tool
def ticket_summary() -> dict:
    """Count tickets by status and priority."""
    return d.ticket_summary()

@tool(args_schema=d.TicketInput)
def sla_status(ticket_id: str) -> dict:
    """Calculate the SLA status for a ticket using configured priority targets."""
    return d.sla_status(ticket_id)

@tool(args_schema=d.AssetInput)
def asset_lookup(asset_id: str) -> dict:
    """Look up an inventory asset by its ASSET-### identifier."""
    return d.asset_lookup(asset_id)

@tool
def service_status(service: str) -> dict:
    """Check synthetic service status for a named service."""
    return d.service_status(service)

@tool
def contact_team(team: str) -> dict:
    """Find the synthetic contact address of an IT support team."""
    return d.contact_team(team)

@tool
def estimate_resolution(priority: d.Priority) -> dict:
    """Estimate resolution hours for a priority using the local policy."""
    return d.estimate_resolution(priority)

ALL_TOOLS=[record_lookup,document_search,calculate,list_tickets,ticket_summary,sla_status,asset_lookup,service_status,contact_team,estimate_resolution]
def allowed_tools():
    allowed=set(policy()['allowlist'])
    return [t for t in ALL_TOOLS if t.name in allowed]
