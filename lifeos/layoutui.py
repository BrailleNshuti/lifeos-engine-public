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
/* Today: one focal point, quiet secondary rows (design pass 14 Dec) */
/* 1. Hero: task first, time picker last, bigger title, one deliberate accent */
#view .week-focus{display:flex;flex-direction:column;align-items:flex-start;gap:var(--sp-3);padding:var(--sp-8);
  background:linear-gradient(160deg,color-mix(in srgb,var(--accent) 13%,var(--surface)),var(--surface) 70%);
  border:1px solid color-mix(in srgb,var(--accent) 30%,var(--line));border-radius:var(--r-lg)}
#view .week-focus>.commitment-meta{order:1;margin:0;font:600 var(--fs-1)/1.4 var(--font-sans);color:var(--accent)}
#view .week-focus>h2{order:2;font:700 clamp(1.75rem,2.6vw,2.375rem)/1.12 var(--font-sans);letter-spacing:-.015em;max-width:24ch}
#view .week-focus>p:not(.commitment-meta){order:3;margin:0;color:var(--muted);font-size:var(--fs-3)}
#view .week-focus>div:not(.week-budget){order:4;margin-top:var(--sp-2)}
#view .week-focus>.week-label{order:5;margin-top:var(--sp-4);padding-top:var(--sp-4);border-top:1px solid var(--line);align-self:stretch;font-size:var(--fs-1);font-weight:500}
#view .week-focus>.week-budget{order:6;margin-top:calc(-1 * var(--sp-1))}
#view .week-focus .btn.primary{min-height:44px;padding:0 var(--sp-6);font-size:var(--fs-3)}

