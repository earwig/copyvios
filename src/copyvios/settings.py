__all__ = ["process_settings"]

from toolforge_i18n import message  # pyright: ignore[reportPrivateImportUsage]

from . import cookies
from .query import SettingsQuery

COOKIE_EXPIRY = 3 * 365  # Days


def process_settings() -> str | None:
    query = SettingsQuery.from_post_data()
    current_cookies = cookies.get_cookies()
    changes: set[str] = set()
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
