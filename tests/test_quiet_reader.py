"""Quiet reading uses existing local source data and stores only viewing preferences."""
import json
import shutil
import subprocess

import pytest

from lifeos import cockpit, learnui


def test_quiet_reader_exposes_local_section_navigation(demo):
    page = cockpit.render_cockpit_html(demo)
    assert 'studyReader(selected)' in page
    assert 'Open quiet reader' in page
    assert 'aria-label="Source contents"' in page


def test_quiet_reader_bookmarks_ordinal_not_source_text_and_ignores_fenced_headings():
    node = shutil.which("node")
    if not node:
        pytest.skip("node not installed")
    run = subprocess.run([node, "-e", learnui.LEARN_JS + r"""
      const source={sha256:'a'.repeat(64),path:'private-name.md',
        content:'Opening text\n## Same\nAlpha\n~~~text\n# Not a heading\n~~~\n### Same\nOmega'};
      const saved={};
      const localStorage={getItem:k=>saved[k],setItem:(k,v)=>saved[k]=v};
      const sections=studyReaderSections(source.content);
      const key=studyReaderKey(source);
      studyReaderRemember(key,2);
      console.log(JSON.stringify({labels:sections.map(s=>s.title), picked:studyReaderPosition(key,sections.length),
        stale:studyReaderPosition(key,1), stored:Object.values(saved).join('')}));
    """], check=True, capture_output=True, text=True)
    data = json.loads(run.stdout)
    assert data == {"labels": ["Overview", "Same", "Same"], "picked": 2, "stale": 0,
                    "stored": '{"' + 'a' * 64 + '":2}'}
