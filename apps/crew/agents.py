from __future__ import annotations
from crewai import Agent
from .tools_mcp import search_hybrid, expand_graph, draft_answer, make_redline, validate_policy

KnowledgeAgent = Agent(
    role="Knowledge",
    goal="Produce grounded context bundles with citations and small subgraphs",
    tools=[search_hybrid, expand_graph],
)

WriterAgent = Agent(
    role="Writer",
    goal="Draft answers and generate redlines while preserving anchors",
    tools=[draft_answer, make_redline],
)

ReviewAgent = Agent(
    role="Review",
    goal="Enforce policy and record audit decisions",
    tools=[validate_policy],
)
