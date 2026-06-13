"""
PyMOL command-line entry points for ChatMol:

  ai <request>            translate <request> with the LLM and run it
  chatmol <request>        alias for `ai`
  chatmol_config [k [v]]   show/get/set ChatMol settings
  chatmol_reset            clear conversation history
"""

from pymol import cmd

from . import config, nl_router


def ai(*args, **kwargs):
    """Translate a natural-language request into PyMOL command(s) and run them.

    usage: ai <free-form request>
    """
    # PyMOL's command-line parser splits unquoted top-level commas into
    # separate arguments; rejoin them so commas typed in plain English
    # ("color it red, blue and green") survive intact.
    query = ", ".join(str(a) for a in args).strip()
    if not query:
        print("[ChatMol] usage: ai <natural language request>")
        return
    nl_router.run_natural_language(query)


def chatmol_config(key="", value="", *args, **kwargs):
    """Show or change ChatMol settings.

    usage:
      chatmol_config                 list all settings
      chatmol_config <key>           show one setting
      chatmol_config <key>, <value>  change a setting
    """
    key = str(key).strip()
    value = ", ".join([str(value)] + [str(a) for a in args]).strip() if (value or args) else ""

    if not key:
        cfg = config.get_all()
        for k in sorted(cfg):
            print("[ChatMol] %-12s = %r" % (k, cfg[k]))
        return

    if not value:
        cfg = config.get_all()
        if key not in cfg:
            print("[ChatMol] unknown setting %r. Known settings: %s" % (key, ", ".join(sorted(cfg))))
            return
        print("[ChatMol] %s = %r" % (key, cfg[key]))
        return

    try:
        new_value = config.set(key, value)
    except (KeyError, ValueError) as exc:
        print("[ChatMol] %s" % exc)
        return
    print("[ChatMol] %s = %r" % (key, new_value))


def chatmol_reset():
    """Clear ChatMol's conversation history (does not affect the PyMOL session)."""
    nl_router.clear_history()
    print("[ChatMol] conversation history cleared.")


def register():
    cmd.extend("ai", ai)
    cmd.extend("chatmol", ai)
    cmd.extend("chatmol_config", chatmol_config)
    cmd.extend("chatmol_reset", chatmol_reset)
