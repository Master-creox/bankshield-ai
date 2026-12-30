"""Professional Frontend Upgrade in 8 layers (v2.0.0).

Server-rendered SOC frontend manifest: design tokens, layer catalogue
and accessibility contract for the purple + blue + golden dashboard.
No external assets, no CDN, no tracking. Defensive prototype,
synthetic data only; no real bank system is connected.
"""
from __future__ import annotations

VERSION = "2.0.0"
PHASE = "professional-frontend-8-layers"
RELEASE = "Professional Frontend Upgrade — 8 Layers"

DESIGN_TOKENS = {
    "color": {
        "purple": "#7c3aed", "purple_deep": "#4c1d95",
        "blue": "#2563eb", "blue_deep": "#1e40af",
        "gold": "#f2c14e", "gold_light": "#ffe29a",
        "cyan": "#38bdf8", "ink": "#07051a",
        "surface": "rgba(24,16,64,.88)",
        "text": "#f7f2ff", "muted": "#c9bfe8",
        "danger": "#ff5c5c", "warning": "#ffb84d",
        "success": "#7dd87d",
    },
    "radius_px": {"sm": 10, "md": 14, "lg": 18, "xl": 26, "pill": 999},
    "spacing_px": [4, 8, 12, 16, 22, 28, 36],
    "breakpoints_px": [640, 900, 1180],
    "typography": {
        "font_stack": "system-ui, Segoe UI, Roboto, sans-serif",
        "display": "clamp(32px,5vw,56px)",
        "section": "clamp(20px,2.4vw,28px)",
        "body": "15px", "caption": "13px",
    },
    "elevation": {
        "card": "0 14px 36px rgba(0,0,0,.25)",
        "hero": "0 24px 70px rgba(0,0,0,.38)",
    },
}

FRONTEND_LAYERS = [
    {"layer": 1, "id": "design_system", "anchor": "layer-design-system",
     "title": "Design system / tokens",
     "summary": "Purple-blue-golden tokens, typography, radius, spacing "
                "and elevation shared by every panel.",
     "apis": ["/api/v1/frontend/config"]},
    {"layer": 2, "id": "layout_navigation", "anchor": "layer-layout",
     "title": "Layout / navigation",
     "summary": "Sticky topbar, desktop side-rail with 8-layer "
                "navigation, tenant/API-key controls, language toggle.",
     "apis": ["/api/v1/frontend/config"]},
    {"layer": 3, "id": "kpi_overview", "anchor": "overview",
     "title": "KPI / overview",
     "summary": "Scored/allowed/step-up/held/blocked KPI cards, open "
                "and P1 alerts, protected amount, queue context.",
     "apis": ["/api/v1/stats", "/api/v1/analyst/queue-summary"]},
    {"layer": 4, "id": "live_charts_feed", "anchor": "charts",
     "title": "Live charts / feed",
     "summary": "Health-score ring, score-distribution and decision-mix "
                "canvas charts with bar fallback, SSE live event feed.",
     "apis": ["/api/v1/stats/series", "/api/v1/phase5/health",
              "/api/v1/events/stream"]},
    {"layer": 5, "id": "alert_queue_cases", "anchor": "alerts-heading",
     "title": "Alert queue / cases",
     "summary": "Searchable, priority-filtered alert queue with bulk "
                "actions, saved filters, cases and alert correlation.",
     "apis": ["/api/v1/alerts", "/api/v1/alerts/correlation",
              "/api/v1/cases", "/api/v1/filters"]},
    {"layer": 6, "id": "fraud_graph_rings", "anchor": "fraud-rings",
     "title": "Fraud graph / rings",
     "summary": "Fraud-ring SVG graph (golden transfer, blue shared-IP, "
                "purple shared-device), evolution and forecast context. "
                "Review signal, not proof.",
     "apis": ["/api/v1/graph/fraud-rings/visualization",
              "/api/v1/graph/fraud-rings/evolution",
              "/api/v1/graph/fraud-rings/forecast"]},
    {"layer": 7, "id": "model_monitoring_explainability",
     "anchor": "models",
     "title": "Model monitoring / explainability",
     "summary": "F1/PSI/latency/error monitoring panels plus SHAP-like "
                "additive feature-contribution explainability simulation.",
     "apis": ["/api/v1/models/monitoring",
              "/api/v1/models/{name}/explain"]},
    {"layer": 8, "id": "executive_compliance_accessibility",
     "anchor": "executive-compliance",
     "title": "Executive / compliance / accessibility polish",
     "summary": "Executive summary, honest compliance mapping "
                "(not certification), incident exports, skip link, "
                "focus-visible, aria-live and reduced-motion support.",
     "apis": ["/api/v1/executive/summary",
              "/api/v1/compliance/mapping",
              "/api/v1/phase5/executive-report"]},
]


def frontend_manifest() -> dict:
    """v2.0.0 professional 8-layer frontend manifest."""
    return {
        "version": VERSION, "phase": PHASE, "release": RELEASE,
        "theme": {"name": "purple-blue-golden",
                  "purple": DESIGN_TOKENS["color"]["purple"],
                  "blue": DESIGN_TOKENS["color"]["blue"],
                  "gold": DESIGN_TOKENS["color"]["gold"],
                  "gradients": True},
        "design_tokens": DESIGN_TOKENS,
        "layers": FRONTEND_LAYERS,
        "layer_count": len(FRONTEND_LAYERS),
        "layout": {"responsive": True,
                   "breakpoints_px": DESIGN_TOKENS["breakpoints_px"],
                   "sticky_topbar": True, "side_rail": True,
                   "table_scroll": True},
        "panels": ["design_system", "layout_navigation", "kpi_overview",
                   "health_score", "live_charts", "decision_mix",
                   "live_feed", "alert_queue", "cases",
                   "alert_correlation", "fraud_ring_graph",
                   "model_monitoring", "explainability",
                   "executive_summary", "compliance_mapping",
                   "recent_decisions"],
        "languages": ["en", "hi"], "hindi_script": "roman",
        "accessibility": ["skip_link", "focus_visible", "aria_live",
                          "canvas_fallback_bars", "reduced_motion",
                          "keyboard_buttons", "labelled_graphs",
                          "semantic_landmarks"],
        "depth": {"style": "futuristic-4d", "glassmorphism": True,
                  "tilt_parallax": True, "animated_gradients": True,
                  "glow": True, "perspective_graph": True,
                  "reduced_motion_respected": True,
                  "gimmick_overload": False},
        "external_assets": False, "data": "synthetic only",
        "prototype": True,
        "note": "defensive prototype frontend; no real bank "
                "system is connected",
    }
