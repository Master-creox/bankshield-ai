"""v1.9.0 Frontend Upgrade tests: purple-blue-golden responsive SOC
frontend, live charts, alert queue UI, fraud-ring graph UI, model
monitoring panels, Hindi/English toggle and accessibility.
Synthetic-data defensive prototype only."""
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
ROOT = Path(__file__).resolve().parent.parent


def test_health_and_frontend_config():
    h = client.get("/api/v1/health").json()
    assert h["version"] == "2.0.0"
    assert h["phase"] == "professional-frontend-8-layers"
    cfg = client.get("/api/v1/frontend/config").json()
    assert cfg["version"] == "2.0.0"
    assert cfg["theme"]["name"] == "purple-blue-golden"
    assert cfg["theme"]["purple"] == "#7c3aed"
    assert cfg["theme"]["blue"] == "#2563eb"
    assert cfg["theme"]["gold"] == "#f2c14e"
    assert cfg["layout"]["responsive"] is True
    assert cfg["layout"]["breakpoints_px"] == [640, 900, 1180]
    assert cfg["external_assets"] is False
    assert cfg["data"] == "synthetic only" and cfg["prototype"] is True
    for panel in ("live_charts", "fraud_ring_graph",
                  "model_monitoring", "alert_queue"):
        assert panel in cfg["panels"]


def test_dashboard_purple_blue_gold_theme():
    page = client.get("/").text
    assert "v2.0.0" in page and "Frontend Upgrade" in page
    assert "Purple + Blue + Golden" in page
    for colour in ("#7c3aed", "#2563eb", "#f2c14e", "#38bdf8"):
        assert colour in page
    assert "linear-gradient" in page and "radial-gradient" in page
    assert 'name="theme-color" content="#4c1d95"' in page


def test_dashboard_responsive_and_accessible():
    page = client.get("/").text
    assert 'name="viewport"' in page
    assert "@media(max-width:900px)" in page
    assert "@media(max-width:640px)" in page
    assert "prefers-reduced-motion" in page
    assert "Skip to alert queue" in page
    assert ":focus-visible" in page
    assert 'aria-live="polite"' in page
    assert 'role="img"' in page
    assert "table-wrap" in page


def test_dashboard_live_panels_and_apis():
    page = client.get("/").text
    for marker in ("scoreChart", "decisionChart", "healthscore",
                   "ringviz", "modelmonitoring", "refreshFrontend",
                   "/api/v1/phase5/health",
                   "/api/v1/graph/fraud-rings/visualization",
                   "/api/v1/models/monitoring",
                   "/api/v1/stats/series", "EventSource"):
        assert marker in page, marker
    assert "Golden transfer edges" in page
    assert "Review signal, not proof" in page


def test_alert_queue_search_filter_ui():
    page = client.get("/").text
    assert 'id="alertsearch"' in page
    assert 'id="alertpriority"' in page
    assert "renderAlerts" in page and "allAlerts" in page
    assert 'id="alertcount"' in page
    assert "Bulk action on selected alerts" in page


def test_hindi_english_toggle_labels():
    page = client.get("/").text
    assert 'id="lang-en"' in page and 'id="lang-hi"' in page
    assert "aria-pressed" in page and "bankshield-lang" in page
    en = client.get("/api/v1/i18n/labels?lang=en").json()
    hi = client.get("/api/v1/i18n/labels?lang=hi").json()
    for key in ("overview", "live_charts", "fraud_ring_graph",
                "model_monitoring", "health_score", "search_alerts"):
        assert key in en["labels"] and key in hi["labels"]
    assert "khojo" in hi["labels"]["search_alerts"]
    assert hi["script"] == "latin"


def test_frontend_docs_and_release_notes():
    notes = (ROOT / "RELEASE_NOTES_v1.9.0.md").read_text()
    assert "Frontend Upgrade" in notes
    assert "purple" in notes.lower() and "golden" in notes.lower()
    assert "not published to pypi" in notes.lower()
    doc = (ROOT / "docs" / "frontend.md").read_text()
    assert "synthetic" in doc.lower()
    assert "640" in doc and "900" in doc
