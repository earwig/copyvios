from flask import Flask, request
from flask.sessions import SecureCookieSessionInterface, SessionMixin


class CopyviosSessionInterface(SecureCookieSessionInterface):
    def should_set_cookie(self, app: Flask, session: SessionMixin) -> bool:
        if request.endpoint == "static" and request.args.get("v"):
            return False
        return super().should_set_cookie(app, session)


class CopyviosFlask(Flask):
    session_interface = CopyviosSessionInterface()
    jinja_options = Flask.jinja_options | {
        "autoescape": True,
        "trim_blocks": True,
        "lstrip_blocks": True,
    }

    def get_send_file_max_age(self, filename: str | None) -> int | None:
        if request.args.get("v"):
            return 365 * 24 * 60 * 60
        return super().get_send_file_max_age(filename)
