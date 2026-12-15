import flask
import pytest
from bs4 import BeautifulSoup
from jinja2.nodes import EvalContext

import copyvios


@pytest.fixture
def app():
    return copyvios.CopyviosFlask("copyvios")


def test_html_templates_autoescape(app):
    env = app.jinja_env
    for name in env.list_templates(extensions=["html", "jinja"]):
        assert EvalContext(env, name).autoescape, name


@pytest.mark.parametrize("resolved", [True, False])
def test_form_preserves_title(app, resolved):
    title = 'The "Chirping" Crickets & Friends'
    with app.test_request_context():
        flask.g.page = {"title": title} if resolved else None
        html = flask.render_template(
            "support/cv_form.html.jinja",
            query={
                "title": "Redirect" if resolved else title,
                "orig_lang": "en",
                "project": "wikipedia",
            },
            cache={},
            message=str,
        )

    field = BeautifulSoup(html, "html.parser").find("input", attrs={"name": "title"})
    assert field is not None and field["value"] == title
