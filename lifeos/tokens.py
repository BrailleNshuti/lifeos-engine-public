"""One source of truth for how the Cockpit looks: palette (light and dark), type scale, spacing, shared parts.

Old variable names (--desk, --paper, --blue ...) stay as aliases so every tab keeps working while it moves to the new names."""

LIGHT = {
    "bg": "#F6F4EF", "surface": "#FFFFFF", "raised": "#FBFAF7", "ink": "#1B1F24", "muted": "#566070",
    "faint": "#5F6873", "line": "#E3DFD6", "line_strong": "#B9B3A6", "accent": "#1F5C6E", "on_accent": "#FFFFFF",
    "accent_soft": "#E4EEF0", "win": "#8A5E0E", "ok": "#2E7D4F", "warn": "#9A5800", "bad": "#B3261E",
    "rail": "#EFEDE6",
}
DARK = {
    "bg": "#111315", "surface": "#1A1D21", "raised": "#22262B", "ink": "#ECE8E1", "muted": "#A3ACB6",
    "faint": "#8F98A3", "line": "#2C3137", "line_strong": "#4A5159", "accent": "#7DBACB", "on_accent": "#0F1A1E",
    "accent_soft": "#1C3138", "win": "#E0B35A", "ok": "#6CC08F", "warn": "#E3A54A", "bad": "#F08A80",
    "rail": "#0D0F11",
}
FONT_SANS = 'ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif'
FONT_SERIF = 'ui-serif,"Iowan Old Style",Charter,Georgia,serif'
FONT_MONO = 'ui-monospace,"Cascadia Mono",SFMono-Regular,Menlo,Consolas,monospace'


def _vars(p):
    return (f"--bg:{p['bg']};--surface:{p['surface']};--raised:{p['raised']};--ink:{p['ink']};--muted:{p['muted']};"
            f"--faint:{p['faint']};--line:{p['line']};--line-strong:{p['line_strong']};--accent:{p['accent']};"
            f"--on-accent:{p['on_accent']};--accent-soft:{p['accent_soft']};--win:{p['win']};--ok:{p['ok']};"
            f"--warn:{p['warn']};--bad:{p['bad']};--rail:{p['rail']};")


_ALIASES = ("--desk:var(--bg);--paper:var(--surface);--paper-2:var(--raised);--surface-2:var(--raised);--surface-3:var(--raised);"
            "--rail-2:var(--rail);--rail-text:var(--ink);--blue:var(--accent);--steel:var(--accent);--red:var(--bad);--clay:var(--bad);"
            "--moss:var(--ok);--mint:var(--ok);--ochre:var(--warn);--copper:var(--win);--copper-ink:var(--win);"
            "--text:var(--ink);--mute:var(--muted);--dim:var(--faint);--on-paper:var(--ink);--on-paper-dim:var(--muted);")

TOKENS_CSS = (
    ":root{color-scheme:light;" + _vars(LIGHT) +
    f"--font-sans:{FONT_SANS};--font-display:{FONT_SANS};--font-serif:{FONT_SERIF};--font-mono:{FONT_MONO};"
    "--fs-1:.75rem;--fs-2:.875rem;--fs-3:1rem;--fs-4:1.125rem;--fs-5:1.375rem;--fs-6:1.75rem;--fs-7:2.25rem;"
    "--sp-1:4px;--sp-2:8px;--sp-3:12px;--sp-4:16px;--sp-6:24px;--sp-8:32px;"
    "--r:10px;--r-s:6px;--r-lg:14px;--gutter:clamp(18px,3.2vw,48px);"
    "--shadow:0 1px 2px rgba(20,24,30,.06);--pop:0 12px 32px -12px rgba(20,24,30,.22);"
    "--ease-in:cubic-bezier(.2,0,0,1);--ease-out:cubic-bezier(.4,0,1,1)}\n"
    "body.night{color-scheme:dark;" + _vars(DARK) + "--shadow:none;--pop:0 0 0 1px var(--line-strong)}\n"
    ":root,body.night{" + _ALIASES + "}\n"
)

BASE_CSS = """/* tokens: shared parts */
.empty-state{display:grid;gap:var(--sp-3);padding:var(--sp-4);border:1px dashed var(--line-strong);border-radius:var(--r);background:var(--raised)}.empty-state p{margin:0;color:var(--muted)}
.add-line{display:flex;gap:var(--sp-2);flex-wrap:wrap}.add-line .input{flex:1 1 200px;min-width:0}
body{background:var(--bg)}
.eyebrow{text-transform:none;font:600 var(--fs-2)/1.4 var(--font-sans);letter-spacing:0;color:var(--muted)}
.card{background:var(--surface);border-radius:var(--r);padding:var(--sp-6);box-shadow:var(--shadow)}
.hero{background:var(--surface);border-radius:var(--r-lg)}
.rail{background:var(--rail);color:var(--ink);border-right:1px solid var(--line)}
.brand .mono,.nav .mono{color:var(--muted)}.brand{border-bottom-color:var(--line)}.grp{color:var(--muted)}
.rail-tool{border-color:var(--line-strong);background:transparent;color:var(--ink)}.rail-tool:hover{background:var(--accent-soft)}
.nav{color:var(--muted)}.nav.on{color:var(--accent);background:var(--accent-soft);font-weight:700;border-left-color:var(--accent)}.nav:hover{background:var(--accent-soft)}.nav:hover{color:var(--ink);background:var(--accent-soft)}
.btn{transition:background-color 120ms var(--ease-in),border-color 120ms var(--ease-in)}
.btn:hover{background:var(--accent-soft);border-color:var(--accent);box-shadow:none}
.btn.primary{background:var(--accent);color:var(--on-accent);border-color:var(--accent)}.btn.primary:hover{background:var(--accent);filter:brightness(1.08)}
body.night .btn.primary{color:var(--on-accent)}
.chip,.dr-chip{border:1px solid var(--line);background:transparent;color:var(--muted);border-radius:999px;padding:8px 14px;font-size:var(--fs-2);cursor:pointer;transition:border-color 120ms var(--ease-in),background-color 120ms var(--ease-in)}
.chip:hover,.dr-chip:hover{border-color:var(--accent);color:var(--ink)}
.chip.on,.dr-chip.on{border-color:var(--accent);background:var(--accent-soft);color:var(--ink)}
:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
#view h1[tabindex="-1"]:focus{outline:none}
@media (prefers-reduced-motion:no-preference){::view-transition-old(root),::view-transition-new(root){animation-duration:280ms;animation-timing-function:var(--ease-in)}}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}::view-transition-group(*),::view-transition-old(*),::view-transition-new(*){animation:none!important}}
"""
