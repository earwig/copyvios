import flask
import pytest
from toolforge_i18n import ToolforgeI18n  # pyright: ignore[reportPrivateImportUsage]

import copyvios
from copyvios import cookies, settings


@pytest.fixture
def app(monkeypatch):
    # Use language codes directly without fetching language metadata
    monkeypatch.setattr("toolforge_i18n._language_info._language_info", {})
    monkeypatch.setattr("toolforge_i18n._language_info._by_bcp47", {})
    app = copyvios.CopyviosFlask("copyvios")
    ToolforgeI18n(app, settings.interface_language_code)
    return app


def test_interface_language_precedence(app):
    with app.test_request_context("/?lang=en", headers={"Accept-Language": "fr"}):
        cookies.set_cookie(settings.INTERFACE_LANGUAGE, "ar")
        app.preprocess_request()
        assert flask.g.interface_language_code == "ar"

    with app.test_request_context("/?uselang=fi"):
        cookies.set_cookie(settings.INTERFACE_LANGUAGE, "ar")
        app.preprocess_request()
        assert flask.g.interface_language_code == "fi"


def test_save_and_reset_interface_language(app):
    with app.test_request_context(
        "/settings", method="POST", data={"interface_language": "ar"}
    ):
        app.preprocess_request()
        settings.process_settings()
        assert flask.g.interface_language_code == "ar"
        assert set(cookies.get_cookies()) == {settings.INTERFACE_LANGUAGE}

    with app.test_request_context(
        "/settings",
        method="POST",
        data={"interface_language": ""},
        headers={"Accept-Language": "fr"},
    ):
        cookies.set_cookie(settings.INTERFACE_LANGUAGE, "ar")
        app.preprocess_request()
        settings.process_settings()
        assert flask.g.interface_language_code == "fr"
        assert settings.INTERFACE_LANGUAGE not in cookies.get_cookies()
