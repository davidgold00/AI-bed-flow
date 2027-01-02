"""The checklist evaluates only the selected scope until all sections are requested."""
from pathlib import Path

from streamlit.testing.v1 import AppTest

from halvian.requirements import PASS, REQUIREMENTS, Requirement, Result


def test_checklist_runs_selected_section_then_all(monkeypatch):
    checked = []

    def evaluate(req):
        checked.append(req.id)
        return Result(PASS, "Test result")

    monkeypatch.setattr(Requirement, "evaluate", evaluate)
    page = Path(__file__).resolve().parents[1] / "results" / "requirements.py"
    app = AppTest.from_file(page).run()
    assert not app.exception
    section = app.selectbox[0].value
    assert checked == [r.id for r in REQUIREMENTS if r.section == section]
    checked.clear()
    app.selectbox[0].select("All sections").run()
    assert not app.exception
    # S2 uses the page's separate impact check rather than Requirement.evaluate.
    assert checked == [r.id for r in REQUIREMENTS if r.id != "S2"]
