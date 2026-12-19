from pathlib import Path
from streamlit.testing.v1 import AppTest


def test_entrypoint_and_sample_plan(tmp_path, monkeypatch):
    monkeypatch.setenv("WEALTH_DB",str(tmp_path/"test.db"))
    app = AppTest.from_file(Path(__file__).resolve().parents[1] / "app.py").run(timeout=20)
    assert not app.exception
    app.sidebar.button[1].click().run(timeout=20)
    assert not app.exception
    assert app.metric[0].value == "AED 15,000"
