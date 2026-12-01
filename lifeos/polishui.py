"""Small shared design fixes for every cockpit tab, kept out of cockpit_page.py (size budget).

One string of CSS that loads last: calmer headline sizes, tighter hero and card padding, a visible keyboard focus ring and no
motion when the system asks for less."""

POLISH_CSS = """/* polish */
h1{font-size:clamp(1.8rem,3.4vw,2.7rem);letter-spacing:-.04em;line-height:1.06}
.hero{padding:clamp(18px,2.4vw,30px);margin-bottom:18px}.hero h1{margin:8px 0 10px}.hero p{font-size:.96rem}
.main{padding-top:clamp(18px,2.4vw,30px)}.card{padding:clamp(16px,2vw,22px)}.card h2{font-size:clamp(1.15rem,1.8vw,1.5rem)}
.eyebrow{letter-spacing:.08em}.nav{border-radius:var(--r-s)}
.session-clock,.ring b,.pj-ring b,.stat .n,.slot .t,#live-badge,.subnav .mono,.dot{font-variant-numeric:tabular-nums}
#week-badge{white-space:nowrap;display:block}
.rescue{border-left:4px solid var(--moss);gap:10px}.rescue h2{font-size:clamp(1.15rem,1.8vw,1.4rem)}.rescue p{margin:0;color:var(--muted);font-size:.95rem}
.quiet-details{margin-top:14px}.quiet-details summary{cursor:pointer;color:var(--muted);font-size:.82rem;list-style:none}.quiet-details summary::-webkit-details-marker{display:none}.quiet-details summary::before{content:'+ ';font-family:var(--font-mono)}.quiet-details[open] summary::before{content:'– '}.quiet-details .learning-loop{margin-top:10px;border-radius:var(--r-s);overflow:hidden}
@media (pointer:coarse),(max-width:759px){.btn,.chip,.tap,.rail-tool,.nav,.input,select.input,.dot,.dr-chip,.rd-tab,.pj-fold>summary,.km-row a,.card a.link,summary{min-height:44px}.tap,.dot{min-width:44px}.dr-chip,.rd-tab,.card a.link{display:inline-flex;align-items:center}summary{display:list-item}}
:focus-visible{outline:2px solid var(--blue);outline-offset:2px}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
"""
