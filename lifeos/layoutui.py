"""One shared layout layer, appended last, so every tab follows the same rules."""

LAYOUT_CSS = """
/* type: sans only, four levels */
#view h1{font:700 var(--fs-6)/1.15 var(--font-sans);letter-spacing:-.01em;margin:0;max-width:none}
#view h2,#view .card h2,#view .paper h2{font:600 var(--fs-4)/1.3 var(--font-sans);letter-spacing:0;margin:0}
#view h3,#view .goal h3{font:600 var(--fs-3)/1.35 var(--font-sans);margin:0}
#view .eyebrow,#view .mono,.grp,.brand .mono,#live-badge,.phone-tools .rail-tool,#view .pill,#view .chip-s,#view .exam-seal,#view .lf-chip,#view .dr-row small,#view .rd-row .m,#view .channel-mark,#view .lf-meal small{font-family:var(--font-sans);letter-spacing:0;text-transform:none}
#view .eyebrow,#view .mono{font-size:var(--fs-1);font-weight:500;color:var(--muted)}
#view .paper,#view .desk-paper,#view .note-body,#view .answer-sheet,#view .goal .why,#view .why-strip blockquote{font-family:var(--font-sans);font-style:normal;font-size:var(--fs-2);line-height:1.55}
/* page header: title is the tab name, one muted lead line */
#view .page-heading{margin:0 0 var(--sp-6);align-items:end}
#view .page-heading .lead{margin:var(--sp-1) 0 0;color:var(--muted);font-size:var(--fs-3);max-width:65ch}
/* heroes are plain headers, not boxed banners */
#view section.hero,#view .lf-hero{background:none;border:0;box-shadow:none;padding:0 0 var(--sp-2);margin:0;border-radius:0;display:grid;gap:var(--sp-2);align-content:start}
#view section.hero p,#view .lf-hero p{color:var(--muted);margin:0;max-width:65ch}
#view .week-focus h2{font-size:var(--fs-6)}
.t-o0{order:0}
/* one surface: the card */
#view :is(.card,.goal,.paper,.desk-paper,.focus-card){background:var(--surface);border:1px solid var(--line);border-radius:var(--r);padding:var(--sp-6);box-shadow:var(--shadow);display:grid;gap:var(--sp-3);align-content:start;margin:0}
#view details.card,#view .quiet-details.card{display:block;padding:var(--sp-4) var(--sp-6)}
#view details.card:not([open]),#view .quiet-details.card:not([open]){padding-block:var(--sp-2)}
#view :is(.compass,.lf,.atelier,.study-first,.grid,.goals,.lf-grid,.week-desk,.today-cols,.col-main,.col-side){gap:var(--sp-4)}
#view :is(.grid,.goals,.lf-grid,.week-desk,.study-first){align-items:start}
#view :is(.col-main,.col-side,.compass,.lf){align-items:stretch}
.btn,.tap{line-height:1.25;padding-block:var(--sp-2);text-align:center}
/* sub-tabs: underline, not buttons */
.subnav{gap:var(--sp-4);border-bottom:1px solid var(--line);margin:0 0 var(--sp-6);flex-wrap:nowrap;overflow-x:auto}
.subnav .chip,.subnav .chip.on{background:none!important;border:0;border-bottom:2px solid transparent;border-radius:0;padding:0;min-height:40px;color:var(--muted)!important}
.subnav .chip.on{color:var(--ink)!important;border-bottom-color:var(--accent)}
/* filter chips: one style */
#view :is(.chip,.dr-chip,.rd-tab):not(.subnav .chip){border:1px solid var(--line);border-radius:999px;background:transparent;color:var(--muted);min-height:32px;padding:0 var(--sp-3);font:500 var(--fs-2)/1 var(--font-sans)}
#view :is(.chip,.dr-chip,.rd-tab).on{background:var(--accent-soft);border-color:var(--accent);color:var(--ink)}
/* buttons never stretch */
#view :is(.card,.goal,.empty-state,.now-grid>div,.paper)>.btn{justify-self:start;width:auto}
#view :is(.pill,.chip-s){font-size:var(--fs-1);font-weight:600;border-radius:999px;padding:2px var(--sp-2)}
/* empty state: one muted line */
#view .empty,#view .empty-state p{color:var(--muted);font-size:var(--fs-2);margin:0}
/* exam warning: a calm note, not a red dashed seal */
#view .exam-seal{border:0;border-left:3px solid var(--warn);background:color-mix(in srgb,var(--warn) 8%,var(--surface));color:var(--ink);padding:var(--sp-3) var(--sp-4);border-radius:var(--r-s)}
/* Today: one soft block instead of a hard-coded green hero */

@media (max-width:759px){#live-badge{max-width:calc(100vw - 280px);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}#view h1{font-size:var(--fs-5)}#view :is(.card,.goal){padding:var(--sp-4)}#view .energy,#view .energy-row{flex-wrap:nowrap}}
"""
LAYOUT_CSS += """
#view .hz-card{margin-bottom:var(--sp-4)}
#view .up-text,#view .up-text small{display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;overflow:hidden;overflow-wrap:anywhere}
#view .up-text small{-webkit-line-clamp:1}
#view a.btn,#view a.chip{text-decoration:none}
#view .gymday{color:var(--ink);font:600 var(--fs-4)/1.3 var(--font-sans)}
#view .week-focus a.btn{text-decoration:none}
#view .goals{align-items:stretch}
"""

LAYOUT_CSS += """
/* Reading rhythm and reachable controls, shared by every desk. */
#view h1{font-size:clamp(1.7rem,2.4vw,2.25rem);line-height:1.13;text-wrap:balance;overflow-wrap:anywhere}
#view :is(.page-heading,.hero,.lf-hero) .lead{max-inline-size:62ch;line-height:1.55;text-wrap:pretty}
#view :is(.paper,.desk-paper,.note-body,.answer-sheet){font-size:var(--fs-3);line-height:1.65}
#view :is(.paper,.desk-paper,.note-body,.answer-sheet) :is(p,ul,ol){max-inline-size:70ch;overflow-wrap:break-word}
#view :is(.paper,.desk-paper,.note-body,.answer-sheet) :is(p,li) a:not(.btn,.chip){text-decoration:underline;text-underline-offset:.18em}
#view :is(p,li,td) :is(code,kbd){overflow-wrap:anywhere}
#view :is(.btn,.chip,.dr-chip,.rd-tab,.rail-tool){font-variant-numeric:tabular-nums}
#view :is(input,textarea,select,button,a,summary){scroll-margin-block:var(--sp-3)}
#view label:has(> :is(input.input,textarea.input,select.input)){color:var(--ink)}
#view .input::placeholder{color:var(--faint);opacity:1}
@media (pointer:coarse),(max-width:759px){
  #view :is(.chip,.dr-chip,.rd-tab):not(.subnav .chip),#view .btn.sm,.subnav :is(.chip,.chip.on){min-height:44px}
}
@media(max-width:759px){
  html{scroll-padding-block:calc(env(safe-area-inset-top) + 60px) calc(env(safe-area-inset-bottom) + 76px)}
  #view .page-heading{gap:var(--sp-3);flex-wrap:wrap}
  #view h1{font-size:clamp(1.5rem,5vw,1.8rem)}
}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto!important}}
@media(forced-colors:active){
  :focus-visible{outline:2px solid Highlight!important;outline-offset:3px}
  #view .chip[aria-pressed="true"],.nav[aria-current="page"]{outline:1px solid Highlight;outline-offset:-2px}
}
"""
