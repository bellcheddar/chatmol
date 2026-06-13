"""
ChatMol -- a natural-language chat frontend for PyMOL, backed by a local
Ollama model.

Setup is performed at import time so the plugin works whether it's loaded
via PyMOL's Plugin Manager (which calls __init_plugin__) or simply imported
from a ~/.pymolrc.py file.
"""

from . import commands, nl_router

_BANNER = (
    "[ChatMol] AI chat interface loaded.\n"
    "[ChatMol]   - Type plain English into the PyMOL command line, e.g.\n"
    "[ChatMol]       fetch 1abc and show it as a cartoon coloured by chain\n"
    "[ChatMol]   - Or use the explicit command:  ai <request>\n"
    "[ChatMol]   - Settings:  chatmol_config [key [value]]\n"
    "[ChatMol]   - Forget conversation context:  chatmol_reset"
)


def _setup():
    commands.register()
    nl_router.install()
    print(_BANNER)


_setup()


def __init_plugin__(app=None):
    """Called by PyMOL's Plugin Manager. Adds a settings dialog to the
    Plugin menu. Safe to skip if the GUI/Qt isn't available."""
    try:
        from pymol.plugins import addmenuitemqt
        from . import gui
        addmenuitemqt("ChatMol Settings", gui.show_settings_dialog)
    except Exception as exc:
        print("[ChatMol] menu item not added (%s)" % exc)
