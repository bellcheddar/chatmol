"""
A small Qt settings dialog for ChatMol, reachable from
Plugin > ChatMol Settings when installed via the Plugin Manager.

All settings can also be changed without the GUI via:
    chatmol_config <key>, <value>
"""

from pymol.Qt import QtWidgets

from . import config


def show_settings_dialog():
    cfg = config.get_all()
    dialog = QtWidgets.QDialog()
    dialog.setWindowTitle("ChatMol Settings")
    layout = QtWidgets.QFormLayout(dialog)

    host_edit = QtWidgets.QLineEdit(str(cfg["host"]))
    model_edit = QtWidgets.QLineEdit(str(cfg["model"]))

    temp_spin = QtWidgets.QDoubleSpinBox()
    temp_spin.setRange(0.0, 2.0)
    temp_spin.setSingleStep(0.05)
    temp_spin.setValue(float(cfg["temperature"]))

    timeout_spin = QtWidgets.QSpinBox()
    timeout_spin.setRange(5, 600)
    timeout_spin.setValue(int(cfg["timeout"]))

    history_spin = QtWidgets.QSpinBox()
    history_spin.setRange(0, 50)
    history_spin.setValue(int(cfg["max_history"]))

    auto_check = QtWidgets.QCheckBox("Auto-translate plain English typed in the command line")
    auto_check.setChecked(bool(cfg["auto"]))

    echo_check = QtWidgets.QCheckBox("Echo translated PyMOL commands before running them")
    echo_check.setChecked(bool(cfg["echo"]))

    debug_check = QtWidgets.QCheckBox("Debug: print raw LLM responses")
    debug_check.setChecked(bool(cfg["debug"]))

    layout.addRow("Ollama host", host_edit)
    layout.addRow("Model", model_edit)
    layout.addRow("Temperature", temp_spin)
    layout.addRow("Timeout (s)", timeout_spin)
    layout.addRow("Conversation memory (turns)", history_spin)
    layout.addRow(auto_check)
    layout.addRow(echo_check)
    layout.addRow(debug_check)

    buttons = QtWidgets.QDialogButtonBox(
        QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel
    )
    layout.addRow(buttons)

    def on_accept():
        config.set("host", host_edit.text().strip())
        config.set("model", model_edit.text().strip())
        config.set("temperature", temp_spin.value())
        config.set("timeout", timeout_spin.value())
        config.set("max_history", history_spin.value())
        config.set("auto", auto_check.isChecked())
        config.set("echo", echo_check.isChecked())
        config.set("debug", debug_check.isChecked())
        dialog.accept()

    buttons.accepted.connect(on_accept)
    buttons.rejected.connect(dialog.reject)

    dialog.exec_()
