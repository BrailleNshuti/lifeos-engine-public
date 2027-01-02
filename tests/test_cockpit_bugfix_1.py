"""Bugs found by the first student review of the cockpit: check-in input lost, wrong error text, frozen server, tiny tap targets,
wrong sidebar highlight, UTC date in the evening. Made-up data."""
import json
import re
import shutil
import subprocess

import pytest

from lifeos import cockpit, polishui

HTML = None


def page(demo):
    global HTML
    HTML = HTML or cockpit.render_cockpit_html(demo)
    return HTML


def fn(html, name):
    m = re.search(r"(async )?function " + name + r"\(.*?\n}\n|(async )?function " + name + r"\([^\n]*", html, re.S)
    return m.group(0)


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_tapping_gym_or_energy_keeps_what_you_typed(demo):
    body = fn(page(demo), "setCk")
    code = ("let renders=0;function render(){renders++}const state={};"
            "const btns=[{dataset:{ck:'energy',v:'3'},classList:{toggle(c,on){this.on=on}}},{dataset:{ck:'energy',v:'4'},classList:{toggle(c,on){this.on=on}}}];"
            "const document={querySelectorAll:()=>btns};" + body +
            "setCk('energy',4);console.log(JSON.stringify({renders,state,a:btns[0].classList.on,b:btns[1].classList.on}));")
    out = json.loads(subprocess.run(["node", "-e", code], capture_output=True, text=True, encoding="utf-8", check=True).stdout)
    assert out["renders"] == 0 and out["state"]["ck"]["energy"] == 4 and out["a"] is False and out["b"] is True


def test_check_in_buttons_carry_their_group_and_value(demo):
    html = page(demo)
    assert 'data-ck="gym" data-v="yes"' in html and "data-ck=\"energy\" data-v=\"${n}\"" in html


def test_check_in_explains_what_is_missing_before_posting(demo):
    body = fn(page(demo), "submitCheckin")
    assert "Pick your energy" in body and "sleep" in body.lower() and body.index("Pick your energy") < body.index("apiPost")


def test_server_errors_are_shown_as_they_are_and_only_exports_get_the_export_hint(demo):
    body = fn(page(demo), "apiPost")
    assert "file:" in body and body.count("saved copy") == 1 and "d.error" in body
    assert "Could not confirm the save" in body


def test_served_cockpit_is_threaded_and_times_out_half_open_connections():
    src = open(cockpit.__file__, encoding="utf-8").read()
    assert "ThreadingHTTPServer" in src and "daemon_threads" in src and re.search(r"\btimeout = \d+", src)


def test_dates_in_the_page_use_the_local_day_not_utc(demo):
    assert "toISOString().slice(0,10)" not in page(demo)


def test_sidebar_follows_the_current_tab_from_the_first_paint(demo):
    body = fn(page(demo), "renderView")
    assert "classList.toggle('on'" in body and "aria-current" in body


def test_phone_controls_are_at_least_44px():
    assert "min-height:44px" in polishui.POLISH_CSS and ".chip" in polishui.POLISH_CSS and ".tap" in polishui.POLISH_CSS
