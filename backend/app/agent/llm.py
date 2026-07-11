import os
from langchain_groq import ChatGroq

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")

# Design choice:
# - gemma2-9b-it: fast/lightweight -> used as the main ROUTER/chat model that decides
#   which tool to call and drafts the conversational reply to the rep.
# - llama-3.3-70b-versatile: stronger reasoning -> used INSIDE tools for heavier lifting
#   (structured entity extraction from messy free text, summarization, follow-up generation)
#   where accuracy matters more than latency.

def get_router_llm(temperature: float = 0.2):
    return ChatGroq(
        model="gemma2-9b-it",
        api_key=GROQ_API_KEY,
        temperature=temperature,
    )


def get_reasoning_llm(temperature: float = 0.1):
    return ChatGroq(
        model="llama-3.3-70b-versatile",
        api_key=GROQ_API_KEY,
        temperature=temperature,
    )
