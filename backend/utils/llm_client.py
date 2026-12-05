from functools import lru_cache
from typing import Annotated, Sequence, TypedDict

import httpx
from langchain_core.messages import BaseMessage, HumanMessage
from langchain_groq import ChatGroq
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages

from ..config.settings import GROQ_API_KEY, MODEL_NAME, TAVILY_API_KEY
from .search_tools import get_tavily_tool

# Shared persistent HTTP connection pools for Groq TLS/keep-alive reuse
_HTTP_LIMITS = httpx.Limits(max_keepalive_connections=20, max_connections=50, keepalive_expiry=60.0)
_HTTP_TIMEOUT = httpx.Timeout(60.0, connect=5.0)
_SYNC_HTTP_CLIENT = httpx.Client(limits=_HTTP_LIMITS, timeout=_HTTP_TIMEOUT)
_ASYNC_HTTP_CLIENT = httpx.AsyncClient(limits=_HTTP_LIMITS, timeout=_HTTP_TIMEOUT)


class ChatState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], add_messages]
    context: str
    content_type: str


@lru_cache(maxsize=4)
def get_llm(temperature=0.2):
    if not GROQ_API_KEY:
        raise ValueError("GROQ_API_KEY not found in environment variables.")

    kwargs = {
        "http_client": _SYNC_HTTP_CLIENT,
        "http_async_client": _ASYNC_HTTP_CLIENT,
    }
    if "qwen" in MODEL_NAME.lower() or "gpt-oss" in MODEL_NAME.lower():
        kwargs["reasoning_format"] = "hidden"

    return ChatGroq(
        model=MODEL_NAME,
        api_key=GROQ_API_KEY,
        temperature=temperature,
        max_tokens=4096,
        **kwargs,
    )


def warmup_ai_clients():
    """Pre-initialize cached LLM and search clients at startup."""
    if GROQ_API_KEY:
        try:
            get_llm(temperature=0.2)
        except Exception as e:
            print(f"[WARN] LLM warmup skipped: {e}")
    if TAVILY_API_KEY:
        try:
            get_tavily_tool()
        except Exception as e:
            print(f"[WARN] Tavily warmup skipped: {e}")


def call_model_node(state: ChatState):
    response = get_llm(temperature=0.2).invoke(list(state["messages"]))
    return {"messages": [response]}


async def acall_model_node(state: ChatState):
    response = await get_llm(temperature=0.2).ainvoke(list(state["messages"]))
    return {"messages": [response]}


workflow = StateGraph(ChatState)
workflow.add_node("call_model", call_model_node)
workflow.add_edge(START, "call_model")
workflow.add_edge("call_model", END)
chatbot_app = workflow.compile()

async_workflow = StateGraph(ChatState)
async_workflow.add_node("call_model", acall_model_node)
async_workflow.add_edge(START, "call_model")
async_workflow.add_edge("call_model", END)
async_chatbot_app = async_workflow.compile()


def is_medical_content(content, content_type):
    llm = get_llm(temperature=0.0)
    if content_type == 'image':
        msg = HumanMessage(
            content=[
                {"type": "text", "text": "Is this image related to the medical field (e.g., X-ray, MRI, medical report, prescription, symptoms, anatomy)? Answer strictly with 'YES' or 'NO'."},
                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{content}"}}
            ]
        )
    elif content_type == 'pdf':
        msg = HumanMessage(
            content=f"Is this text from a medical document? Answer strictly with 'YES' or 'NO'.\n\nText:\n{content[:2000]}"
        )
    else:
        return False

    try:
        response = llm.invoke([msg])
        return "YES" in str(response.content).strip().upper()
    except Exception as e:
        print(f"Validation Error: {e}")
        return False


def summarize_session(chat_history: list) -> str:
    """Generate a concise memory summary of a past session."""
    if not chat_history or len(chat_history) < 2:
        return ""

    parts = []
    for msg in chat_history:
        role = "User" if msg["role"] == "user" else "Assistant"
        content = msg["content"]
        if isinstance(content, str) and len(content) > 500:
            content = content[:500] + "... [truncated]"
        parts.append(f"{role}: {content}\n")

    prompt = (
        "Summarize the following medical conversation in 3-5 sentences. "
        "Focus on: the medical topic discussed, key findings, patient concerns, "
        "and any recommendations made. Be concise.\n\n"
        f"Conversation:\n{''.join(parts)}"
    )
    try:
        response = get_llm(temperature=0.0).invoke([HumanMessage(content=prompt)])
        return response.content.strip()
    except Exception as e:
        print(f"Summarization Error: {e}")
        return ""
