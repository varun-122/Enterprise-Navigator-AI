from langchain_google_genai import ChatGoogleGenerativeAI
from app.cache_valkey import get_json, make_key, set_json
from app.config import CACHE_TTL_ANSWER_SECONDS, GOOGLE_API_KEY, MAX_OUTPUT_TOKENS, VALKEY_URL
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.runnables.history import RunnableWithMessageHistory
from langchain_community.chat_message_histories import RedisChatMessageHistory

_MODEL_NAME = "gemini-2.5-flash"
_TEMPERATURE = 0.7

model = ChatGoogleGenerativeAI(
    model=_MODEL_NAME,
    temperature=_TEMPERATURE,
    max_output_tokens=MAX_OUTPUT_TOKENS,
    google_api_key=GOOGLE_API_KEY,
)


def generate(prompt: str) -> str:
    key = make_key(
        "gen",
        ["gen", _MODEL_NAME, str(MAX_OUTPUT_TOKENS), str(_TEMPERATURE), prompt],
    )
    cached = get_json(key)
    if cached is not None:
        return cached

    response = model.invoke(prompt)
    out = response.content if hasattr(response, "content") else str(response)
    set_json(key, out, CACHE_TTL_ANSWER_SECONDS)
    return out


def generate_with_history(session_id: str, context: str, question: str) -> str:
    prompt_template = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "You are a helpful, friendly assistant with access to a knowledge base.\n"
                "Use the context below to answer the user's question in a clear, conversational, and thorough way.\n"
                "- If the answer is fully covered by the context, explain it in detail with examples or structure where helpful.\n"
                "- If the context only partially answers the question, share what you know from it and note any gaps.\n"
                "- If the answer is not present at all, say: \"I don't have information on that in the available documents.\"\n"
                "- Use a warm, professional tone. Format your response with bullet points, numbered lists, or paragraphs as appropriate for readability.\n\n"
                "Context:\n{context}"
            ),
            MessagesPlaceholder(variable_name="history"),
            ("human", "{question}"),
        ]
    )

    chain = prompt_template | model
    chain_with_history = RunnableWithMessageHistory(
        chain,
        lambda session: RedisChatMessageHistory(session, url=VALKEY_URL),
        input_messages_key="question",
        history_messages_key="history",
    )

    response = chain_with_history.invoke(
        {"context": context, "question": question},
        config={"configurable": {"session_id": session_id}},
    )
    return response.content if hasattr(response, "content") else str(response)
