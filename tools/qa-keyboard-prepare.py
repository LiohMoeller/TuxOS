"""Inject a single diagnostic call in a copy of the exact native host harness."""
from pathlib import Path

source=Path("tests/boot.py").read_text()
anchor='                    wait_for("KCM_CREDENTIAL_CHANNEL", 60)'
assert source.count(anchor)==1
# Existing host performs normal installed login and genuine backup/users UI up
# to this point. The signed guest then executes only the disposable helper.
code="""                    import runpy
                    from pathlib import Path as QAPath
                    helper = runpy.run_path(str(QAPath("tools/qa-keyboard-host.py")))
                    helper["run"](out, qmp, press, click_label, close_native, native_text, wait_for, kcm_channel)
                    raise SystemExit(0) # diagnostic only, never qualification/release
"""
Path("tests/boot-keyboard-qa.py").write_text(source.replace(anchor,code+anchor))
