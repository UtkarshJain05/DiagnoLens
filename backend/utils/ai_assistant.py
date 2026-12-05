import asyncio

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from ..config.settings import SYSTEM_PROMPT, TAVILY_API_KEY
from .llm_client import (
    _ASYNC_HTTP_CLIENT,
    _SYNC_HTTP_CLIENT,
    ChatState,
    async_chatbot_app,
    chatbot_app,
    is_medical_content,
    summarize_session,
    warmup_ai_clients,
)
from .search_tools import build_tavily_query, run_tavily_search

_REFUSAL_PREFIX = "I am a specialized medical AI."


def _build_chat_state(
    chat_history,
    context,
    content_type,
    user_text,
    long_term_memories=None,
    analysis_depth="Detailed",
    include_differential=True,
    patient_friendly=False,
    has_new_image=None,
    user_name=None,
) -> ChatState:
    """Construct the LangGraph input state with system instructions, user profile, and context."""
    instructions = ["\n\nCRITICAL ANALYSIS CONFIGURATION:"]

    if analysis_depth == "Basic":
        instructions.append("\n- Provide a very brief, high-level analysis of under 100 words. Focus strictly on the primary issue.")
    elif analysis_depth == "Comprehensive":
        instructions.append("\n- Provide an extremely thorough, exhaustive clinical report. Detail all abnormalities, technical values, and implications.")
    else:
        instructions.append("\n- Provide a standard detailed analysis (findings, assessment, and recommendations).")

    if include_differential:
        instructions.append(
            "\n- You MUST include a section titled '## Differential Diagnoses' listing 2-3 potential alternative diagnoses "
            "with confidence levels (e.g., [High/Moderate/Low]) and short justifications."
        )
    else:
        instructions.append("\n- Do NOT include any differential or alternative diagnoses.")

    if patient_friendly:
        instructions.append(
            "\n- You MUST append a concluding section titled '## Patient-Friendly Summary'. "
            "Translate all complex medical terminology, diagnoses, and findings into simple, reassuring, jargon-free explanations (max 100 words)."
        )

    instructions.append(
        "\n- Keep your final markdown analysis structured, clinical, and concise (under 600 words total) to prevent exceeding the model's output limit."
    )

    messages = [SystemMessage(content=SYSTEM_PROMPT + "".join(instructions))]

    if user_name:
        messages.append(SystemMessage(
            content=f"User Profile: The user's name is {user_name}. Always remember their name if asked and address them naturally when helpful."
        ))

    if long_term_memories:
        mem_parts = ["Here is a summary of relevant past conversations with this user:\n\n"]
        for mem in long_term_memories:
            title = mem.get("title", "Previous Chat")
            summary = mem.get("summary", "")
            mem_parts.append(f"[{title}]: {summary}\n\n")
        mem_parts.append("Use this as background context. Do not repeat it unless asked.")
        messages.append(SystemMessage(content="".join(mem_parts)))

    if content_type == "pdf" and context:
        messages.append(SystemMessage(content=f"Use this document context to answer:\n\n{context}"))

    for msg in chat_history[:-1][-20:]:
        if msg["role"] == "user":
            messages.append(HumanMessage(content=msg["content"]))
        elif msg["role"] == "assistant":
            messages.append(AIMessage(content=msg["content"]))

    if has_new_image is not None:
        should_attach_image = bool(has_new_image and content_type == "image" and context)
    else:
        prior_assistant_count = sum(1 for m in chat_history[:-1] if m["role"] == "assistant")
        should_attach_image = bool(content_type == "image" and context and prior_assistant_count == 0)

    effective_user_text = user_text
    if should_attach_image and not effective_user_text.strip():
        effective_user_text = "Please analyze this uploaded medical image."

    guardrail_reminder = (
        "\n\n[REMINDER: Answer any medical, disease, symptom, medication, lab/scan, greeting, or user-name request—"
        "including requests phrased like 'search about <medical topic>'. Refuse ONLY clearly non-medical topics.]"
    )
    user_text_with_guardrail = effective_user_text + guardrail_reminder

    if should_attach_image:
        messages.append(HumanMessage(
            content=[
                {"type": "text", "text": user_text_with_guardrail},
                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{context}"}}
            ]
        ))
    else:
        messages.append(HumanMessage(content=user_text_with_guardrail))

    return {"messages": messages, "context": context or "", "content_type": content_type or ""}


def _should_run_tavily(analysis_depth: str, full_response: str) -> bool:
    return (
        analysis_depth == "Comprehensive"
        and bool(TAVILY_API_KEY)
        and not full_response.strip().startswith(_REFUSAL_PREFIX)
    )


def stream_chat_response(
    chat_history, context, content_type, user_text, long_term_memories=None,
    analysis_depth="Detailed", include_differential=True, patient_friendly=False,
    has_new_image=None, user_name=None,
):
    """Synchronous generator that streams the response from LangGraph."""
    state = _build_chat_state(
        chat_history, context, content_type, user_text, long_term_memories,
        analysis_depth, include_differential, patient_friendly, has_new_image, user_name,
    )
    try:
        full_response_parts = []
        for chunk, _metadata in chatbot_app.stream(state, stream_mode="messages"):
            if chunk.content and isinstance(chunk.content, str):
                full_response_parts.append(chunk.content)
                yield chunk.content

        full_response = "".join(full_response_parts)
        if _should_run_tavily(analysis_depth, full_response):
            stripped = full_response.strip()
            yield "\n" if (stripped.endswith("-") or stripped.endswith("*")) else "\n\n"
            yield "\n🔍 *Fetching live medical literature resources...*\n"
            search_md = run_tavily_search(build_tavily_query(full_response, user_text))
            yield search_md if search_md else "\n*(No matching medical literature found)*\n"
    except Exception as e:
        yield f"\nAPI Error: {e}"


async def astream_chat_response(
    chat_history, context, content_type, user_text, long_term_memories=None,
    analysis_depth="Detailed", include_differential=True, patient_friendly=False,
    has_new_image=None, user_name=None,
):
    """Non-blocking async generator that streams LangGraph tokens with HTTP keep-alive."""
    state = _build_chat_state(
        chat_history, context, content_type, user_text, long_term_memories,
        analysis_depth, include_differential, patient_friendly, has_new_image, user_name,
    )
    try:
        full_response_parts = []
        async for chunk, _metadata in async_chatbot_app.astream(state, stream_mode="messages"):
            if chunk.content and isinstance(chunk.content, str):
                full_response_parts.append(chunk.content)
                yield chunk.content

        full_response = "".join(full_response_parts)
        if _should_run_tavily(analysis_depth, full_response):
            stripped = full_response.strip()
            yield "\n" if (stripped.endswith("-") or stripped.endswith("*")) else "\n\n"
            yield "\n🔍 *Fetching live medical literature resources...*\n"
            search_md = await asyncio.to_thread(
                run_tavily_search, build_tavily_query(full_response, user_text)
            )
            yield search_md if search_md else "\n*(No matching medical literature found)*\n"
    except Exception as e:
        yield f"\nAPI Error: {e}"
