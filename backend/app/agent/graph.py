from typing import Annotated, TypedDict
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from langchain_core.messages import SystemMessage

from app.agent.llm import get_router_llm
from app.agent.tools import ALL_TOOLS

SYSTEM_PROMPT = """You are the AI Assistant embedded in a pharma field rep's CRM,
on the "Log HCP Interaction" screen. Field reps talk to you in natural language to
log interactions with doctors (HCPs), edit past logs, get note summaries, get
follow-up suggestions, or search for an HCP/material.

You have 5 tools available: log_interaction, edit_interaction, summarize_notes,
suggest_followups, search_hcp_materials.

Guidelines:
- If the rep describes something that happened with an HCP (a visit/call/meeting),
  call log_interaction with their raw text.
- If they ask to change/correct something they already logged, call edit_interaction.
- If they paste a long note/transcript and want it cleaned up, call summarize_notes.
- If they ask "what should I do next" or similar, call suggest_followups.
- If they're looking for a doctor or material by name, call search_hcp_materials.
- After a tool returns, reply to the rep in one short, friendly, professional sentence
  confirming what was done (do not dump raw JSON at them).
"""


class AgentState(TypedDict):
    messages: Annotated[list, add_messages]


def _agent_node(state: AgentState):
    llm = get_router_llm().bind_tools(ALL_TOOLS)
    messages = state["messages"]
    # Ensure system prompt is present exactly once, at the front
    if not messages or not isinstance(messages[0], SystemMessage):
        messages = [SystemMessage(content=SYSTEM_PROMPT)] + messages
    response = llm.invoke(messages)
    return {"messages": [response]}


def _should_continue(state: AgentState):
    last = state["messages"][-1]
    if getattr(last, "tool_calls", None):
        return "tools"
    return END


def build_graph():
    graph = StateGraph(AgentState)
    graph.add_node("agent", _agent_node)
    graph.add_node("tools", ToolNode(ALL_TOOLS))

    graph.set_entry_point("agent")
    graph.add_conditional_edges("agent", _should_continue, {"tools": "tools", END: END})
    graph.add_edge("tools", "agent")  # loop back so the LLM can respond after tool result

    return graph.compile()


# Compiled once at import time; reused across requests (stateless — no checkpointer,
# each HTTP request supplies its own message history from the frontend).
hcp_agent_graph = build_graph()
