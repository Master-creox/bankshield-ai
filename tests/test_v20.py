"""v2.0.0 Professional Frontend Upgrade — 8 Layers tests.

Futuristic 4D purple-blue-golden SOC frontend: design tokens,
layout/navigation, KPI overview, live charts/feed, alert queue/cases,
fraud graph/rings, model monitoring/explainability, executive/
compliance/accessibility polish. Synthetic-data prototype only.
"""
from pathlib import Path

from fastapi.testclient import TestClient

from app.frontend import DESIGN_TOKENS, FRONTEND_LAYERS, frontend_manifest
from app.main import app

client = TestClient(app)
ROOT = Path(__file__).resolve().parent.parent
LAYER_IDS = ["design_system", "layout_navigation", "kpi_overview",
             "live_charts_feed", "alert_queue_cases",
             "fraud_graph_rings", "model_monitoring_explainability",
             "executive_compliance_accessibility"]


def test_health_and_manifest_8_layers():
    h = client.get("/api/v1/health").json()
    assert h["version"] == "2.0.0"
    assert h["phase"] == "professional-frontend-8-layers"
    cfg = client.get("/api/v1/frontend/config").json()
    assert cfg == frontend_manifest()
    assert cfg["version"] == "2.0.0" and cfg["layer_count"] == 8
    assert [layer["id"] for layer in cfg["layers"]] == LAYER_IDS
    assert [layer["layer"] for layer in cfg["layers"]] == list(range(1, 9))
    assert all(layer["apis"] for layer in cfg["layers"])
    assert cfg["external_assets"] is False
    assert cfg["data"] == "synthetic only" and cfg["prototype"] is True


def test_layer1_design_tokens():
    cfg = client.get("/api/v1/frontend/config").json()
    tokens = cfg["design_tokens"]
    assert tokens == DESIGN_TOKENS
    assert tokens["color"]["purple"] == "#7c3aed"
    assert tokens["color"]["blue"] == "#2563eb"
    assert tokens["color"]["gold"] == "#f2c14e"
    assert tokens["breakpoints_px"] == [640, 900, 1180]
    page = client.get("/").text
    for marker in ("--bs-purple:#7c3aed", "--bs-blue:#2563eb",
                   "--bs-gold:#f2c14e", "layer-design-system",
                   'data-layer="1"', "Design system / tokens"):
        assert marker in page, marker


def test_futuristic_4d_depth():
    cfg = client.get("/api/v1/frontend/config").json()
    depth = cfg["depth"]
    assert depth["style"] == "futuristic-4d"
    assert depth["glassmorphism"] is True
    assert depth["tilt_parallax"] is True
    assert depth["animated_gradients"] is True
    assert depth["perspective_graph"] is True
    assert depth["reduced_motion_respected"] is True
    assert depth["gimmick_overload"] is False
    page = client.get("/").text
    for marker in ("FUTURISTIC 4D DEPTH", "backdrop-filter:blur",
                   "perspective(1100px)", "rotateX", "rotateY",
                   "initTilt", "bsAurora", "translateZ",
                   "prefers-reduced-motion: reduce"):
        assert marker in page, marker


def test_layer2_layout_navigation():
    page = client.get("/").text
    assert 'class="side-rail"' in page and 'data-layer="2"' in page
    for anchor in ("#layer-design-system", "#overview", "#charts",
                   "#alerts-heading", "#fraud-rings", "#models",
                   "#executive-compliance"):
        assert f'href="{anchor}"' in page, anchor
    assert "position:fixed" in page and "max-width:1180px" in page
    assert 'id="lang-en"' in page and 'id="lang-hi"' in page


def test_layer3_kpi_overview():
    page = client.get("/").text
    assert 'data-layer="3"' in page and 'id="kpiccontext"' in page
    assert "/api/v1/analyst/queue-summary" in page
    assert "Protected ₹" in page and "P1 alerts" in page


def test_layer4_live_charts_feed():
    page = client.get("/").text
    assert 'data-layer="4"' in page
    for marker in ("scoreChart", "decisionChart", "healthscore",
                   "EventSource", "/api/v1/stats/series",
                   "/api/v1/phase5/health"):
        assert marker in page, marker


def test_layer5_alert_queue_cases():
    page = client.get("/").text
    assert 'data-layer="5"' in page
    for marker in ('id="alertsearch"', 'id="alertpriority"',
                   "alertcorrelation", "/api/v1/alerts/correlation",
                   "Bulk action on selected alerts", 'id="cases"'):
        assert marker in page, marker


def test_layer6_fraud_graph_rings():
    page = client.get("/").text
    assert 'data-layer="6"' in page and 'id="ringviz"' in page
    assert 'id="ringforecast"' in page
    assert "/api/v1/graph/fraud-rings/evolution" in page
    assert "/api/v1/graph/fraud-rings/forecast" in page
    assert "Review signal, not proof" in page
    assert "perspective(1000px) rotateX(7deg)" in page


def test_layer7_models_explainability():
    page = client.get("/").text
    assert 'data-layer="7"' in page and 'id="modelmonitoring"' in page
    assert 'id="explainability"' in page
    assert "refreshExplainability" in page
    assert "/api/v1/models/isolation-forest/explain" in page
    r = client.post("/api/v1/models/isolation-forest/explain",
                    json={"features": {"amount_vs_profile": 0.9,
                                       "velocity_1h": 0.8,
                                       "new_beneficiary": 1.0}})
    assert r.status_code == 200
    body = r.json()
    assert body["additivity_holds"] is True
    assert body["simulation"] is True and body["data"] == "synthetic only"


def test_layer8_executive_compliance_accessibility():
    page = client.get("/").text
    assert 'id="executive-compliance"' in page and 'data-layer="8"' in page
    for marker in ('id="executivesummary"', 'id="compliancemapping"',
                   "/api/v1/executive/summary",
                   "/api/v1/compliance/mapping",
                   "Certified: NO", "Skip to alert queue",
                   ":focus-visible", 'aria-live="polite"',
                   "prefers-reduced-motion"):
        assert marker in page, marker
    mapping = client.get("/api/v1/compliance/mapping").json()
    assert mapping["certified"] is False


def test_hindi_english_layer_labels():
    en = client.get("/api/v1/i18n/labels?lang=en").json()
    hi = client.get("/api/v1/i18n/labels?lang=hi").json()
    for key in ("professional_frontend", "design_system",
                "layout_navigation", "kpi_overview", "live_feed",
                "alert_cases", "fraud_graph", "explainability",
                "executive_compliance", "compliance_mapping"):
        assert key in en["labels"] and key in hi["labels"], key
    assert "certification nahi" in hi["labels"]["compliance_mapping"]
    assert hi["script"] == "latin"


def test_docs_readme_release_notes():
    notes = (ROOT / "RELEASE_NOTES_v2.0.0.md").read_text()
    assert "Professional Frontend Upgrade" in notes
    assert "8 Layers" in notes and "4D" in notes
    assert "not published to pypi" in notes.lower()
    doc = (ROOT / "docs" / "frontend-8-layers.md").read_text()
    for title in ("Design system", "Layout", "KPI", "Live charts",
                  "Alert queue", "Fraud graph", "explainability",
                  "Executive"):
        assert title.lower() in doc.lower(), title
    assert "synthetic" in doc.lower()
    readme = (ROOT / "README.md").read_text()
    assert "Professional Frontend Upgrade — 8 Layers (v2.0.0)" in readme
    changelog = (ROOT / "CHANGELOG.md").read_text()
    assert "## v2.0.0" in changelog
    assert len(FRONTEND_LAYERS) == 8
