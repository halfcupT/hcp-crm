from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage

from app.database import get_db
from app import crud, schemas
from app.agent.graph import hcp_agent_graph

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post("", response_model=schemas.ChatResponse)
def chat(payload: schemas.ChatRequest, db: Session = Depends(get_db)):
    """Single entry point for the chat/AI-assistant panel. Runs the LangGraph agent,
    which decides internally which of the 5 tools to call (if any)."""
    result = hcp_agent_graph.invoke({"messages": [HumanMessage(content=payload.message)]})
    messages = result["messages"]

    tool_calls_made = []
    for m in messages:
        if isinstance(m, AIMessage) and getattr(m, "tool_calls", None):
            tool_calls_made.extend([tc["name"] for tc in m.tool_calls])

    final_reply = messages[-1].content if messages else "Sorry, I couldn't process that."

    # If a tool logged/edited an interaction, fetch the freshest version to return to the UI
    interaction_out = None
    if any(name in ("log_interaction", "edit_interaction") for name in tool_calls_made):
        latest = crud.most_recent_interaction(db)
        if latest:
            interaction_out = schemas.InteractionOut.model_validate(latest)

    suggested = interaction_out.ai_suggested_followups if interaction_out else []

    return schemas.ChatResponse(
        reply=final_reply,
        tool_calls=tool_calls_made,
        interaction=interaction_out,
        suggested_followups=suggested,
    )
