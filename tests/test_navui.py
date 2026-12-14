"""Six-group navigation, bottom bar on phones, field names and kept drafts. Made-up data."""
import json
import re
import shutil
import subprocess

import pytest

from lifeos import cockpit, navui


def test_groups_cover_every_tab_once_and_aliases_resolve():
    code = navui.NAV_JS + "console.log(JSON.stringify({a:groupOf('tasks'),b:groupOf('recall'),c:groupOf('radar'),d:groupOf('nonsense'),e:groupOf('system')}))"
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    out = json.loads(subprocess.run(["node", "-"], input="const state={};const DATA={};const esc=x=>x;const document={addEventListener(){}};" + code, capture_output=True, text=True, encoding="utf-8", check=True).stdout)
    assert out == {"a": "plan", "b": "learn", "c": "direction", "d": "today", "e": "review"}


def test_phone_rail_is_a_bottom_bar_and_page_has_a_skip_link(demo):
    html = cockpit.render_cockpit_html(demo)
    assert "position:fixed!important" in html and "Skip to content" in html and html.count('class="skip"') == 1
    assert "min-height:44px" in navui.NAV_CSS


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_fields_get_names_and_drafts_survive_a_tab_switch():
    code = navui.NAV_JS + """
const field = (id, extra) => Object.assign({id, tagName:'INPUT', type:'text', value:'', attrs:{}, getAttribute(k){return this.attrs[k] || null}, setAttribute(k,v){this.attrs[k]=v}, previousElementSibling:null}, extra||{});
const a = field('h-sleep', {attrs:{placeholder:'Sleep last night (hours)'}}), b = field('q-note', {attrs:{'aria-label':'Note'}});
const el = {insertAdjacentHTML(){}, querySelectorAll:()=>[a,b], querySelector:()=>null};
document.getElementById = id => id === 'h-sleep' ? a : null;
state.drafts['h-sleep'] = '7.5';
afterRender(el);
console.log(JSON.stringify({name:a.attrs['aria-label'], kept:b.attrs['aria-label'], value:a.value}));
"""
    out = json.loads(subprocess.run(["node", "-"], input="const state={tab:'today'};const DATA={};const esc=x=>x;const document={addEventListener(){}};" + code, capture_output=True, text=True, encoding="utf-8", check=True).stdout)
    assert out == {"name": "Sleep last night (hours)", "kept": "Note", "value": "7.5"}
