__all__ = ["interface_language_code", "process_settings"]

import flask
import toolforge_i18n
from toolforge_i18n import message  # pyright: ignore[reportPrivateImportUsage]

from . import cookies
from .query import SettingsQuery

COOKIE_EXPIRY = 3 * 365  # Days
INTERFACE_LANGUAGE = "CopyviosInterfaceLanguage"


def interface_language_code(translations: dict[str, dict[str, str]]) -> str:
    if "uselang" not in flask.request.args:
        preference = cookies.get_cookies().get(INTERFACE_LANGUAGE)
        if preference and preference.value in translations:
            return preference.value
    return toolforge_i18n.interface_language_code_from_request(translations)  # pyright: ignore[reportPrivateImportUsage]


def process_settings() -> str | None:
    query = SettingsQuery.from_post_data()
    current_cookies = cookies.get_cookies()
    changes: set[str] = set()
    if query.interface_language is not None:
        language = query.interface_language
        translations = flask.current_app.extensions["toolforge_i18n"].translations
        previous = current_cookies.get(INTERFACE_LANGUAGE)
        if language and language not in translations:
            flask.abort(400)
        if language != (previous.value if previous else ""):
            if language:
                cookies.set_cookie(INTERFACE_LANGUAGE, language, COOKIE_EXPIRY)
            else:
                cookies.delete_cookie(INTERFACE_LANGUAGE)
            flask.g.interface_language_code = interface_language_code(translations)
            changes.add("settings-updated-interface-language")
    if query.lang:
        key = "CopyviosDefaultLang"
        if key not in current_cookies or current_cookies[key].value != query.lang:
            cookies.set_cookie(key, query.lang, COOKIE_EXPIRY)
            changes.add("settings-updated-site")
    if query.project:
        key = "CopyviosDefaultProject"
        if key not in current_cookies or current_cookies[key].value != query.project:
            cookies.set_cookie(key, query.project, COOKIE_EXPIRY)
            changes.add("settings-updated-site")
    if query.background:
        key = "CopyviosBackground"
        if key not in current_cookies or current_cookies[key].value != query.background:
            cookies.set_cookie(key, query.background, COOKIE_EXPIRY)
            cookies.delete_cookie("EarwigBackgroundCache")  # Old name
            changes.add("settings-updated-background")
    if changes:
        return message(
            "settings-updated", list_changes=[message(key) for key in sorted(changes)]
        )
    return None
