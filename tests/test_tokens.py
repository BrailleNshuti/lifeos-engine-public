"""The Cockpit has one design-token module: palette, type scale, spacing, shared components."""
import re

from lifeos import cockpit, tokens


def _lum(h):
    rgb = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    rgb = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]


def _ratio(a, b):
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def _page(tmp_path):
    return cockpit.render_cockpit_html(tmp_path)


def test_palettes_have_the_same_keys_and_all_text_pairs_reach_aa():
    assert set(tokens.LIGHT) == set(tokens.DARK)
    for pal in (tokens.LIGHT, tokens.DARK):
        for fg in ("ink", "muted", "faint", "accent"):
            for bg in ("bg", "surface", "raised"):
                assert _ratio(pal[fg], pal[bg]) >= 4.5, (fg, bg, pal[fg], pal[bg])
        for fg in ("ok", "warn", "bad", "win"):
            assert _ratio(pal[fg], pal["surface"]) >= 4.5, fg
        assert _ratio(pal["on_accent"], pal["accent"]) >= 4.5


def test_page_uses_the_tokens_in_light_and_dark(tmp_path):
    css = _page(tmp_path)
    for pal in (tokens.LIGHT, tokens.DARK):
        assert pal["bg"].lower() in css.lower()
    assert "body.night" in css and "prefers-color-scheme" in css


def test_old_generic_look_is_gone(tmp_path):
    css = _page(tmp_path).lower()
    assert "radial-gradient" not in css
    assert "#5046e5" not in css and "#4f46e5" not in css
    assert "segoe ui variable" not in css.split("--font-sans:")[1][:80]


def test_system_font_stack_works_on_every_platform():
    assert "system-ui" in tokens.FONT_SANS and "ui-serif" in tokens.FONT_SERIF


def test_type_scale_and_spacing_exist():
    for n in range(1, 8):
        assert f"--fs-{n}:" in tokens.TOKENS_CSS
    for n in (1, 2, 3, 4, 6, 8):
        assert f"--sp-{n}:" in tokens.TOKENS_CSS


def test_chips_style_is_available_on_every_tab_without_the_practice_lab(tmp_path):
    assert ".dr-chip{" in _page(tmp_path)


def test_hex_colours_outside_the_token_blocks_do_not_grow(tmp_path):
    css = _page(tmp_path).split("<style>")[1].split("</style>")[0]
    css = css.replace(tokens.TOKENS_CSS, "")
    assert len(set(re.findall(r"#[0-9A-Fa-f]{6}\b", css))) <= 30


def test_buttons_do_not_lift_and_one_focus_ring_exists(tmp_path):
    css = _page(tmp_path)
    assert ".btn:hover{translateY" not in css and "btn:hover{transform:translateY" not in css
    assert ":focus-visible{outline:2px solid var(--accent)" in css.replace(" ", "")  or "outline:2px solid var(--accent)" in css


def test_motion_is_instant_when_the_system_asks(tmp_path):
    css = _page(tmp_path)
    assert "prefers-reduced-motion" in css and "::view-transition" in css


def test_follows_system_theme_until_the_owner_chooses(tmp_path):
    html = _page(tmp_path)
    assert "matchMedia('(prefers-color-scheme: dark)')" in html


def test_eyebrow_is_sentence_case_not_orange_caps(tmp_path):
    css = _page(tmp_path)
    assert "text-transform:none" in tokens.BASE_CSS.split(".eyebrow{")[1].split("}")[0]


def test_old_names_are_redefined_inside_dark_mode_so_they_follow_it():
    after_dark = tokens.TOKENS_CSS.split("body.night{", 1)[1]
    assert ":root,body.night{--desk:var(--bg)" in after_dark


def test_active_nav_item_is_readable_in_both_themes():
    assert ".nav.on{color:var(--accent);background:var(--accent-soft)" in tokens.BASE_CSS
