"""
Routes PyMOL command-line input to either:
  - PyMOL's normal command interpreter (unchanged), or
  - the Ollama-backed natural-language translator, when the input doesn't
    look like PyMOL/Python syntax.

The hook works by wrapping `cmd.do`, which is the function PyMOL's GUI
command-line box (and `@script.pml` files, menu actions, etc.) calls for
every line of input. See https://pymolwiki.org/index.php/Do
"""

import re
from collections import deque

from pymol import cmd

from . import config, ollama_client, pymol_reference

# The real cmd.do, captured once before any patching. Always use this to
# execute resolved PyMOL command strings so we never recurse into our own
# hook.
_original_do = cmd.do

_installed = False

# Rolling conversation history: list of {"role": ..., "content": ...} dicts.
_history = deque()


# ---------------------------------------------------------------------------
# Heuristics: does a line already look like PyMOL/Python syntax?
# ---------------------------------------------------------------------------

# Tokens that are valid at the start of a PyMOL command-line statement but
# are not attributes of `cmd` (python control flow, the `util`/`pymol`/
# `_self` namespaces PyMOL scripts commonly use, etc).
_EXTRA_KEYWORDS = {
    "util", "pymol", "cmd", "_self", "print", "for", "while", "if", "elif",
    "else", "import", "from", "def", "class", "with", "try", "except",
    "finally", "return", "True", "False", "None", "lambda", "del", "pass",
    "break", "continue", "global", "yield", "assert", "raise", "and",
}

# Many PyMOL commands share their name with common English verbs (show,
# hide, color, select, set, load, save, delete, label, ...). When such a
# command is followed by one of these words, the line is almost certainly
# an English sentence ("show the ligand as sticks", "zoom in on chain A"),
# not a PyMOL statement -- even though the first token matches `cmd.show`.
_ENGLISH_FOLLOW_WORDS = {
    "a", "an", "the", "to", "of", "for", "with", "this", "that", "these",
    "those", "it", "its", "in", "on", "into", "onto", "from", "as", "like",
    "me", "us", "my", "our", "your", "some", "any", "if", "what", "which",
    "where", "how", "why", "and", "then", "so", "please", "now", "around",
    "near", "closer", "out", "up", "down", "over", "again", "back",
}

# A line that, after the fast-path check fails, doesn't even look like an
# English sentence is left alone (passed through to PyMOL as-is, which will
# most likely produce PyMOL's own "unknown command" error). This avoids
# sending odd internal strings (paths, raw expressions, etc.) to the LLM.
_ENGLISH_RE = re.compile(r"^[A-Za-z][A-Za-z0-9 ,.'\"()/_+\-:;!?%]*$")

# Words that, if they appear anywhere in the line, are a strong signal of an
# English sentence regardless of position -- e.g. "hide everything except
# the ligand" starts with valid PyMOL ("hide everything") but "except ..."
# is not something PyMOL's parser can handle. These words essentially never
# appear in PyMOL selection algebra/command syntax.
_ENGLISH_ANYWHERE_WORDS = {"except", "but", "besides", "without", "apart"}


def looks_like_pymol(line):
    """Best-effort check for "this is already PyMOL/Python, don't translate".

    Biased towards false negatives over false positives: misclassifying a
    real PyMOL command as English just costs one extra LLM round-trip
    (the system prompt tells the model to pass valid syntax through
    unchanged), whereas misclassifying English as PyMOL sends it straight
    to cmd.do with no fallback and likely produces a confusing error.
    """
    s = line.strip()
    if not s:
        return True
    if s[0] in "#/@_":
        return True

    # First token up to whitespace, '(', ',' or ';'
    m = re.match(r"[^\s(),;]+", s)
    if not m:
        return True
    first = m.group(0)
    base = first.split(".")[0]

    if first in _EXTRA_KEYWORDS or base in _EXTRA_KEYWORDS:
        return True
    if "." in first and hasattr(cmd, base):
        return True  # e.g. util.cbc, cmd.zoom(...)

    # cmd.keyword is the parser's master command table -- it includes both
    # built-in commands and anything registered via cmd.extend() (which is
    # NOT necessarily an attribute of `cmd`, e.g. our own `chatmol_config`).
    if first not in getattr(cmd, "keyword", {}) and not hasattr(cmd, first):
        return False

    rest = s[len(first):].strip()
    if not rest:
        return True  # bare command, e.g. "zoom", "ray", "reset", "dss"

    next_word = re.split(r"[,\s]", rest, 1)[0].lower()
    if next_word in _ENGLISH_FOLLOW_WORDS:
        return False

    if set(re.findall(r"[a-z']+", rest.lower())) & _ENGLISH_ANYWHERE_WORDS:
        return False  # e.g. "hide everything except the ligand"

    return True


