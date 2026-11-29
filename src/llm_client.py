"""One place that talks to the LLM API. Settings come from the .env file."""
import os
import time

MAX_RETRIES = 2
TIMEOUT_SECONDS = 30


class LLMError(Exception):
    """Raised when the model cannot give a usable answer."""


def get_config():
    from dotenv import load_dotenv
    load_dotenv()
    key = os.getenv("LLM_API_KEY")
    model = os.getenv("LLM_MODEL")
    if not key or not model:
        raise LLMError("LLM_API_KEY and LLM_MODEL must be set in the .env file.")
    # LLM_BASE_URL is optional, only needed if your provider is not OpenAI itself
    return key, model, os.getenv("LLM_BASE_URL") or None


def chat(messages, tools=None):
    """Sends the messages (and the tool list) to the model and returns its message.

    The returned message has .content and .tool_calls (None or a list).
    """
    import openai

    key, model, base_url = get_config()
    client = openai.OpenAI(api_key=key, base_url=base_url, timeout=TIMEOUT_SECONDS)
    kwargs = {"model": model, "messages": messages}
    if tools:
        kwargs["tools"] = tools

    last_error = None
    for attempt in range(MAX_RETRIES + 1):
        try:
            response = client.chat.completions.create(**kwargs)
            message = response.choices[0].message
            if not (message.content and message.content.strip()) and not message.tool_calls:
                raise LLMError("The model returned an empty answer.")
            return message
        except (openai.APIConnectionError, openai.RateLimitError) as e:
            # temporary problems: wait a bit and try again
            last_error = e
            time.sleep(2 ** attempt)
        except openai.OpenAIError as e:
            # wrong key, wrong model name, bad request: retrying will not help
            raise LLMError(f"The API refused the request: {type(e).__name__}")
    raise LLMError(f"The API did not answer after {MAX_RETRIES + 1} tries: {type(last_error).__name__}")


def ask_llm(prompt, system=None):
    """Simple question, text answer. Used by the week 12 pipeline."""
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})
    message = chat(messages)
    if not message.content or not message.content.strip():
        raise LLMError("The model returned an empty answer.")
    return message.content.strip()
