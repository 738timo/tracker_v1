def _resolve_layout(app):
    # Dash allows layout to be a callable; normalize to a component
    return app.layout() if callable(app.layout) else app.layout


def test_app_layout_builds():
    # Import the app module
    from src import app as app_module

    app = app_module.app
    layout = _resolve_layout(app)

    # Basic sanity checks
    assert layout is not None
    # Dash components have to_plotly_json; pages container does too when wrapped
    assert hasattr(layout, "to_plotly_json") or hasattr(layout, "children")
