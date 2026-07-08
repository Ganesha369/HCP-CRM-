"""
The LangGraph agent that powers the chat side of the "Log HCP Interaction"
screen.

Role of the agent
------------------
The rep types (or speaks, transcribed client-side) a free-form message,
e.g. "Met Dr. Sarah Chen today, discussed Product X efficacy data, she was
positive and wants the new brochure" or "actually change that sentiment to
neutral". The agent's job is to:

  1. Understand intent (new interaction vs. edit vs. lookup vs. sentiment
     check vs. asking for next steps).
  2. Decide which tool(s) to call, in what order, to satisfy the request
     (e.g. get_hcp_details -> log_interaction -> suggest_followup).
  3. Call the Groq LLM through those tools to do entity extraction /
     summarization / classification.
  4. Reply to the rep in plain language confirming what was logged, and
     surface the structured result back to the frontend so the form can
     update itself live.

Graph shape (classic ReAct loop):

    START -> agent -> (has tool calls?) -> tools -> agent -> ... -> END
                    -> (no tool calls)   -> END
"""
from typing import Annotated, TypedDict, Sequence

from langchain_core.messages import BaseMessage, SystemMessage
from langchain_groq import ChatGroq
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from sqlalchemy.orm import Session

from app.config import settings
from app.agent.tools import build_tools

AGENT_SYSTEM_PROMPT = """You are the AI assistant embedded in the "Log HCP
Interaction" screen of a pharma CRM. A field rep is chatting with you to log
or edit visits with doctors (HCPs).

Rules:
- If the rep describes a NEW visit/call, call log_interaction with their raw
  text as `raw_note`.
- If the rep refers to an EXISTING interaction (e.g. "change the sentiment",
  "add that I also gave a sample"), call edit_interaction. You need the
  interaction_id — if you don't have one from earlier in the conversation,
  ask the rep for it instead of guessing.
- After logging an interaction, proactively call suggest_followup on it so
  you can hand the rep next-best-actions.
- Use get_hcp_details or search_materials when useful to enrich the record.
- Keep your final reply short (2-4 sentences), friendly, and specific about
  what was captured. Never invent data the rep didn't provide."""


class AgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], add_messages]
    active_interaction_id: str | None


def build_graph(db: Session):
    """Compile a fresh graph bound to this request's DB session."""
    tools = build_tools(db)
    llm = ChatGroq(
        api_key=settings.require_groq_api_key(),
        model=settings.GROQ_MODEL_CONTEXT,
        temperature=0.3,
    ).bind_tools(tools)

    def agent_node(state: AgentState):
        messages = state["messages"]
        if not any(isinstance(m, SystemMessage) for m in messages):
            messages = [SystemMessage(content=AGENT_SYSTEM_PROMPT), *messages]
        response = llm.invoke(messages)
        return {"messages": [response]}

    def should_continue(state: AgentState):
        last = state["messages"][-1]
        if getattr(last, "tool_calls", None):
            return "tools"
        return END

    graph = StateGraph(AgentState)
    graph.add_node("agent", agent_node)
    graph.add_node("tools", ToolNode(tools))
    graph.set_entry_point("agent")
    graph.add_conditional_edges("agent", should_continue, {"tools": "tools", END: END})
    graph.add_edge("tools", "agent")

    return graph.compile()
