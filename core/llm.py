import os
from functools import lru_cache
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

load_dotenv()


@lru_cache(maxsize=4)
def get_llm(temperature: float = 0.0) -> ChatOpenAI:
    """
    Return a ChatOpenAI client pointed at the Sarvam AI OpenAI-compatible endpoint.
    Results are cached per temperature value to avoid redundant instantiation.
    """
    api_key = os.environ["SARVAM_API_KEY"]
    base_url = os.getenv("SARVAM_BASE_URL", "https://api.sarvam.ai/v1")
    model = os.getenv("SARVAM_MODEL", "sarvam-m")

    return ChatOpenAI(
        model=model,
        api_key=api_key,
        base_url=base_url,
        temperature=temperature,
    )