def looks_like_english(line):
    s = line.strip()
    return bool(_ENGLISH_RE.match(s)) and " " in s


# ---------------------------------------------------------------------------
# Translation
# ---------------------------------------------------------------------------

_THINK_RE = re.compile(r"<think>.*?</think>", re.S | re.I)
_FENCE_RE = re.compile(r"```[a-zA-Z0-9_+\-]*\n?(.*?)```", re.S)

# A real translation is a handful of short PyMOL command lines. Small/weak
# models occasionally degrade into long repetitive loops (e.g. "enable all;
# enable all; enable all; ..." dozens of times) -- these limits catch that
# so we don't execute garbage or push it into conversation history, which
# would otherwise poison every subsequent translation in the session.
_MAX_COMMANDS = 8
_MAX_COMMAND_LEN = 200


def _clean_response(text):
    text = _THINK_RE.sub("", text)
    m = _FENCE_RE.search(text)
    if m:
        text = m.group(1)
    return text.strip()


def _looks_degenerate(commands):
    if len(commands) > _MAX_COMMANDS:
        return True
    return any(len(c) > _MAX_COMMAND_LEN for c in commands)


def translate(query):
    """Ask Ollama to turn `query` into one or more PyMOL command lines.

    Returns a list of command strings (may be empty).
    """
    cfg = config.get_all()
    system_prompt = pymol_reference.build_system_prompt()
    context = pymol_reference.build_context()

    messages = [{"role": "system", "content": system_prompt}]
    messages.extend(_history)
    messages.append({"role": "user", "content": context + "\n\nUser request: " + query})

    raw = ollama_client.chat(messages, model=cfg["model"], host=cfg["host"],
                              temperature=cfg["temperature"], timeout=cfg["timeout"])

    if cfg.get("debug"):
        print("[ChatMol][debug] raw response:\n" + raw)

    cleaned = _clean_response(raw)
    commands = [ln.strip() for ln in cleaned.splitlines() if ln.strip()]

    if _looks_degenerate(commands):
        # Don't let a garbage/repetitive response poison future translations.
        _push_history(query, [])
        raise ollama_client.OllamaError(
            "The model's response looked malformed or repetitive (%d line(s), "
            "longest %d chars) and was discarded.\n"
            "Try again, rephrase the request, or switch to a larger model "
            "with `chatmol_config model, ...`." % (
                len(commands), max((len(c) for c in commands), default=0)
            )
        )

    _push_history(query, commands)
    return commands


def _push_history(query, commands):
    max_pairs = max(0, int(config.get("max_history", 6)))
    _history.append({"role": "user", "content": query})
    _history.append({"role": "assistant", "content": "\n".join(commands)})
    while len(_history) > max_pairs * 2:
        _history.popleft()


def clear_history():
    _history.clear()


# ---------------------------------------------------------------------------
# Execution
# ---------------------------------------------------------------------------

def run_natural_language(query):
    """Translate `query` and execute the resulting PyMOL command(s)."""
    query = query.strip()
    if not query:
        return

    try:
        commands = translate(query)
    except ollama_client.OllamaError as exc:
        print("[ChatMol] %s" % exc)
        return

    if not commands:
        print("[ChatMol] (no command returned for: %s)" % query)
        return

    echo = config.get("echo", True)
    for command in commands:
        if echo:
            print("[ChatMol] > " + command)
        if command.startswith("#"):
            continue
        _original_do(command, 1, 1)


# ---------------------------------------------------------------------------
# cmd.do hook
# ---------------------------------------------------------------------------

def _patched_do(line, log=1, echo=1):
    if not config.get("auto", True):
        return _original_do(line, log, echo)

    if looks_like_pymol(line):
        return _original_do(line, log, echo)

    if not looks_like_english(line):
        # Doesn't look like PyMOL *or* English -- leave it to PyMOL so it
        # can raise its normal error/handle it natively.
        return _original_do(line, log, echo)

    run_natural_language(line)
    return None


def install():
    """Monkeypatch cmd.do so the GUI command line auto-routes plain
    English to the LLM translator. Idempotent."""
    global _installed
    if _installed:
        return
    cmd.do = _patched_do
    _installed = True


def uninstall():
    global _installed
    if not _installed:
        return
    cmd.do = _original_do
    _installed = False
