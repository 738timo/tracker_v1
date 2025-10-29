import importlib


def test_settings_defaults(monkeypatch):
    # Clear env to check defaults
    for k in ("FLASK_ENV", "DASH_DEBUG", "HOST", "PORT", "DEFAULT_CURRENCY"):
        monkeypatch.delenv(k, raising=False)

    settings = importlib.reload(importlib.import_module("src.config.settings"))

    assert settings.FLASK_ENV == "development"
    assert settings.DASH_DEBUG is True
    assert settings.HOST == "127.0.0.1"
    assert settings.PORT == 8050
    assert settings.DEFAULT_CURRENCY == "CHF"


def test_settings_overrides(monkeypatch):
    monkeypatch.setenv("FLASK_ENV", "production")
    monkeypatch.setenv("DASH_DEBUG", "false")
    monkeypatch.setenv("HOST", "0.0.0.0")
    monkeypatch.setenv("PORT", "9000")
    monkeypatch.setenv("DEFAULT_CURRENCY", "USD")

    settings = importlib.reload(importlib.import_module("src.config.settings"))

    assert settings.FLASK_ENV == "production"
    assert settings.DASH_DEBUG is False
    assert settings.HOST == "0.0.0.0"
    assert settings.PORT == 9000
    assert settings.DEFAULT_CURRENCY == "USD"
