#! /usr/bin/env python
import functools
import hashlib
import json
import os
import time
import traceback
import urllib.parse
from typing import Any

import earwigbot.wiki.copyvios
import flask
import toolforge_i18n
from werkzeug import Response
from werkzeug.exceptions import HTTPException

from copyvios import api as copyvios_api
from copyvios import (
    attribution,
    auth,
    background,
    checker,
    cookies,
    highlighter,
    misc,
    sites,
)
from copyvios import settings as copyvios_settings
from copyvios.cache import cache
from copyvios.checker import T_POSSIBLE, T_SUSPECT, CopyvioCheckError, ErrorCode
from copyvios.query import CheckQuery
from copyvios.runtime import app, i18n

AnyResponse = Response | str | bytes

app.logger.info(f"Flask server started {time.asctime()}")

earwigbot.wiki.copyvios.globalize(num_workers=8)


@app.errorhandler(Exception)
def handle_errors(exc: Exception) -> AnyResponse | HTTPException:
    if isinstance(exc, HTTPException):
        return exc
    if app.debug:
        raise  # Use built-in debugger
    app.logger.exception("Caught exception:")
    error_page = flask.render_template(
        "error.html.jinja", traceback=traceback.format_exc()
    )
    return flask.make_response(error_page, 500)


@app.context_processor
def setup_context() -> dict[str, Any]:
    return {
        "T_POSSIBLE": T_POSSIBLE,
        "T_SUSPECT": T_SUSPECT,
        "ErrorCode": ErrorCode,
        "cache": cache,
        "dump_json": json.dumps,
        "get_attribution_info": attribution.get_attribution_info,
        "get_background": background.get_background,
        "get_cookies": cookies.get_cookies,
        "get_notice": misc.get_notice,
        "get_permalink": misc.get_permalink,
        "highlight_delta": highlighter.highlight_delta,
        "interface_languages": sorted(i18n.translations),
        "lang_autonym": toolforge_i18n.lang_autonym,  # pyright: ignore[reportPrivateImportUsage]
        "language_cookie": copyvios_settings.INTERFACE_LANGUAGE,
    }


@app.after_request
def add_new_cookies(response: Response) -> Response:
    for cookie in cookies.get_new_cookies():
        response.headers.add("Set-Cookie", cookie)
    return response


@app.after_request
def write_access_log(response: Response) -> Response:
    app.logger.debug(
        f"{time.asctime()} {flask.request.method} {flask.request.path} "
        f"{flask.request.values.to_dict()} -> {response.status_code}"
    )
    return response


@functools.lru_cache
def _get_hash(path: str, mtime: float) -> str:
    del mtime  # mtime is used as part of the cache key
    with open(path, "rb") as fp:
        return hashlib.sha1(fp.read()).hexdigest()


def external_url_handler(
    error: Exception, endpoint: str, values: dict[str, Any]
) -> str:
    if endpoint == "static" and "file" in values:
        assert app.static_folder is not None
        path = os.path.join(app.static_folder, values["file"])
        mtime = os.path.getmtime(path)
        hashstr = _get_hash(path, mtime)
        return f"/static/{values['file']}?v={hashstr}"
    raise error


app.url_build_error_handlers.append(external_url_handler)


@app.route("/")
def index() -> AnyResponse:
    sites.update_sites()
    query = CheckQuery.from_get_args()
    try:
        result = checker.do_check(query)
        error = None
    except CopyvioCheckError as exc:
        if exc.code == ErrorCode.NOT_LOGGED_IN:
            target = "/login?next=" + urllib.parse.quote_plus(
                "/?" + flask.request.query_string.decode(errors="ignore")
            )
            return flask.redirect(target, 302)
        app.logger.exception(f"Copyvio check failed on {query}")
        result = None
        error = exc

    return flask.render_template(
        "index.html.jinja",
        query=query,
        result=result,
        error=error,
        splash=not result,
    )


@app.route("/login", methods=["GET", "POST"])
def login() -> AnyResponse:
    try:
        redirect_url = (
            auth.oauth_login_start() if flask.request.method == "POST" else None
        )
        if redirect_url:
            return flask.redirect(redirect_url, 302)
    except Exception as e:
        app.logger.exception("OAuth login start failed")
        error_str = str(e)
    else:
        if flask.session.get("username") is not None:
            return flask.redirect("/", 302)
        error_str = flask.request.args.get("error")

    is_search = False
    if flask.request.args.get("next", "").startswith("/?"):
        next_query = dict(urllib.parse.parse_qsl(flask.request.args["next"]))
        if next_query.get("action") == "search":
            is_search = True

    return flask.render_template(
        "login.html.jinja", error=error_str, is_search=is_search
    )


@app.route("/logout", methods=["GET", "POST"])
def logout() -> AnyResponse:
    if flask.request.method == "POST":
        auth.clear_login_session()
        return flask.redirect("/", 302)
    else:
        return flask.render_template("logout.html.jinja")


@app.route("/oauth-callback")
def oauth_callback() -> AnyResponse:
    try:
        next_url = auth.oauth_login_end()
    except Exception as e:
        app.logger.exception("OAuth login end failed")
        return flask.redirect("/login?error=" + urllib.parse.quote_plus(str(e)), 302)
    else:
        return flask.redirect(next_url, 302)


@app.route("/settings", methods=["GET", "POST"])
def settings() -> AnyResponse:
    status = (
        copyvios_settings.process_settings() if flask.request.method == "POST" else None
    )
    sites.update_sites()
    return flask.render_template(
        "settings.html.jinja",
        status=status,
        default_site=cache.bot.wiki.get_site(),
        splash=True,
    )


@app.route("/api")
def api() -> AnyResponse:
    return flask.render_template("api_help.html.jinja")


@app.route("/api.json")
def api_json() -> AnyResponse:
    if not flask.request.args:
        return flask.render_template("api_help.html.jinja")

    format = flask.request.args.get("format", "json")
    if format in ["json", "jsonfm"]:
        sites.update_sites()
        try:
            result = copyvios_api.handle_api_request()
        except Exception as exc:
            app.logger.exception("API request failed")
            result = copyvios_api.format_api_error("unhandled_exception", exc)
    else:
        errmsg = f"Unknown format: {format!r}"
        result = copyvios_api.format_api_error("unknown_format", errmsg)

    if format == "jsonfm":
        return flask.render_template("api_result.html.jinja", result=result)
    resp = flask.make_response(json.dumps(result))
    resp.mimetype = "application/json"
    resp.headers["Access-Control-Allow-Origin"] = "*"
    return resp


if app.debug:
    # Silence browser 404s when testing
    @app.route("/favicon.ico")
    def favicon() -> AnyResponse:
        return app.send_static_file("favicon.ico")


if __name__ == "__main__":
    app.run()
