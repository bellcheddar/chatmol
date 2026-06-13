"""
Minimal client for a local Ollama server.

Deliberately uses only the Python standard library (urllib) so it works
inside PyMOL's bundled Python without extra dependencies.
"""

import json
import urllib.error
import urllib.request

from . import config


class OllamaError(Exception):
    """Raised when the Ollama server can't be reached or returns an error."""


def chat(messages, model=None, host=None, temperature=None, timeout=None):
    """Send a chat request to Ollama and return the assistant's text content.

    messages: list of {"role": "system"|"user"|"assistant", "content": str}
    """
    cfg = config.get_all()
    model = model or cfg["model"]
    host = (host or cfg["host"]).rstrip("/")
    temperature = cfg["temperature"] if temperature is None else temperature
    timeout = cfg["timeout"] if timeout is None else timeout

    url = host + "/api/chat"
    payload = {
        "model": model,
        "messages": messages,
        "stream": False,
        "think": False,
        "options": {
            "temperature": temperature,
            # Translations are always a handful of short command lines.
            # Cap generation length so a model that ignores `think: false`
            # and rambles/loops doesn't tie up Ollama's request queue (and
            # this client's timeout) for minutes.
            "num_predict": 300,
        },
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")
        raise OllamaError(
            "Ollama returned HTTP %s for model %r: %s" % (exc.code, model, detail)
        )
    except urllib.error.URLError as exc:
        raise OllamaError(
            "Could not reach Ollama at %s (%s).\n"
            "Make sure the Ollama app/server is running (`ollama serve`) "
            "and that the model is pulled (`ollama pull %s`)." % (host, exc.reason, model)
        )
    except TimeoutError:
        raise OllamaError(
            "Ollama at %s did not respond to model %r within %ss.\n"
            "The model may still be loading into memory, or generation is too "
            "slow for this timeout. Try again, increase `chatmol_config timeout, ...`, "
            "or use a smaller/faster model." % (host, model, timeout)
        )

    try:
        result = json.loads(body)
    except ValueError:
        raise OllamaError("Ollama returned a non-JSON response: %r" % (body[:200],))

    if "error" in result:
        raise OllamaError(str(result["error"]))

    message = result.get("message") or {}
    content = message.get("content", "")
    return content