/* 2. Time budget: a segmented control with a visible selected state */
#view .week-budget{display:inline-flex;gap:2px;padding:3px;border:1px solid var(--line-strong);border-radius:999px;background:var(--bg)}
#view .week-budget .btn{min-height:32px;padding:0 var(--sp-3);border:0;border-radius:999px;background:transparent;color:var(--muted);font-weight:500}
#view .week-budget .btn:hover{background:var(--raised);color:var(--ink)}
#view .week-budget .btn[aria-pressed="true"]{background:var(--ink);color:var(--bg);font-weight:600}
@media (pointer:coarse),(max-width:759px){#view .week-budget .btn{min-height:44px}}

/* 3. Disclosures: chevron instead of "+", one size, tucked under their owner */
#view .quiet-details>summary{display:flex;align-items:center;gap:var(--sp-2);min-height:36px;font:500 var(--fs-2)/1.3 var(--font-sans);color:var(--muted)}
#view .quiet-details>summary:hover{color:var(--ink)}
#view .quiet-details>summary::before{content:"";flex:none;width:6px;height:6px;margin:0 4px 0 2px;border-right:1.5px solid currentColor;border-bottom:1.5px solid currentColor;transform:rotate(-45deg);font:inherit}
#view .quiet-details[open]>summary::before{content:"";transform:rotate(45deg)}
#view .col-main>.t-o1{margin-top:calc(-1 * var(--sp-3));padding-left:var(--sp-8)}
#view .col-main>.t-o1 summary{font-size:var(--fs-1);min-height:28px}
#view #upcoming{gap:var(--sp-2)}
#view #upcoming .quiet-details>summary{font-size:var(--fs-1);min-height:32px}
#view #upcoming>.quiet-details{border-top:1px solid var(--line);padding-top:var(--sp-1)}
#view #upcoming>.quiet-details+.quiet-details{border-top:0;padding-top:0}

/* 4. Upcoming rows: one line, date as a status pill */
#view #upcoming .cap-list li{align-items:center;flex-wrap:nowrap;padding:var(--sp-2) 0}
#view #upcoming .up-text{-webkit-line-clamp:1;font-weight:500}
#view #upcoming .up-text small{font-weight:400;font-size:var(--fs-1)}
#view #upcoming .cap-act b{flex:none;font:600 var(--fs-1)/1 var(--font-sans);padding:5px 9px;border-radius:999px;background:var(--raised);color:var(--muted);white-space:nowrap}
#view #upcoming li[data-due="today"] .cap-act b{background:color-mix(in srgb,var(--warn) 12%,transparent);color:var(--warn)}
#view #upcoming li[data-due="soon"] .cap-act b{background:color-mix(in srgb,var(--ink) 10%,transparent);color:var(--ink)}
#view #upcoming li.late .cap-act b,#view #upcoming li[data-due="late"] .cap-act b{background:color-mix(in srgb,var(--bad) 16%,transparent);color:var(--bad)}
#view #upcoming>div>.eyebrow{margin:0}

/* 5. Sidebar tools: quiet left-aligned list (desktop rail only) */
@media (min-width:760px){
.rail .rail-tools{display:flex;flex-direction:column;gap:0;margin-top:var(--sp-3);padding-top:var(--sp-3)}
.rail .rail-tool{justify-content:flex-start;min-height:34px;padding:0 11px;border:0;border-radius:var(--r-s);font:500 var(--fs-2)/1 var(--font-sans);color:var(--muted);opacity:1}
.rail .rail-tool:hover{color:var(--ink)}
}
#live-badge{border:0!important;background:transparent!important;color:var(--muted)!important;font:500 var(--fs-1)/1 var(--font-sans)!important;min-height:28px;display:inline-flex;align-items:center;gap:6px}
#live-badge:not(.hot)::before{content:"";width:6px;height:6px;border-radius:50%;background:var(--ok)}

/* 6. Capture: one row, inbox as a quiet link */
@media (min-width:760px){#view .cap-card[aria-label="Capture"]{grid-template-columns:minmax(0,1fr) auto;align-items:center;gap:var(--sp-2) var(--sp-3);padding:var(--sp-3) var(--sp-4)}
#view .cap-card[aria-label="Capture"]>:not(form,.capture-inline-trigger){grid-column:1/-1}
}
#view .cap-card[aria-label="Capture"] .capture-inline-trigger{border-color:transparent;background:none;color:var(--muted);font-weight:500;padding:0 var(--sp-2)}
#view .cap-card[aria-label="Capture"] .capture-inline-trigger:hover{color:var(--ink);background:var(--raised)}
#view .cap-card[aria-label="Capture"] .input{border-color:var(--line-strong);background:var(--bg)}

/* 7. Header: smaller, the date carries it */
#view .compass>.page-heading{margin-bottom:var(--sp-5)}
#view .compass>.page-heading .btn{border-color:var(--line-strong);color:var(--muted);font-weight:500}

/* 8. Schedule card: calmer timeline, one emphasis */
#view .now-card .q{font:600 var(--fs-4)/1.35 var(--font-sans)}
#view .now-card .slot{font-weight:400;font-size:var(--fs-2);padding:var(--sp-2) 0;background:none}
#view .now-card .slot .t{font:500 var(--fs-1)/1.6 var(--font-sans);color:var(--muted);min-width:44px;font-variant-numeric:tabular-nums}
#view .now-card .slot.next:first-of-type,#view .now-card .slot.next:not(.slot.next~.slot){font-weight:600}
#view .now-card .slot.next~.slot.next{font-weight:400}
#view .now-card .recommendation b{font-size:var(--fs-3)}
#view .now-card .recommendation p{font-size:var(--fs-1);display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;overflow:hidden}
/* follow-ups after first render */
#view .week-focus>.week-label{max-width:none}
#view #upcoming .up-text{display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#view #upcoming .up-text small{display:inline;margin-left:var(--sp-2)}
#view #upcoming .quiet-details{margin:0}
#view #upcoming .quiet-details p.empty{margin:0 0 var(--sp-2)}
#view #upcoming{grid-template-columns:minmax(0,1fr)}#view #upcoming>*,#view #upcoming .cap-list,#view #upcoming .cap-list li>span:first-child{min-width:0}
@media (max-width:759px){#view #upcoming .cap-list li{display:flex}}
#view #upcoming .cap-list{grid-template-columns:minmax(0,1fr)}#view #upcoming .cap-list li{min-width:0}#view #upcoming .up-text{flex:1 1 0}
@media (max-width:759px){#view #upcoming .up-text{white-space:normal;overflow-wrap:anywhere}#view #upcoming .up-text small{display:block;margin-left:0}}
@media(forced-colors:active){
  :focus-visible{outline:2px solid Highlight!important;outline-offset:3px}
  #view .chip[aria-pressed="true"],.nav[aria-current="page"]{outline:1px solid Highlight;outline-offset:-2px}
}
"""

LAYOUT_CSS += """
/* Today uses DOM order for both keyboard and responsive reading. */
#view .today-layout{display:grid;grid-template-columns:minmax(0,1fr);gap:var(--sp-4);align-items:start}
#view .today-layout>*{min-width:0;margin:0}
#view .today-layout .today-main{background:color-mix(in srgb,var(--accent) 8%,var(--surface));
  border-color:color-mix(in srgb,var(--accent) 30%,var(--line));gap:var(--sp-3);padding:var(--sp-6)}
#view .today-main h2{font-size:clamp(1.35rem,3vw,2rem);line-height:1.2;overflow-wrap:anywhere}
#view .today-main p{margin:0;overflow-wrap:anywhere}
#view .today-main-cta,#view .today-actions{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
#view .today-main-cta:empty,#view .today-actions:empty{display:none}
#view .today-main .btn,#view .today-layout summary,#view #today-gentle{min-height:44px;min-width:44px}
#view .today-main .btn{white-space:normal;overflow-wrap:anywhere;max-width:100%}
#view .today-actions .btn{font-size:var(--fs-1);background:transparent;color:var(--ink)}
#view .today-main [role=timer]{font-size:var(--fs-4);font-variant-numeric:tabular-nums}
#view .today-work-links,#view .today-classes{padding:0;list-style:none;display:grid;gap:8px;margin:0}
#view .today-work-links li{display:flex;gap:8px;align-items:center;flex-wrap:wrap}
#view .today-classes li{overflow-wrap:anywhere}
#view .today-dates .cap-list li{align-items:flex-start;flex-wrap:wrap;gap:6px 12px}
#view .today-dates .up-text,#view .today-dates .up-text small{display:block;white-space:normal;overflow:visible}
#view .today-dates .cap-act{flex-wrap:wrap;min-width:0;max-width:100%}
#view .today-dates .cap-act b{white-space:normal;overflow-wrap:anywhere}
#view .today-tools{min-width:0}
#view .today-tools>details{margin-top:8px}
#view .today-tools .primary{font-weight:500}
@media(min-width:1100px){
  #view .today-layout{grid-template-columns:minmax(0,1.15fr) minmax(0,1fr)}
  #view .today-capture,#view .today-tools{grid-column:1/-1}
}
@media(max-width:759px){
  #view .today-page>.page-heading{margin-bottom:var(--sp-2)}
  #view .today-layout .today-main{padding:var(--sp-4)}
  #view .today-main-cta .primary{width:100%;justify-content:center}
}
"""

LAYOUT_CSS += """
/* Study and Exams share a primary desk before supporting evidence. */
#view .learn-desk{display:grid;grid-template-columns:minmax(0,1fr);gap:var(--sp-4);align-items:start}
#view .learn-desk>*{min-width:0;margin:0}
#view .learn-main,#view .learn-support{display:grid;gap:var(--sp-4);min-width:0}
#view .learn-desk summary{min-height:44px}
#view .learn-desk .btn{min-height:44px;white-space:normal;overflow-wrap:anywhere;max-width:100%}
#view .learn-support :is(.syllabus,.evidence-margin){position:static;border:0;padding:0;min-width:0;margin:0}
#view .study-sittings li{gap:12px;flex-wrap:wrap;overflow-wrap:anywhere}
#view .study-sittings time{font-variant-numeric:tabular-nums;color:var(--muted)}
@media(min-width:1000px){
  #view .learn-desk:has(>.study-sittings){grid-template-columns:minmax(0,1.3fr) minmax(0,1fr)}
  #view .learn-desk>details{grid-column:1/-1}
  #view .learn-support{grid-template-columns:repeat(2,minmax(0,1fr))}
}
"""
