"""LangGraph multi-agent orchestration."""

from typing import Annotated, Literal, TypedDict
from uuid import uuid4

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langgraph.graph import END, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.prompts import (
    CATALOG_AGENT_PROMPT,
    COMPLIANCE_AGENT_PROMPT,
    IMPACT_AGENT_PROMPT,
    LINEAGE_AGENT_PROMPT,
    QUALITY_AGENT_PROMPT,
    SUPERVISOR_PROMPT,
)
from app.agents.tools import create_tools
from app.core.llm import get_fallback_llm, get_llm
from app.models.schemas import ChatResponse


class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    next_agent: str
    active_agent: str
    session_id: str


AgentName = Literal["catalog", "lineage", "quality", "compliance", "impact"]


class GovernanceCopilot:
    def __init__(self, db: AsyncSession, provider: str | None = None) -> None:
        self.db = db
        self.provider = provider
        self.tools = create_tools(db)
        self.tool_node = ToolNode(self.tools)
        self.llm = get_llm(provider)  # type: ignore[arg-type]
        self.fallback_llm = get_fallback_llm()
        self.graph = self._build_graph()

    def _bind_tools(self, agent: AgentName):
        prompt_map = {
            "catalog": CATALOG_AGENT_PROMPT,
            "lineage": LINEAGE_AGENT_PROMPT,
            "quality": QUALITY_AGENT_PROMPT,
            "compliance": COMPLIANCE_AGENT_PROMPT,
            "impact": IMPACT_AGENT_PROMPT,
        }
        system = prompt_map[agent]
        llm_with_tools = self.llm.bind_tools(self.tools)

        async def node(state: AgentState) -> dict:
            messages = [SystemMessage(content=system)] + state["messages"]
            try:
                response = await llm_with_tools.ainvoke(messages)
            except Exception:
                if self.fallback_llm:
                    response = await self.fallback_llm.bind_tools(self.tools).ainvoke(messages)
                else:
                    raise
            return {"messages": [response]}

        return node

    async def _supervisor(self, state: AgentState) -> dict:
        user_msg = next((m.content for m in reversed(state["messages"]) if isinstance(m, HumanMessage)), "")
        prompt = f"{SUPERVISOR_PROMPT}\n\nUser question: {user_msg}"
        try:
            result = await self.llm.ainvoke([SystemMessage(content=prompt)])
        except Exception:
            if self.fallback_llm:
                result = await self.fallback_llm.ainvoke([SystemMessage(content=prompt)])
            else:
                return {"next_agent": "catalog"}
        agent = (result.content or "catalog").strip().lower()
        valid = {"catalog", "lineage", "quality", "compliance", "impact"}
        chosen = agent if agent in valid else "catalog"
        return {"next_agent": chosen, "active_agent": chosen}

    def _route_supervisor(self, state: AgentState) -> str:
        return state.get("next_agent", "catalog")

    def _should_continue(self, state: AgentState) -> str:
        last = state["messages"][-1]
        if isinstance(last, AIMessage) and last.tool_calls:
            return "tools"
        return END

    def _build_graph(self):
        workflow = StateGraph(AgentState)
        workflow.add_node("supervisor", self._supervisor)
        workflow.add_node("catalog", self._bind_tools("catalog"))
        workflow.add_node("lineage", self._bind_tools("lineage"))
        workflow.add_node("quality", self._bind_tools("quality"))
        workflow.add_node("compliance", self._bind_tools("compliance"))
        workflow.add_node("impact", self._bind_tools("impact"))
        workflow.add_node("tools", self.tool_node)

        workflow.set_entry_point("supervisor")
        workflow.add_conditional_edges(
            "supervisor",
            self._route_supervisor,
            {
                "catalog": "catalog",
                "lineage": "lineage",
                "quality": "quality",
                "compliance": "compliance",
                "impact": "impact",
            },
        )

        for agent in ["catalog", "lineage", "quality", "compliance", "impact"]:
            workflow.add_conditional_edges(agent, self._should_continue, {"tools": "tools", END: END})
        def route_after_tools(state: AgentState) -> str:
            return state.get("active_agent", "catalog")

        workflow.add_conditional_edges(
            "tools",
            route_after_tools,
            {
                "catalog": "catalog",
                "lineage": "lineage",
                "quality": "quality",
                "compliance": "compliance",
                "impact": "impact",
            },
        )

        return workflow.compile()

    async def chat(self, message: str, session_id: str | None = None) -> ChatResponse:
        sid = session_id or str(uuid4())
        initial: AgentState = {
            "messages": [HumanMessage(content=message)],
            "next_agent": "catalog",
            "active_agent": "catalog",
            "session_id": sid,
        }
        try:
            result = await self.graph.ainvoke(initial)
            ai_messages = [m for m in result.get("messages", []) if isinstance(m, AIMessage)]
            
            # Find the last AI message that actually has text content
            response_text = ""
            for m in reversed(ai_messages):
                if m.content:
                    if isinstance(m.content, list):
                        # Some LLMs return lists of content blocks
                        texts = [block.get("text", "") for block in m.content if isinstance(block, dict) and block.get("type") == "text"]
                        if texts:
                            response_text = " ".join(texts)
                            break
                    elif isinstance(m.content, str):
                        response_text = m.content
                        break
            
            if not response_text:
                response_text = "I have retrieved the necessary information using my tools, but I experienced an issue generating the final summary. Please check the dashboard panels directly for the requested data."

            return ChatResponse(
                session_id=sid,
                response=str(response_text),
                agent_used=result.get("next_agent"),
                sources=[],
            )
        except Exception as e:
            return ChatResponse(
                session_id=sid,
                response=f"I encountered an error processing your request: {str(e)}. Please try again or rephrase your question.",
                agent_used="error",
                sources=[],
            )
