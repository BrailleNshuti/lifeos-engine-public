"""The Study Atelier page of `lifeos cockpit` as one HTML template string (moved out of cockpit.py so that module is about
data and serving, not markup). It has no imports and no logic; `cockpit.render_cockpit_html` fills it."""
COCKPIT_HTML_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="theme-color" content="#F6F4EF">
<meta name="color-scheme" content="light dark">
<meta name="apple-mobile-web-app-capable" content="yes"><meta name="mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-title" content="LifeOS"><meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<link rel="icon" href="/icon-192.png"><link rel="apple-touch-icon" href="/icon-180.png"><link rel="manifest" href="/manifest.webmanifest">
<title>LifeOS · cockpit</title>
<style>
html,body{max-width:100%;overflow-x:clip;-webkit-text-size-adjust:100%}body{padding-top:env(safe-area-inset-top)}.dot{cursor:pointer;background:none;font:inherit;padding:0}.dayp{margin-top:14px;padding-top:12px;border-top:1px solid var(--hair);font-size:.9rem}.dayp h3{margin:0 0 6px;font-size:1rem}.dayp p{margin:4px 0}
/*__LIFEOS_TOKENS_CSS__*/
*,*::before,*::after{box-sizing:border-box}
html{scroll-behavior:smooth} body{margin:0;background:var(--desk);color:var(--text);font-family:var(--font-sans);line-height:1.58;min-height:100dvh}
button,input,select,textarea{font:inherit}
h1,h2,h3{margin:0;line-height:1.12} h1{font:680 clamp(2.15rem,4.8vw,4.5rem)/.98 var(--font-display);letter-spacing:-.055em} h2{font:650 clamp(1.35rem,2.4vw,2.05rem)/1.1 var(--font-display);letter-spacing:-.025em} h3{font-size:1rem;font-weight:700}
h2.sub{font-family:inherit;font-size:1rem;font-weight:700;line-height:1.12;letter-spacing:0}
.eyebrow{font:600 .68rem/1.4 var(--font-mono);letter-spacing:.13em;text-transform:uppercase;color:var(--ochre)} .mono{font:400 .72rem/1.55 var(--font-mono);color:var(--mute)}
.shell{display:grid;min-height:100dvh}.rail{background:linear-gradient(180deg,var(--rail),var(--rail-2));color:var(--rail-text);align-self:stretch;z-index:5;border-right:1px solid rgba(255,255,255,.09)}.rail-in{position:sticky;top:0;max-height:100dvh;overflow:auto;padding:24px 15px;box-sizing:border-box}
@media (min-width:920px){.shell{grid-template-columns:248px minmax(0,1fr)}}
.brand{padding:4px 10px 22px;border-bottom:1px solid rgba(255,255,255,.12);margin-bottom:11px}.brand b{font:700 1.25rem/1.2 var(--font-display);letter-spacing:-.035em;display:block;margin:3px 0}.brand .mono{color:rgba(247,249,252,.68)}
.rail-tools{display:flex;gap:6px;margin-top:13px}.rail-tool{border:1px solid rgba(255,255,255,.22);background:rgba(255,255,255,.04);color:var(--rail-text);padding:7px 10px;border-radius:8px;cursor:pointer;font-size:.72rem}
.grp{padding:17px 11px 6px;font:600 .62rem/1 var(--font-mono);letter-spacing:.14em;text-transform:uppercase;color:rgba(238,232,218,.43)}
.nav{display:flex;align-items:center;justify-content:space-between;padding:10px 11px;text-decoration:none;color:rgba(247,249,252,.72);font-size:.84rem;cursor:pointer;border:0;border-left:3px solid transparent;background:transparent;width:100%;text-align:left;border-radius:8px}
#view h1:focus:not(:focus-visible){outline:none}.nav:hover{background:rgba(255,255,255,.07);color:var(--rail-text)}.nav.on{background:linear-gradient(90deg,rgba(155,150,255,.20),rgba(155,150,255,.06));color:#fff;border-left-color:#A6A1FF}.nav .mono{color:rgba(247,249,252,.50)}
.main{padding:var(--gutter);max-width:1540px;width:100%;min-width:0}.hero{padding:clamp(20px,3vw,38px);border:1px solid var(--line);border-radius:var(--r-lg);margin-bottom:24px;background:linear-gradient(135deg,color-mix(in srgb,var(--paper) 97%,var(--blue)),var(--paper));box-shadow:0 1px 0 rgba(255,255,255,.35)}.hero h1{max-width:920px;margin:10px 0 13px}.hero p{max-width:76ch;color:var(--muted);font-size:1.02rem}
.grid{display:grid;gap:15px}@media (min-width:700px){.grid.c2{grid-template-columns:repeat(2,minmax(0,1fr))}.grid.c3{grid-template-columns:repeat(3,minmax(0,1fr))}.grid.c4{grid-template-columns:repeat(4,minmax(0,1fr))}}
.card{background:var(--paper);color:var(--text);border:1px solid var(--line);border-radius:var(--r);padding:20px;display:grid;gap:11px;align-content:start;box-shadow:0 1px 2px rgba(22,34,52,.05)}
.stat{box-shadow:none;border-width:0 0 1px;background:transparent;padding:14px 2px}.stat .n{font:400 2.4rem/1 var(--font-display)}.stat .l{color:var(--mute);font-size:.8rem}
.pill{display:inline-flex;align-items:center;gap:6px;padding:3px 8px;border-radius:var(--r-s);font:600 .62rem/1.4 var(--font-mono);letter-spacing:.055em;text-transform:uppercase;border:1px solid var(--line);color:var(--mute)}.pill.copper{color:var(--ochre);border-color:color-mix(in srgb,var(--ochre) 45%,var(--line))}.pill.mint{color:var(--moss);border-color:color-mix(in srgb,var(--moss) 45%,var(--line))}.pill.steel{color:var(--blue);border-color:color-mix(in srgb,var(--blue) 45%,var(--line))}.pill.clay{color:var(--red);border-color:color-mix(in srgb,var(--red) 45%,var(--line))}
.chips{display:flex;flex-wrap:wrap;gap:7px;margin:9px 0}.chip{padding:7px 11px;border:1px solid var(--line);border-radius:var(--r-s);font-size:.78rem;cursor:pointer;background:transparent;color:var(--mute)}.chip:hover,.chip.on{border-color:var(--blue);color:var(--blue);background:color-mix(in srgb,var(--blue) 7%,transparent)}
.btn{padding:10px 15px;border-radius:var(--r-s);border:1px solid var(--line-strong);background:var(--paper);color:var(--text);cursor:pointer;font-size:.82rem;font-weight:700}.btn:hover{border-color:var(--blue);box-shadow:0 6px 18px rgba(40,48,72,.12)}.btn.primary{background:var(--blue);color:#fff;border-color:var(--blue)}body.night .btn.primary{color:#0A0C12}.btn.danger{color:var(--red);border-color:var(--red)}
.input{width:100%;padding:11px 12px;border-radius:var(--r-s);border:1px solid var(--line);background:var(--paper);color:var(--text);font-size:.86rem}.input::placeholder{color:var(--faint);opacity:1}select.input option{background:var(--paper);color:var(--text)}textarea.input{resize:vertical;line-height:1.55}
.bar{height:5px;background:var(--line);overflow:hidden}.bar b{display:block;height:100%;background:var(--ochre)}.bar.mint b{background:var(--moss)}
.list{list-style:none;margin:0;padding:0}.list li{display:flex;justify-content:space-between;align-items:flex-start;gap:12px;padding:11px 0;border-top:1px solid var(--hair);font-size:.86rem}.list li:first-child{border-top:0}
.paper,.desk-paper{background:var(--paper);color:var(--on-paper);border:1px solid var(--line);border-radius:18px;padding:clamp(25px,4vw,54px);font:400 1.01rem/1.75 var(--font-serif);box-shadow:var(--shadow)}.paper h2,.desk-paper h2{font-family:var(--font-display);color:var(--on-paper);margin-bottom:10px}
.notice{border-left:3px solid var(--ochre);padding:10px 14px;background:color-mix(in srgb,var(--ochre) 8%,transparent);font-size:.84rem}.learning-loop{display:grid;grid-template-columns:repeat(5,1fr);border:1px solid var(--line);margin-top:18px}.learning-step{padding:11px;border-right:1px solid var(--line);font-size:.73rem;color:var(--mute)}.learning-step:last-child{border-right:0}.learning-step b{display:block;color:var(--text);font:650 .65rem var(--font-mono);margin-bottom:4px}
.focus-card{background:linear-gradient(160deg,var(--paper),color-mix(in srgb,var(--paper) 90%,var(--blue)));border-top:5px solid var(--blue);box-shadow:var(--shadow)}.session-clock{font:720 clamp(3.6rem,8vw,6.8rem)/.9 var(--font-display);letter-spacing:-.075em;color:var(--blue)}.soft{background:var(--paper-2)}
.atelier{display:grid;gap:18px;align-items:start}.syllabus{background:transparent;border:0;border-right:1px solid var(--line);padding-right:15px}.work-surface{min-width:0}.evidence-margin{border-left:1px solid var(--line);padding-left:16px;position:sticky;top:20px}.book-spine{display:block;width:100%;text-align:left;padding:11px 10px;border:0;border-bottom:1px solid var(--line);background:transparent;color:var(--mute);cursor:pointer}.book-spine:hover,.book-spine.on{color:var(--text);border-left:3px solid var(--blue);padding-left:13px;background:color-mix(in srgb,var(--blue) 10%,transparent)}
.note-body{white-space:pre-wrap;word-wrap:break-word;font:400 1rem/1.72 var(--font-serif);max-width:78ch;margin:0}.margin-note{padding:12px 0;border-bottom:1px solid var(--line);font-size:.8rem}.margin-note b{display:block;color:var(--blue)}
.trust-pipeline{display:grid;grid-template-columns:repeat(4,1fr);border:1px solid var(--line);margin:12px 0}.trust-step{padding:12px;border-right:1px solid var(--line);font-size:.75rem}.trust-step:last-child{border:0}.trust-step strong{display:block;font-family:var(--font-mono);font-size:.72rem;text-transform:uppercase;color:var(--blue)}
.review-prompt{font:400 clamp(1.55rem,3.2vw,2.55rem)/1.2 var(--font-display);max-width:26ch}.answer-sheet{border-left:4px solid var(--moss);background:color-mix(in srgb,var(--moss) 8%,var(--paper));padding:20px;font-family:var(--font-serif);line-height:1.7}.exam-seal{border:1px dashed var(--red);padding:14px;color:var(--red);font-family:var(--font-mono)}
.project-card summary{cursor:pointer;list-style:none}.project-card summary::-webkit-details-marker{display:none}.project-meta{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px}.steps{counter-reset:build-step;list-style:none;margin:0;padding:0;display:grid;gap:8px}.steps li{counter-increment:build-step;padding:10px 12px 10px 40px;border-top:1px solid var(--line);position:relative;font-size:.84rem}.steps li::before{content:counter(build-step);position:absolute;left:10px;color:var(--ochre);font-family:var(--font-mono)}.interview{border-top:4px solid var(--blue)}.rubric{display:grid;gap:7px}.rubric label{display:flex;gap:8px;align-items:flex-start;font-size:.82rem;color:var(--mute)}
.channel-grid{display:grid;gap:13px}.channel{display:grid;grid-template-columns:42px minmax(0,1fr) auto;gap:13px;align-items:start}.channel-mark{width:42px;height:42px;border-radius:12px;display:grid;place-items:center;background:color-mix(in srgb,var(--blue) 12%,var(--paper));color:var(--blue);font:750 .78rem var(--font-mono)}.channel p{margin:4px 0 0;color:var(--muted);font-size:.82rem}.permission-ladder{counter-reset:permission;list-style:none;padding:0;margin:0;display:grid;grid-template-columns:repeat(4,1fr);border:1px solid var(--line)}.permission-ladder li{counter-increment:permission;padding:15px;border-right:1px solid var(--line);font-size:.78rem}.permission-ladder li:last-child{border-right:0}.permission-ladder li::before{content:'0' counter(permission);display:block;color:var(--ochre);font:650 .66rem var(--font-mono);margin-bottom:7px}.reply-studio{border-top:5px solid var(--moss)}.reply-actions{display:flex;flex-wrap:wrap;gap:8px}.privacy-note{display:flex;gap:10px;align-items:flex-start;color:var(--muted);font-size:.78rem}.privacy-note b{color:var(--moss)}
.journey-tabs{display:flex;gap:7px;overflow:auto;padding-bottom:8px}.journey-step{position:relative;padding:14px 14px 14px 48px;border:1px solid var(--line);border-radius:12px;margin:9px 0;background:var(--paper);cursor:pointer;color:var(--text);width:100%;text-align:left}.journey-step::before{content:attr(data-step);position:absolute;left:13px;top:13px;width:24px;height:24px;border-radius:50%;display:grid;place-items:center;background:var(--paper-2);color:var(--muted);font:650 .65rem var(--font-mono)}.journey-step.complete::before{content:'✓';background:var(--moss);color:#07110F}.journey-step.current{border-color:var(--blue);box-shadow:0 0 0 3px color-mix(in srgb,var(--blue) 12%,transparent)}.journey-step.current::before{background:var(--blue);color:#0A0C12}.journey-step small{display:block;color:var(--muted);margin-top:3px}.streak-card{background:linear-gradient(140deg,color-mix(in srgb,var(--ochre) 14%,var(--paper)),var(--paper));border-color:color-mix(in srgb,var(--ochre) 45%,var(--line))}.streak-number{font:750 3.4rem/.9 var(--font-display);color:var(--ochre)}.gap-card{border-left:4px solid var(--red)}.score-badge{font:700 1.1rem var(--font-mono);color:var(--moss)}
.compass{display:grid;gap:18px}.compass-hero{position:relative;overflow:hidden;padding:clamp(26px,4vw,54px);border-radius:var(--r-lg);background:linear-gradient(145deg,#171E31,#202B49 62%,#443C84);color:#fff;box-shadow:0 24px 60px rgba(20,28,52,.22)}.compass-hero::after{content:'';position:absolute;width:340px;height:340px;border-radius:50%;right:-150px;top:-180px;border:70px solid rgba(255,255,255,.05)}.compass-hero .eyebrow,.compass-hero .mono{color:#C9C6FF}.compass-hero h1{max-width:16ch;margin:10px 0 14px}.compass-hero p{max-width:62ch;color:#D8DEEB}.compass-focus{font:650 clamp(1.05rem,2vw,1.35rem)/1.45 var(--font-display);padding-left:14px;border-left:3px solid #FFB067}.compass-grid{display:grid;gap:16px}.recommendation{display:grid;grid-template-columns:36px 1fr;gap:12px;padding:15px 0;border-top:1px solid var(--line)}.recommendation:first-of-type{border-top:0}.recommendation-mark{width:32px;height:32px;border-radius:50%;display:grid;place-items:center;background:color-mix(in srgb,var(--blue) 12%,var(--paper));color:var(--blue);font:700 .72rem var(--font-mono)}.recommendation p{margin:3px 0 0;color:var(--muted);font-size:.82rem}.course-grid{display:grid;gap:10px}.course{padding:16px;border-radius:12px;background:var(--paper-2);border-left:4px solid var(--blue)}.course b{display:block;margin:4px 0}.pulse{display:grid;grid-template-columns:repeat(4,1fr);gap:1px;background:var(--line);border:1px solid var(--line);border-radius:14px;overflow:hidden}.pulse div{background:var(--paper);padding:15px}.pulse strong{display:block;font:650 1.7rem/1 var(--font-display);margin-top:5px}.quiet-details{margin-top:2px}.quiet-details summary{cursor:pointer;color:var(--muted);font-size:.82rem}.today-actions{display:flex;flex-wrap:wrap;gap:8px;margin-top:18px}@media (min-width:1000px){.compass-grid{grid-template-columns:minmax(0,1.25fr) minmax(320px,.75fr)}}@media (max-width:700px){.pulse{grid-template-columns:repeat(2,1fr)}.compass-hero{border-radius:18px}.today-actions .btn{flex:1 1 100%}}
#view h1[tabindex="-1"]:focus{outline:none}.focus-mode .rail{display:none}.focus-mode .shell{display:block}.focus-mode .main{max-width:1100px;margin:auto}.focus-mode .evidence-margin,.focus-mode .syllabus{display:none}.focus-mode .atelier{display:block}.theme-toggle{margin-left:auto}
.toast{position:fixed;right:22px;bottom:22px;background:var(--rail);color:var(--rail-text);border-left:4px solid var(--ochre);padding:11px 16px;font-size:.82rem;display:none;z-index:99;box-shadow:var(--shadow)}
.session-clock{font-size:clamp(2.6rem,5vw,4rem)!important}.focus-card select.input{max-width:100%;text-overflow:ellipsis}.radar-box{margin-top:26px;padding-top:18px;border-top:1px solid var(--line)}.radar-row{align-items:center}.radar-days{font:700 1.5rem/1 var(--font-display);color:var(--text);text-align:right}.radar-days small{display:block;font:400 .68rem/1.3 var(--font-mono);color:var(--mute)}.radar-days.soon{color:var(--ochre)}.syllabus .list b{display:block;font-weight:600;line-height:1.35}
@media (min-width:1120px){.atelier{grid-template-columns:220px minmax(0,1fr) 290px}}@media (min-width:760px) and (max-width:1119px){.atelier{grid-template-columns:190px minmax(0,1fr)}.evidence-margin{grid-column:2;position:static;border-left:0;padding-left:0}}
@media (max-width:759px){.rail-in{position:static;max-height:none;padding:0;overflow:visible}.shell{display:block;width:100%;max-width:100vw}.rail{position:relative;height:auto;width:100vw;max-width:100vw;padding:14px 12px 10px;white-space:nowrap;overflow-x:auto}.brand{white-space:normal;padding:0 2px 12px;margin-bottom:9px}.brand b{font-size:1.2rem}.grp{display:none}.nav{display:inline-flex;width:auto;min-width:max-content;padding:9px 10px;border-left:0;border-bottom:2px solid transparent}.nav.on{border-left:0;border-bottom-color:var(--blue)}.nav .mono{display:none}.main{padding:22px 16px;overflow:hidden;width:100vw;max-width:100vw}.hero,.atelier,.work-surface{width:100%;max-width:100%;min-width:0}.hero{padding-top:6px}.hero h1,.hero p{max-width:100%;overflow-wrap:anywhere}.atelier{display:block}.syllabus{border-right:0;padding:0;margin-bottom:14px;min-width:0}.book-spine{white-space:normal;overflow-wrap:anywhere}.evidence-margin{position:static;border-left:0;padding:0;margin-top:14px}.learning-loop,.trust-pipeline,.permission-ladder{grid-template-columns:1fr}.learning-step,.trust-step,.permission-ladder li{border-right:0;border-bottom:1px solid var(--line)}.channel{grid-template-columns:42px minmax(0,1fr)}.channel>.pill{grid-column:2;justify-self:start}h1{font-size:2.45rem;overflow-wrap:anywhere}.paper,.desk-paper{padding:24px 18px;max-width:100%}}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{scroll-behavior:auto!important;transition:none!important;animation:none!important}.btn:hover{transform:none}}
.more{margin-top:14px;border-top:1px solid rgba(255,255,255,.12);padding-top:8px}.more summary{cursor:pointer;padding:9px 11px;font-size:.78rem;color:rgba(247,249,252,.6);list-style:none}.more summary::-webkit-details-marker{display:none}.more[open] summary{color:var(--rail-text)}
.compass-hero{background:linear-gradient(150deg,#14201C,#1F3B33 58%,#2F6B58)}.compass-hero h1{font-size:clamp(1.9rem,3.6vw,3rem)}.compass-hero .lead{font:600 clamp(1.15rem,2vw,1.55rem)/1.35 var(--font-display);max-width:34ch;margin:16px 0 18px;color:#F1F7F3}
.week{display:flex;align-items:center;gap:18px;flex-wrap:wrap}.ring{--p:0;width:74px;height:74px;border-radius:50%;background:conic-gradient(var(--moss) calc(var(--p)*1%),var(--line) 0);display:grid;place-items:center;flex:none}.ring b{width:58px;height:58px;border-radius:50%;background:var(--paper);display:grid;place-items:center;font:700 1.15rem var(--font-display)}
.dots{display:flex;gap:9px}.dot{width:38px;height:38px;border-radius:50%;border:2px solid var(--line);display:grid;place-items:center;font-size:.7rem;color:var(--mute)}.dot.done{background:var(--moss);border-color:var(--moss);color:#fff}.dot.today{border-color:var(--blue);color:var(--blue);font-weight:700}.dot.done.today{color:#fff}
.q{font:650 clamp(1.2rem,2vw,1.6rem)/1.3 var(--font-display)}.row{display:flex;gap:8px;flex-wrap:wrap}.tap{min-width:44px;min-height:44px;padding:0 14px;border-radius:10px;border:1px solid var(--line-strong);background:var(--paper);color:var(--text);cursor:pointer;font-weight:700}.tap.on{background:var(--blue);border-color:var(--blue);color:#fff}body.night .tap.on{color:#0A0C12}
.today-grid{display:grid;gap:16px}@media (min-width:1000px){.today-grid{grid-template-columns:minmax(0,1.15fr) minmax(0,1fr)}}.slot{display:flex;gap:14px;padding:9px 0;border-top:1px solid var(--hair);font-size:.9rem}.slot:first-child{border-top:0}.slot .t{font:600 .8rem var(--font-mono);color:var(--blue);min-width:48px}.slot.next{font-weight:700}
.gymday{font:700 clamp(1.5rem,3vw,2.2rem)/1.1 var(--font-display);color:var(--moss)}.split{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:6px}.split div{border:1px solid var(--line);border-radius:10px;padding:8px 6px;font-size:.74rem;text-align:center}.split div.today{border-color:var(--moss);background:color-mix(in srgb,var(--moss) 10%,transparent)}.split b{display:block;font-size:.66rem;color:var(--mute)}
.chk{display:flex;gap:10px;align-items:center;padding:9px 0;border-top:1px solid var(--hair);font-size:.92rem;cursor:pointer}.chk input{width:20px;height:20px}.chk.done span{text-decoration:line-through;color:var(--faint)}.empty{color:var(--mute);font-size:.86rem;line-height:1.6}
/*__LIFEOS_POLISH_CSS__*/
</style>
</head>
<body>
<div class="shell">
  <a class="skip" href="#view" onclick="event.preventDefault();var m=document.getElementById('view');m.setAttribute('tabindex','-1');m.focus()">Skip to content</a>
  <aside class="rail" aria-label="LifeOS sidebar"><div class="rail-in">
    <div class="brand">
      <b>LifeOS</b>
      <span class="mono" id="week-badge"></span>
    </div>
    __LIFEOS_NAV_HTML__
    <div class="rail-tools" role="group" aria-label="Workspace tools"><button class="rail-tool" onclick="findOpen()">Find</button><button class="rail-tool" onclick="toggleFocus(this)">Focus</button><button class="rail-tool" id="theme-toggle" onclick="toggleTheme()">Use dark</button></div>
    <div class="legacy-nav" hidden>
    __LIFEOS_BUILD_NAV__
    __LIFEOS_RADAR_NAV__
    <details class="more"><summary>More tools</summary>
    <button class="nav" data-tab="study"><span>Sources</span><span class="mono" id="nav-source-count"></span></button>
    <button class="nav" data-tab="practice"><span>Recall</span><span class="mono" id="nav-recall-count"></span></button>
    __LIFEOS_DRILL_NAV__
    <button class="nav" data-tab="exam"><span>Exams</span><span class="mono" id="nav-exam-count"></span></button>
    <button class="nav" data-tab="mastery"><span>Knowledge map</span><span class="mono" id="nav-mastery"></span></button>
    <button class="nav" data-tab="projects"><span>Tasks</span><span class="mono" id="nav-tasks-count"></span></button>
    <button class="nav" data-tab="reflection"><span>Weekly review</span><span class="mono">review</span></button>
    <button class="nav" data-tab="communications"><span>Replies</span><span class="mono">draft-first</span></button>
    <button class="nav" data-tab="system"><span>System health</span><span class="mono" id="nav-runs-count"></span></button>
    </details>
    </div>
  </div></aside>
  <div class="phone-tools" role="group" aria-label="Workspace tools"><button class="rail-tool" onclick="findOpen()">Find</button><button class="rail-tool" onclick="toggleFocus(this)">Focus</button><button class="rail-tool" id="theme-toggle2" onclick="toggleTheme()">Use dark</button></div>
  <main class="main" id="view"></main>
</div>
<div class="toast" id="toast" role="status" aria-live="polite"></div>
<div class="studio-sync" id="studio-sync" role="status"></div>
<script>
const DATA = __LIFEOS_DATA_JSON__;
const WRITE_NONCE = "__LIFEOS_WRITE_NONCE__";
let state = { tab: (location.hash.replace('#','') || 'today'), lane: 'all', status: 'all', projectTrack: 'all', projectStage: 'all', interviewProject: 0, interviewQuestion: 0, sourceQuery: '', soloSource: '', highlightTask: '', selectedSource: 0, selectedCurriculum: 0, practiceIndex: 0, practiceMode: '', revealedAnswer: null, committedResponse: '', practiceStartedAt: Date.now(), examSession: null, examResults: [], checkin: localStorage.getItem('lifeos_checkin_'+isoLocal(new Date())) || '', timerSec: 35*60, plannedMin: 35, timerRunning: false };
const savedTheme = localStorage.getItem('lifeos_theme'), systemDark = window.matchMedia('(prefers-color-scheme: dark)');
if(savedTheme === 'night' || (!savedTheme && systemDark.matches)) document.body.classList.add('night');
systemDark.addEventListener('change', e => { if(!localStorage.getItem('lifeos_theme')){ document.body.classList.toggle('night', e.matches); syncThemeButton(); } });

function esc(value){
  return String(value ?? '').replace(/[&<>"']/g, ch => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));
}

function toast(msg){
  const el = document.getElementById('toast');
  el.textContent = msg; el.style.display = 'block';
  clearTimeout(window._toastTimer);
  window._toastTimer = setTimeout(()=>{ el.style.display = 'none'; }, 3200);
}

async function apiPost(path, payload, preserveDrafts=false){
  let status='Not saved · retry'; studioPending++; studioSaveStatus('');
  try {
    const r = await fetch(path, {method:'POST', headers:{'Content-Type':'application/json','X-LifeOS-Nonce':WRITE_NONCE}, body:JSON.stringify(payload)});
    let d; try{ d = await r.json(); }catch(parseError){ throw new Error('The server did not answer properly (' + r.status + '). Try again.'); }
    if(!r.ok) throw new Error(d.error || 'Request failed');
    if(!preserveDrafts && !['/api/capture','/api/weekly','/api/study/submit','/api/study/attempt'].includes(path) && typeof draftsSent === 'function') draftsSent(payload);
    status='Saved'; return d;
  } catch(e) {
    toast(location.protocol === 'file:' ? 'This is a saved copy and cannot write. Open the live Cockpit to save: ' + e.message : 'Not saved: ' + e.message);
    return null;
  } finally { studioPending--; studioSaveStatus(status); }
}

function showTab(tab){
  if(tab!==state.tab && (tab==='life'||state.tab==='life')) bwResetLife();
  state.tab = tab;
    render(); window.scrollTo(0, 0);
  const h = document.querySelector('#view h1'); if(h){ h.setAttribute('tabindex', '-1'); h.focus({preventScroll:true}); }
}
function setTab(tab){ location.hash='#'+tab; activeStudioHash=location.hash; showTab(tab); }
let activeStudioHash=null;
function applyStudioRoute(hash){
  if(hash===activeStudioHash) return;
  activeStudioHash=hash;
  const route=loadStudioRoute(hash); showTab(route.tab);
  if(route.task) focusTaskCard(route.task);
}
window.addEventListener('hashchange', () => applyStudioRoute(location.hash));

function toggleFocus(from){
  if(!state.focusMode) state.focusReturn=from || (document.activeElement?.tagName==='BUTTON' ? document.activeElement : null);
  state.focusMode=!state.focusMode;
  document.body.classList.toggle('focus-mode',state.focusMode);
  render();
  const heading=document.querySelector('#view h1');
  if(heading) heading.setAttribute('tabindex','-1');
  (state.focusMode ? document.getElementById('studio-exit') : (state.focusReturn?.isConnected ? state.focusReturn : heading))?.focus({preventScroll:true});
  if(!state.focusMode) state.focusReturn=null;
}

function toggleTheme(){
  document.body.classList.toggle('night');
  localStorage.setItem('lifeos_theme', document.body.classList.contains('night') ? 'night' : 'day');
  syncThemeButton();
}

function syncThemeButton(){
  const night = document.body.classList.contains('night');
  ['theme-toggle', 'theme-toggle2'].forEach(id => {
    const button = document.getElementById(id);
    if(button){ button.textContent = night ? 'Use light' : 'Use dark'; button.setAttribute('aria-pressed', night ? 'true' : 'false'); }
  });
}

document.querySelectorAll('.nav').forEach(b => b.addEventListener('click', () => setTab(b.dataset.tab)));
document.addEventListener('keydown', event => {
  if(event.key === 'Escape' && !event.defaultPrevented && document.body.classList.contains('focus-mode')) toggleFocus();
  if((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k'){
    event.preventDefault(); findOpen();
  }
});
(function(){ const w = DATA.week, m = String(w.week || '').match(/W([0-9]+)/), f = d => { const x = new Date(d + 'T12:00:00'); return isNaN(x) ? d : x.toLocaleDateString('en-GB', {day:'numeric', month:'short'}); }; document.getElementById('week-badge').textContent = (m ? 'W' + m[1] + ' · ' : '') + f(w.from) + ' – ' + f(w.to); })();
document.getElementById('nav-tasks-count').textContent = DATA.tasks.length;
document.getElementById('nav-runs-count').textContent = DATA.runs.total_matching;
document.getElementById('nav-source-count').textContent = DATA.study_engine.source_count;
document.getElementById('nav-recall-count').textContent = reviewCount();
document.getElementById('nav-exam-count').textContent = DATA.study_engine.exams.length;
document.getElementById('nav-mastery').textContent = DATA.learning.mastery_pct + '%';
document.getElementById('nav-project-count').textContent = (DATA.project_chamber.projects || []).length;
syncThemeButton();

function clip(s,n){s=String(s||'');return s.length>n?s.slice(0,n-1).trimEnd()+'…':s}
function nice(s){s=String(s||'').replace(/[-_]/g,' ');return s.length<=5?s.toUpperCase():s.charAt(0).toUpperCase()+s.slice(1)}
function examRadar(){
  const rows = DATA.exam_radar || [];
  if(!rows.length) return '';
  const row = r => `<li class="radar-row"><span><b>${esc(nice(r.topic))}</b><br><span class="mono">${esc(r.kind)}${r.status ? ' · '+esc(r.status.replace(/-/g,' ')) : ''} · ${r.answers ? r.right + ' of ' + r.answers + ' right' : 'not practised yet'}</span></span><span class="radar-days${r.days_left <= 30 ? ' soon' : ''}">${r.days_left}<small>${r.approx ? '~' : ''} days</small></span></li>`;
  return `<span class="eyebrow">Exams · most in need first</span><ul class="list">${rows.slice(0,5).map(row).join('')}</ul>` + (rows.length > 5 ? `<details class="quiet-details"><summary>${rows.length - 5} more</summary><ul class="list">${rows.slice(5).map(row).join('')}</ul></details>` : '');
}

function renderLearning(){
  const l = DATA.learning;
  const s = DATA.study_engine;
  const goal = studioTask(state.studioTask);
  const focus = (l.focus_tasks || []).map((t, i) => `
    <li><span><b title="${esc(t.goal)}">${i+1}. ${esc(clip(t.goal,90))}</b><br><span class="mono">${esc(t.id)}${t.due ? ' · due '+esc(t.due) : ''}</span></span><button class="chip" data-task="${esc(t.id)}" onclick="openStudyTask(this.dataset.task)">Prepare</button></li>
  `).join('') || '<li><span>No open study task. Choose one source and define a proof.</span></li>';
  const mins = String(Math.floor(state.timerSec/60)).padStart(2,'0');
  const secs = String(state.timerSec%60).padStart(2,'0');
  const verified = (s.trust_counts.verified || 0) + (s.trust_counts.trusted || 0);
  const audit = s.evidence_audit || {status:'ready',curricula:[],problems:[]};
  const conceptTotal = (audit.curricula || []).reduce((n,c)=>n+(c.concept_count||0),0);
  const conceptVerified = (audit.curricula || []).reduce((n,c)=>n+(c.verified_concepts||0),0);
  const streak = s.streak || {current:0,longest:0,active_days_7:0,nudge:'Complete one recall today.'};
  const weather = verified ? 'Verified questions available for practice' : 'No verified questions available';
  return `
    <header class="page-heading"><div><p class="mono">One question or one focused block</p><h1>Learn</h1></div></header>
    ${learnReceipt()}
    ${learnMission()}
    ${recallDesk(s,true)}
    <details class="week-sheet" ${state.studyToolsOpen || state.timerRunning || state.sessionInterrupted?'open':''} ontoggle="state.studyToolsOpen=this.open"><summary>Study timer and evidence</summary>
    <div class="atelier study-first">
      <section class="work-surface desk-paper focus-card">
        <h2>Study session</h2>
        ${goal ? `<div class="studio-proof"><b>${esc(goal.goal)}</b>${goal.done_when ? '<p>Done when: '+esc(goal.done_when)+'</p>' : ''}<button class="chip" data-task="${esc(goal.id)}" onclick="openTask(this.dataset.task)">Open exact task</button></div>` : ''}
        <div class="session-clock" id="session-clock" role="timer">${mins}:${secs}</div>
        <div class="chips">${[10,25,35,45].map(n=>`<button class="chip ${state.plannedMin===n?'on':''}" aria-pressed="${state.plannedMin===n}" onclick="setSessionLength(${n})">${n} min</button>`).join('')}</div>
        <div class="chips"><button class="btn primary" id="timer-toggle" onclick="toggleTimer()">${state.timerRunning?'Pause':(state.timerSec>0&&state.timerSec<state.plannedMin*60?'Resume study session':'Start study session')}</button>${s.due_count ? `<button class="btn" onclick="setTab('practice')">Review ${s.due_count} due</button>` : `<button class="btn" onclick="setTab('study')">${s.source_count ? 'Browse sources' : 'Set up a source'}</button>`}</div>
        <label for="session-topic">Study topic</label>
        <select id="session-topic" class="input" onchange="state.sessionTopic=this.value;studioSave()">
          ${studyTopicOptions(l.focus_tasks||[],goal)}</select>
        <input id="session-proof" data-draft-key="session:${esc(goal?.id||'general')}" class="input" placeholder="One proof: query, code or explanation">
        <div class="chips"><button class="btn" onclick="finishStudySession()">Log session</button><button class="btn" onclick="toggleFocus()">Focus mode</button></div>
        <div class="radar-box">${examRadar()}</div>
      </section>
      <aside class="syllabus" aria-label="Queue and sources">
        <span class="eyebrow">Study queue</span>
        <ul class="list">${focus}</ul>
        <details class="quiet-details"><summary>How to study</summary>
          <div class="learning-loop">Pick one outcome. Try it without notes. Check your answer against the source, then retry the mistake later.</div>
        </details>
      </aside>
      <aside class="evidence-margin" aria-label="Evidence notes">
        <span class="eyebrow">Evidence margin</span>
        <div class="margin-note"><b>Exam weather</b>${esc(weather)}</div>
        <div class="margin-note"><b>Question trust</b>${verified} verified · ${s.trust_counts.grounded || 0} waiting for review</div>
        <div class="margin-note"><b>Source integrity</b>${audit.status === 'blocked' ? `${(audit.problems||[]).length} evidence problem${(audit.problems||[]).length===1?'':'s'} · affected questions excluded` : 'Hashes and cited spans pass'}</div>
        <div class="margin-note"><b>Concept coverage</b>${conceptTotal ? `${conceptVerified} of ${conceptTotal} source concepts verified` : 'Add a curriculum to measure the whole course'}</div>
        <div class="margin-note"><b>Learning rhythm</b>${l.study_hours} h study · ${l.german_hours} h language this week</div>
        <div class="margin-note"><b>Proof shelf</b>${l.mastery_pct}% re-proved after the reset</div>
        <div class="margin-note"><b>Study streak</b>${streak.current} day${streak.current===1?'':'s'} · best ${streak.longest}</div>
        <p class="mono">Ctrl+K finds any page, source or task. Escape leaves focus mode.</p>
      </aside>
    </div>
    <div class="grid c2" style="margin-top:22px">
      <section class="card streak-card"><span class="eyebrow">Evidence streak</span>${streak.current ? `<div class="streak-number">${streak.current}</div>` : ""}<h3>${streak.current ? "" : "No streak yet · "}${streak.active_days_7}/7 active days this week</h3><p>${esc(streak.nudge)}</p><button class="btn" onclick="setTab('practice')">Protect the chain</button></section>
      <section class="card soft"><span class="eyebrow">Quick evidence log</span><select id="q-area" class="input">${areaOptions()}</select><input id="q-hours" class="input" type="number" step="0.25" placeholder="Focused hours"><input id="q-note" class="input" placeholder="What can you now reproduce without help?"><button class="btn primary" onclick="submitHours()">Place proof on the shelf</button></section>
    </div>
    </details>
    ${learnProgress(s,verified)}
  `;
}

function reviewCount(){ return DATA.covered_recall?.total ?? DATA.study_engine?.due_count ?? 0; }

function renderPractice(){
  const s = DATA.study_engine;
  const pv = practiceView(s, state.practiceMode || (DATA.covered_recall || state.revealedAnswer ? 'recall' : ''));
  if(DATA.covered_recall) pv.due = DATA.covered_recall.total;
  if(pv.mode === 'verify') return practiceSwitch(pv) + verifyDesk(s, pv);
  return `<header class="page-heading"><div><p class="mono">Recall first, then check the source</p><h1>Recall</h1></div></header>${practiceSwitch(pv)}${recallDesk(s)}`;
}

function renderRecall(){ return renderPractice(); }

function areaOptions(){
  return ((DATA.profile || {}).areas || []).map(a => `<option value="${esc(a.id)}">${esc(a.label)}</option>`).join('');
}
function isoLocal(d){ return d.getFullYear() + '-' + String(d.getMonth()+1).padStart(2,'0') + '-' + String(d.getDate()).padStart(2,'0'); }
function weekStrip(){
  const h = (DATA.week.health || {}), dates = h.dates || [], p = DATA.week.from.split('-').map(Number), todayIso = isoLocal(new Date());
  let cells = '', n = 0;
  for(let i=0;i<7;i++){ const iso = isoLocal(new Date(p[0], p[1]-1, p[2]+i)), done = dates.includes(iso); if(done) n++; cells += `<button class="dot ${done?'done':''} ${iso===todayIso?'today':''}" title="${iso}" aria-label="Open ${iso}" onclick="showDay('${iso}')">${'MTWTFSS'[i]}</button>`; }
  return {n, html:`<div class="week"><div class="ring" style="--p:${Math.round(n/7*100)}"><b>${n}/7</b></div><div><div class="dots">${cells}</div><p class="mono" style="margin:8px 0 0">${n ? n + ' evening' + (n===1?'':'s') + ' logged this week. Five of seven is a good week.' : 'No evening logged yet this week. One row today starts it.'}</p></div></div>`};
}
async function showDay(iso){
  state.day = {date: iso, loading: true}; render();
  try{ const r = await fetch('/api/day?date=' + iso); state.day = r.ok ? await r.json() : {date: iso, error: 'Could not load this day.'}; }
  catch(e){ state.day = {date: iso, error: 'Open the live cockpit (not the saved page) to see a day.'}; }
  render();
}
function dayPanel(){
  const d = state.day; if(!d) return '';
  if(d.loading) return `<div class="dayp"><p class="mono">Loading ${esc(d.date)}…</p></div>`;
  if(d.error) return `<div class="dayp"><p>${esc(d.error)}</p></div>`;
  const li = (label, items) => items.length ? `<p><b>${label}</b> ${items.map(esc).join(' · ')}</p>` : '';
  const h = d.health;
  return `<div class="dayp"><h3>${esc(d.weekday)} ${esc(d.date)}</h3>${d.gym_plan ? `<p><b>Gym plan</b> ${esc(d.gym_plan)}</p>` : ''}${li('Classes', d.classes)}${h ? `<p><b>Evening</b> sleep ${esc(h.sleep_h)} h · gym ${esc(h.gym)} · energy ${esc(h.energy)}${h.note ? ' · ' + esc(h.note) : ''}</p>` : '<p class="mono">No evening check-in for this day.</p>'}${li('Hours', d.hours.map(x => x.hours + ' h ' + x.area + (x.note ? ' (' + x.note + ')' : '')))}${li('Tasks due', d.tasks.map(x => x.id + ' ' + x.goal + ' [' + x.status + ']'))}${li('Answers', d.pulse.map(x => x.time + ' ' + x.answer))}</div>`;
}
function scoreCard(){ const c = DATA.scorecard; if(!c) return ''; const todo = c.items.find(i => !i.done); const pct = c.total ? Math.round(c.done * 100 / c.total) : 0; const tier = {none:'Not started. A minimum day is a check-in plus one answer.', minimum:'Minimum day done. That counts.', solid:'Solid day. Anything more is a bonus.', strong:'Strong day. Close the laptop proud.'}[c.tier || 'none']; return `<section class="card"><span class="eyebrow">Today’s scorecard · ${c.done}/${c.total}</span><div class="bar mint"><b style="width:${pct}%"></b></div><p class="q" style="margin:4px 0 0"><b>${tier}</b>${todo && c.tier !== 'strong' ? ' Next: ' + esc(todo.label) + '.' : ''}</p><details class="quiet-details"><summary>Checklist</summary><ul class="list">${c.items.map(i => `<li><span>${i.done ? '✓' : '○'} ${esc(i.label)}</span><span class="mono">${esc(i.detail)}</span></li>`).join('')}</ul><p class="empty">Misses never carry over. Tomorrow starts clean.</p></details></section>`; }
function directionExtras(){
  const pf = DATA.profile || {}, dls = (DATA.now.deadlines || []).map(x => `<li><span>${esc(x)}</span><span class="pill clay">Deadline</span></li>`).join('');
  const courses = (pf.courses || []).map(course => `<div class="course"><span class="mono">${esc(course.code)}</span><b>${esc(course.title)}</b>${course.focus ? `<span class="mono">Current focus · ${esc(course.focus)}</span>` : ''}</div>`).join('');
  const direction = (pf.targets || []).slice(0,3).map(t => `<li><span><b>${esc(t.title)}</b><br><span class="mono">${esc(t.when)}${t.detail ? ' · '+esc(t.detail) : ''}</span></span></li>`).join('');
  return `${(pf.owner || pf.focus) ? `<details class="card quiet-details"><summary>Personal focus</summary><p>${pf.owner ? esc(pf.owner) + ' · ' : ''}${esc(pf.focus || 'No focus set.')}</p></details>` : ''}${`<details class="card quiet-details"><summary>Courses, direction, focus hours, deadlines</summary><div class="grid c2"><div><span class="eyebrow">Direction${pf.horizon ? ' · ' + esc(pf.horizon) : ''}</span><ul class="list">${direction || '<li><span>Add targets to cockpit.json.</span></li>'}</ul></div><div><span class="eyebrow">Courses</span><div class="course-grid">${courses || '<p class="mono">Add courses to cockpit.json.</p>'}</div></div></div><div class="grid c2"><div><span class="eyebrow">Focus hours</span><select id="q-area" class="input">${areaOptions()}</select><input id="q-hours" class="input" type="number" step="0.5" placeholder="Focused hours"><input id="q-note" class="input" placeholder="What changed because you showed up?"><button class="btn" onclick="submitHours()">Log hours</button></div><div><span class="eyebrow">External deadlines</span><ul class="list">${dls || '<li><span>No external deadline recorded.</span></li>'}</ul></div></div></details>`}`;
}
function scoreLine(){ const c = DATA.scorecard; if(!c) return ''; const todo = c.items.find(i => !i.done); return `<p class="mono">Today ${c.done}/${c.total}${todo && c.tier !== 'strong' ? ' · next: ' + esc(todo.label) : ' · all done'}</p>`; }
function rescueCard(hour = new Date().getHours()){ const due = DATA.covered_recall?.total ?? (DATA.study_engine || {}).due_count ?? 0; const evening = !due && hour >= 18 && (DATA.scorecard || {}).tier === 'none'; const go = due ? "setTab('practice')" : evening ? "document.getElementById('h-sleep').focus()" : "setTab('learning')"; return `<h2>${due ? 'Answer the next due question without notes' : evening ? 'Evening check-in' : 'Start a focused study block'}</h2><div><button class="btn primary" onclick="${go}">${due ? 'Start recall' : evening ? 'Open check-in' : 'Open study desk'}</button></div>`; }
function currentSlot(){ const hr = new Date().getHours(); return ((DATA.pulse||{}).slots||[]).find(x => x.hour === hr) || null; }
function setCk(key, val){ state.ck = Object.assign({gym:null, energy:null}, state.ck||{}, {[key]:val}); document.querySelectorAll('[data-ck="' + key + '"]').forEach(b => b.classList.toggle('on', b.dataset.v === String(val))); }
async function submitPulse(){
  const answer = document.getElementById('p-answer').value;
  const res = await apiPost('/api/log', {action:'pulse', answer});
  if(res){ toast('Saved. Next question on the hour.'); document.getElementById('p-answer').value=''; clearDraft('p-answer'); }
}
async function submitCheckin(){
  const ck = Object.assign({gym:null, energy:null}, state.ck||{});
  if(!ck.energy){ toast('Pick your energy, 1 to 5, then save.'); return; }
  if(!ck.gym){ toast('Pick yes or no for moving today, then save.'); return; }
  if(document.getElementById('h-sleep').value === ''){ toast('Add your sleep in hours. A rough number is fine, for example 7.'); return; }
  const res = await apiPost('/api/log', {action:'health', sleep:document.getElementById('h-sleep').value, gym:ck.gym, energy:ck.energy, note:document.getElementById('h-note').value});
  if(res){ toast('Evening logged: ' + res.line); refreshState(); }
}
function nextCard(){
  const b = DATA.best_hour, r = (DATA.exam_radar || [])[0]; if(!r || typeof startNext !== 'function') return '';
  if(b) return `<div class="next-card"><button class="btn primary" onclick="startNext('${esc(String(b.topic).replace(/[^\\w .-]/g,''))}','${esc(String(b.part_code || '').replace(/[^A-Z]/g,'').slice(0,1))}')">Best next hour: ${esc(b.topic)} · part ${esc(b.part)}</button><span class="mono">about ${b.gain} points to win${b.concepts.length ? ' · missing: ' + esc(b.concepts.join(', ')) : ''}</span></div>`;
  return `<div class="next-card"><button class="btn primary" onclick="startNext('${esc(String(r.topic).replace(/[^\\w .-]/g,''))}')">Next: ${esc(r.topic)} · quick quiz</button><span class="mono">${!r.approx && ['confirmed','booked','scheduled-on-demand'].includes(r.status) ? r.days_left+' days to '+esc(r.kind||'assessment') : 'Practice suggestion · date not confirmed'}</span></div>`;
}
function botCard(){
  const b = DATA.bot || {}; if(!b.state || b.state === 'ok' || b.state === 'paused') return '';
  const msg = b.state === 'unknown' ? 'No Telegram log here yet. Run git fetch in the data repo to see the bot.' : `No Telegram question in the log for ${b.hours_since_ask === null ? 'a long time' : b.hours_since_ask + ' h'} (the bot or the log fetch is stale)${b.errors_7d ? ' · ' + b.errors_7d + ' error(s) this week' : ''}. Check the Actions tab of the data repo.`;
  return `<div class="due-card"><span class="eyebrow">Bot health</span><p>${esc(msg)}</p></div>`;
}
function sprintCard(){
  const s = DATA.sprint; if(!s) return '';
  return `<div class="next-card"><button class="btn primary" onclick="startNext('${esc(String(s.topic).replace(/[^\\w .-]/g,''))}','')">Exam sprint: ${esc(s.topic)}</button><span class="mono">${s.days_left === 0 ? 'exam today' : 'exam in ' + s.days_left + ' day' + (s.days_left > 1 ? 's' : '')} · every Telegram round is about this exam until it is over</span></div>`;
}
function sureCard(){
  const c = DATA.sure_cal || {}, s = c.sure || {n: 0, right: 0}, u = c.unsure || {n: 0, right: 0}; if(!c.verdict) return '';
  const pct = x => x.n ? Math.round(100 * x.right / x.n) + '%' : 'no data';
  return `<div class="due-card"><span class="eyebrow">Your “sure” taps</span><p>Right ${pct(s)} of ${s.n} times when you tapped ✓, ${pct(u)} of ${u.n} without ✓.${c.verdict === 'over' ? ' You are surer than your record. Check before you trust the feeling.' : ' Your confidence matches your record.'}</p></div>`;
}
function itemCard(){
  const f = DATA.item_flags || {}, c = (f.check || []).slice(0, 3); if(!c.length) return '';
  return `<div class="due-card"><span class="eyebrow">Check the answer key</span><p>${c.length} question${c.length > 1 ? 's keep' : ' keeps'} getting the same wrong answer. Compare with your notes: ${c.map(x => esc(x.topic) + ' ' + esc(x.qid)).join(' · ')}</p></div>`;
}
function renderToday(){
  const shape = todayShape(state.checkin);
  const h = DATA.week.health || {}, life = DATA.life || {};
  const active = (DATA.tasks || []).filter(t => !['done','archived'].includes(t.status));
  const hour = new Date().getHours();
  const commitment = urgentCommitment();
  const sprint = DATA.sprint;
  const pick = todayPriority(shape.gentle,commitment,sprint), {card:next,priority} = pick;
  const focusRunning = state.weeklyFocus && weeklyItems().some(item=>item.id===state.weeklyFocus.id && item.status==='open');
  const projectFirst = !focusRunning && !priority && !shape.gentle && !!projectActive(active);
  const fitting = chooseWeeklyStep(weeklyItems(),weeklyBudget());
  const whyDesk = focusRunning ? 'Your open focus block stays first so you can finish it or record proof.' :
    !projectFirst && !(priority && next) && fitting ? 'This weekly commitment has a step that fits your available time.' :
    !projectFirst && !(priority && next) && weeklyBudget()===15 ? 'Your 15-minute budget puts one small step first.' : '';
  const explain = whyDesk ? `<details class="quiet-details"><summary>Why this first?</summary><p>${whyDesk}</p></details>` :
    explainToday(pick,shape.gentle,commitment,sprint,projectFirst,!!reviewCount());
  const botAlert = (DATA.bot || {}).state === 'stale';
  const recommendations = [];
  if(reviewCount()) recommendations.push({title:`Retrieve ${reviewCount()} due question${reviewCount()===1?'':'s'}`, detail:'Begin with memory, before rereading.', tab:'practice'});
  if((DATA.now.top3 || []).length) recommendations.push({title:'Move the first weekly priority', detail:String(DATA.now.top3[0]).split(' (tasks/')[0], tab:'projects'});
  else if(active.length) recommendations.push({title:'Advance the next open outcome', detail:active[0].goal, tab:'projects'});
  if(lifeIntegrated(life)) recommendations.push({title:'Choose a manageable day',detail:'Easy movement or rest is also an option.',tab:'life'});
  else if(h.sleep_avg && h.sleep_avg < 7) recommendations.push({title:'Protect tonight’s recovery', detail:`Sleep is averaging ${h.sleep_avg} h. Choose a finish time before adding more work.`, tab:'life'});
  else recommendations.push({title:'Protect the physical base', detail:`Gym ${h.gym_days || 0} day${h.gym_days===1?'':'s'} this week · energy ${h.energy_avg ? h.energy_avg + '/5' : 'not logged'}.`, tab:'life'});
  const recs = recommendations.slice(0, shape.moves).map(r => `<div class="recommendation"><div><b>${esc(r.title)}</b><p>${esc(r.detail)}</p><button class="chip" onclick="setTab('${r.tab}')">Open ${{practice:'Recall',projects:'Plan',life:'Life'}[r.tab]}</button></div></div>`).join('');
  const wk = weekStrip(), slot = currentSlot(), ck = Object.assign({gym:null, energy:null}, state.ck||{});
  const dayName = ['Sun','Mon','Tue','Wed','Thu','Fri','Sat'][new Date().getDay()], gymToday = lifeIntegrated(life) ? '' : (life.gym||{})[dayName];
  const todayIso = isoLocal(new Date()), classToday = (life.classes||[]).filter(c => c.date === todayIso).map(c => c.what), nextClass = (life.classes||[]).find(c => c.date > todayIso), nowHm = new Date().toTimeString().slice(0,5), plan = (life.schedule||[]).filter(x => x.time >= nowHm).slice(0,4);
  const classHtml = classToday.length ? `<div class="slot"><span class="t">Class</span><span>${esc(classToday.join(' · '))}</span></div>` : (nextClass ? `<p class="empty">No class today. Next: ${esc(nextClass.date)} ${esc(nextClass.what)}</p>` : ''), planHtml0 = plan.length ? plan.map((x,i) => `<div class="slot ${i===0?'next':''}"><span class="t">${esc(x.time)}</span><span>${esc(x.what)}</span></div>`).join('') : `<p class="empty">${(life.schedule||[]).length ? 'Nothing else planned today. Rest counts.' : 'Nothing planned yet. Plan your day on the Life tab.'}</p>`;
  const planHtml = classHtml + planHtml0;
  return `
    <div class="compass">
      <header class="page-heading"><div><p class="mono">${new Date().toLocaleDateString(undefined,{weekday:'long',month:'long',day:'numeric'})}</p><h1>Today</h1></div><div class="chips">${shape.gentle ? `<button class="btn" onclick="saveCheckin('100%')">Show full day</button>` : `<button class="btn" onclick="saveCheckin('low-energy')">Gentle day</button>`}</div></header>
      <div class="today-cols">
        <div class="col-main">
      <div class="t-o0">${projectFirst ? projectLaunchCard(active) : fieldDesk(next || rescueCard(hour),priority)}</div>
      <div class="t-o1">${explain}</div>
      ${projectFirst ? `<details class="card quiet-details"><summary>Other work options</summary>${fieldDesk(next || rescueCard(hour),priority)}</details>` : projectLaunchCard(active,true)}
      <div class="t-o4">${renderLifeTodaySummary(life,new Date())}${captureCard()}</div>
      <div class="t-o6">
      <details class="card quiet-details now-card" ${hour < 18 ? 'open' : ''}><summary>Schedule and other priorities</summary>
        <div class="now-grid">
          <div><span class="eyebrow">Right now${slot ? ' · ' + String(slot.hour).padStart(2,'0') + ':00' : ''}</span>${slot ? `<div class="q">${esc(slot.question)}</div><input id="p-answer" class="input" maxlength="200" placeholder="A few words is enough. Dictation works (Win+H)." onkeydown="if(event.key==='Enter')submitPulse()"><button class="btn" onclick="submitPulse()">Save answer</button>` : '<p class="empty">The hourly questions run 07:00 to 22:00. Outside that window, sleep is the job.</p>'}</div>
          <div><span class="eyebrow">Today</span>${gymToday ? `<div class="gymday">${esc(gymToday)}</div>` : ''}${planHtml}</div>
          <div><span class="eyebrow">Other priorities</span>${recs}</div>
        </div>
      </details>
      </div>
      <div class="t-o9">
      ${shape.extras ? itemCard() + sureCard() : ''}
      </div>
      <div class="t-o10">
      <details class="card quiet-details" ${hour >= 18 ? 'open' : ''}><summary>Evening check-in</summary><div class="grid c2"><input id="h-sleep" class="input" type="number" step="0.5" min="0" max="14" placeholder="Sleep last night (hours)"><input id="h-note" class="input" maxlength="200" placeholder="One line: what did you prove today?"></div><div class="row"><span class="mono" style="align-self:center">Moved today</span><button class="tap ${ck.gym==='yes'?'on':''}" data-ck="gym" data-v="yes" onclick="setCk('gym','yes')">Yes</button><button class="tap ${ck.gym==='no'?'on':''}" data-ck="gym" data-v="no" onclick="setCk('gym','no')">No</button><span class="mono" style="align-self:center;margin-left:12px">Energy</span>${[1,2,3,4,5].map(n => `<button class="tap ${ck.energy===n?'on':''}" data-ck="energy" data-v="${n}" onclick="setCk('energy',${n})">${n}</button>`).join('')}</div><button class="btn" onclick="submitCheckin()">Save evening check-in</button></details>
      </div>
      

        </div>
        <aside class="col-side" aria-label="Upcoming and learning">
      <div class="t-o2">${upcomingCard()}</div>
      <details class="card quiet-details"><summary>Weekly progress and proof</summary>${weeklySummary()}${whyStrip()}</details>
      <div class="t-o7">${learningCard()}</div>
      <div class="t-o8">
      ${!shape.gentle && botAlert ? `<div><button class="btn" onclick="setTab('system')">Check Telegram status</button></div>` : ''}
      ${shape.week ? `<section class="card"><span class="eyebrow">Your week</span>${wk.html}${dayPanel()}${shape.score ? scoreLine() : ''}</section>` : (shape.score ? scoreLine() : '')}
      </div>
        </aside>
      </div>
    </div>
  `;
}
function renderTasks(){
  const lanes = ['all','personal','study','lab','work'];
  const statuses = ['all','doing','inbox','done'];
  const filtered = DATA.tasks.filter(t => (state.lane==='all' || t.lane===state.lane) && (state.status==='all' || t.status===state.status));
  const filteredView=state.lane!=='all' || state.status!=='all';
  const select=(key,label,values)=>`<label class="mono">${label}<select class="input" onchange="state[this.dataset.filter]=this.value;render()" data-filter="${key}">
    ${values.map(v=>`<option value="${v}" ${state[key]===v?'selected':''}>${v==='all'?'All':v[0].toUpperCase()+v.slice(1)}</option>`).join('')}</select></label>`;
  const stages=['Draft in progress','Draft ready','Submitted','Grade recorded'];
  const cards = filtered.map(t => {
    const pillColor = t.status==='done'?'mint':(t.status==='doing'?'copper':'steel');
    const checklist=t.checklist||[], done=checklist.filter(c=>c.done).length, work=projectRead(t.id);
    const stage=stages[projectStages.indexOf(work.stage)], tracked=work.artifact||work.checkpoint||work.stage!=='draft';
    const checks=checklist.map(c=>`<li><span>${c.done?'✓ ':''}${esc(c.text)}</span><span class="mono">${c.done?'Done':'Open'}</span></li>`).join('');
    return `<article class="card${state.highlightTask===t.id?' hl':''}" id="task-${esc(t.id)}">
      <div class="chips"><span class="pill ${pillColor}">${esc(t.status)}</span>${t.due?`<span class="mono">Due <time datetime="${esc(t.due)}">${esc(t.due)}</time></span>`:''}</div>
      <h3>${esc(t.goal)}</h3>
      ${t.done_when?`<p><b>Finish line:</b> ${esc(t.done_when)}</p>`:''}
      ${tracked?`<p class="mono">Work card: ${esc(stage)}</p>`:''}
      <details class="quiet-details"><summary>Checklist and task details${checklist.length?' · '+done+'/'+checklist.length:''}</summary>
        <p class="mono">${esc(t.id)} · ${esc(t.lane)} · ${esc(t.level)}${t.route?' · '+esc(t.route):''} · ${Number(t.results_count)||0} saved results</p>
        ${checks?`<ul class="list">${checks}</ul>`:'<p class="empty">No checklist recorded.</p>'}
      </details>${projectFocusForm(t)}
    </article>`;
  }).join('');
  return `
    <section class="hero"><h1>Plan</h1><p>${filtered.length} of ${DATA.tasks.length} tasks · open a work card to set a finish line.</p></section>
    <div class="grid c2">${select('lane','Lane',lanes)}${select('status','Status',statuses)}</div>
    <details class="card quiet-details" ${!DATA.tasks.length?'open':''}><summary>New task</summary>
      <div class="grid c3">
        <label class="mono">Task<input id="t-sentence" class="input" placeholder="What needs to be done?"></label>
        <label class="mono">Level<select id="t-level" class="input"><option value="L2">L2 (branch / PR)</option><option value="L1">L1 (organize)</option><option value="L3">L3 (needs my explicit yes)</option></select></label>
        <button class="btn primary" onclick="submitNewTask()">Add task</button>
      </div>
    </details>
    <div class="grid c2">${cards || (filteredView ? '<div class="card"><p>No tasks match these filters.</p><div><button class="btn" data-reset="all" onclick="state.lane=state.status=this.dataset.reset;render()">Clear filters</button></div></div>' : '<div class="card"><p>No tasks yet. Add one above with a concrete next step.</p></div>')}</div>
  `;
}

function firstAvailableCurriculumSource(curriculum,sources){
  if(!curriculum) return sources[0];
  const step = (curriculum.steps || []).find(step=>step.source_available !== false && sources.some(source=>source.path===step.source_path));
  return step ? sources.find(source=>source.path===step.source_path) : undefined;
}
function renderStudy(){
  const s = DATA.study_engine;
  const sources = s.sources || [];
  const curricula = s.curricula || [];
  const curriculum = curricula[state.selectedCurriculum] || curricula[0];
  const candidate = sources[state.selectedSource];
  const solo = state.soloSource ? sources.find(source=>source.path===state.soloSource) : null;
  const selected = solo || ((candidate && curriculum?.steps?.some(step=>step.source_path===candidate.path && step.source_available !== false))
    ? candidate : firstAvailableCurriculumSource(curriculum,sources));
  if(state.studyReading && selected) return studyReader(selected);
  const bank = selected ? (s.banks||[]).find(b=>b.source && b.source.path===selected.path) : null;
  const steps = (curriculum?.steps || []).map((step,index)=>`<button class="journey-step ${esc(step.status)}" data-step="${String(index+1).padStart(2,'0')}" ${step.status === 'blocked' ? 'disabled' : ''} onclick="openJourneyStep(${esc(JSON.stringify(step.source_path))})"><b>${esc(step.title)}</b><small>${step.status === 'blocked' ? 'Source unavailable · restore the course note' : (step.outcomes||[]).map(esc).join(' · ')}</small></button>`).join('');
  return `
    <header class="page-heading"><div><p class="mono">Read one section, then explain it without notes</p><h1>Sources</h1></div></header>
    ${studySourcePicker(sources,selected)}
    <div class="journey-tabs">${curricula.map((row,index)=>`<button class="chip ${index===state.selectedCurriculum?'on':''}" aria-pressed="${index===state.selectedCurriculum}" onclick="selectCurriculum(${index})">${esc(row.title)} · ${row.progress_pct}%</button>`).join('')}</div>
    <div class="atelier study-desk">
      <aside class="syllabus" aria-label="Queue and sources">
        <span class="eyebrow">${esc(curriculum?.skill || 'Study path')}</span>
        <div class="bar" style="margin:10px 0"><b style="width:${Number(curriculum?.progress_pct)||0}%"></b></div>
        <span class="mono">${Number(curriculum?.completed_steps)||0} / ${curriculum?.steps?.length||0} lessons proved</span>
        <div style="margin-top:12px">${steps||'<p class="mono">Add a curriculum manifest to begin.</p>'}</div>
        ${curriculum ? `<button class="btn" onclick="refreshCurriculum(${esc(JSON.stringify(curriculum.id))})">Generate missing questions</button>` : ''}
      </aside>
      <section class="work-surface study-source-surface">${studySourcePanel(selected)}</section>
      <aside class="evidence-margin" aria-labelledby="study-source-tools-heading"><h2 class="sub" id="study-source-tools-heading">Source tools</h2>
        ${selected ? `<div class="margin-note"><b>Question bank</b>${bank ? bank.question_count+' questions · '+((bank.counts.verified||0)+(bank.counts.trusted||0))+' ready for recall' : 'Not created yet'}</div><button class="btn" onclick="createQuestionBank(${esc(JSON.stringify(selected.path))})">${bank?'Regenerate grounded bank':'Create grounded questions'}</button><details class="quiet-details"><summary>Source details</summary><div class="margin-note"><b>Path</b>${esc(selected.path)}</div><div class="margin-note"><b>Source checksum</b>${esc(selected.sha256.slice(0,10))}</div></details>` : ''}
        <details class="quiet-details study-capture" id="study-capture" ${state.studyCaptureOpen || !selected?'open':''} ontoggle="state.studyCaptureOpen=this.open"><summary>Add a local note</summary>
          <label for="note-title">Title</label><input id="note-title" class="input" placeholder="e.g. Joins and row grain">
          <label for="note-subject">Subject</label><input id="note-subject" class="input" placeholder="e.g. Databases">
          <label for="note-url">Source URL (optional)</label><input id="note-url" class="input">
          <label for="note-content">Note</label><textarea id="note-content" class="input" rows="8" placeholder="Paste notes. Markdown headings can become recall prompts."></textarea>
          <button class="btn" onclick="saveStudyNote()">Save to the local library</button>
        </details>
      </aside>
    </div>
  `;
}

function quickExamReport(results){
  const graded = results.filter(x => x.evaluation?.graded && Number.isFinite(x.evaluation.score));
  const waiting = results.length - graded.length;
  const review = graded.filter(x => x.evaluation.score < .7).length;
  const score = graded.length ? Math.round(100 * graded.reduce((sum, x) => sum + x.evaluation.score, 0) / graded.length) : null;
  return `<section class="hero"><h1>Exams</h1><p>${score === null ? 'No graded answers yet' : score + '% rubric coverage'} · ${graded.length} scored · ${waiting} awaiting review</p></section>
    <section class="card"><h2>Review your answers</h2><p>${review} scored ${review === 1 ? 'answer needs' : 'answers need'} review.</p>
    ${waiting ? '<p>Compare the ungraded answers with your course rubric before using this attempt to judge readiness.</p>' : ''}
    <button class="btn primary" onclick="state.examSession=null;state.examResults=[];setTab('practice')">Open Recall</button></section>`;
}
function renderExam(){
  const s = DATA.study_engine;
  const verified = (s.trust_counts.verified||0) + (s.trust_counts.trusted||0);
  const subjects = [...new Set((s.sources||[]).map(x=>x.subject).filter(Boolean))];
  const exams = (s.exams||[]).map(e=>`<li><span><b>${esc(e.title)}</b><br><span class="mono">${esc(e.path)}</span></span><button class="chip" onclick="copyText(${esc(JSON.stringify(e.path))})">Copy path</button></li>`).join('');
  if(state.examSession){
    const session=state.examSession, q=session.questions[session.index];
    if(!q) return quickExamReport(state.examResults);
    return `<section class="hero"><div class="eyebrow">Interactive test · ${session.index+1} of ${session.questions.length}</div><h1>Commit before feedback.</h1><p>The answer stays sealed until submission. Each rubric-scored answer updates your gap and streak evidence.</p></section><section class="desk-paper" style="max-width:900px;margin:auto"><div class="bar"><b style="width:${Math.round(100*session.index/session.questions.length)}%"></b></div><div class="review-prompt" style="margin:30px 0">${esc(q.prompt)}</div><textarea id="exam-answer" class="input" rows="10" placeholder="Write the complete answer from memory..."></textarea><button class="btn primary" onclick="submitExamAnswer()">Lock answer and grade</button></section>`;
  }
  return `
    <section class="hero"><div class="eyebrow">Exam Forge · blueprint before questions · separate sealed key</div><h1>Exams</h1><p>Only human-verified, source-grounded questions can enter a mock. The printable paper contains no answers; its answer key is kept apart from the questions.</p></section>
    <div class="trust-pipeline"><div class="trust-step"><strong>Draft · ${s.trust_counts.draft||0}</strong>Not eligible</div><div class="trust-step"><strong>Grounded · ${s.trust_counts.grounded||0}</strong>Exact source span</div><div class="trust-step"><strong>Verified · ${s.trust_counts.verified||0}</strong>Human checked</div><div class="trust-step"><strong>Trusted · ${s.trust_counts.trusted||0}</strong>Clean practice history</div></div>
    <div class="atelier">
      <aside class="syllabus" aria-label="Queue and sources"><span class="eyebrow">Blueprint coverage</span>${subjects.map(subject=>`<div class="margin-note"><b>${esc(subject)}</b>${(s.sources||[]).filter(x=>x.subject===subject).length} source(s)</div>`).join('')||'<p class="mono">Capture sources first.</p>'}</aside>
      <section class="desk-paper work-surface"><span class="eyebrow">Test now or freeze a paper</span><h2>Exam Blueprint</h2><label class="mono">Name</label><input id="exam-title" class="input" value="Practice Exam"><label class="mono">Subject or module</label><select id="exam-subject" class="input"><option value="">Mixed verified questions</option>${subjects.map(x=>`<option value="${esc(x)}">${esc(x)}</option>`).join('')}</select><div class="grid c2"><div><label class="mono">Questions</label><input id="exam-count" class="input" type="number" min="1" max="50" value="10"></div><div><label class="mono">Minutes</label><input id="exam-minutes" class="input" type="number" min="5" max="240" value="60"></div></div><div class="exam-seal">${verified} verified questions currently available. The engine refuses an exam larger than verified coverage.</div><div class="chips"><button class="btn primary" onclick="startQuickExam()"${verified ? '' : ' disabled'}>Start interactive test</button><button class="btn" onclick="forgeExam()"${verified ? '' : ' disabled'}>Create printable paper & key</button></div></section>
      <aside class="evidence-margin" aria-label="Evidence notes"><span class="eyebrow">Exam weather</span><div class="margin-note"><b>${verified>=10?'Ready for a mixed mock':'Coverage still building'}</b>${verified>=10?'You have enough verified items for a ten-question paper.':'Verify grounded questions in Recall Studio first.'}</div><div class="margin-note"><b>Realism rule</b>Match the real exam format, points, allowed aids and time before treating a score as evidence.</div><button class="btn" onclick="setTab('practice')">Review question trust</button></aside>
    </div>
    <section class="card" style="margin-top:20px"><span class="eyebrow">Frozen exam papers</span><ul class="list">${exams||'<li>No frozen source-grounded exam yet.</li>'}</ul></section>`;
}

function beginInterview(projectIndex, questionIndex){
  state.interviewProject = projectIndex; state.interviewQuestion = questionIndex; state.recOpen = true; setTab('build');
}

function nextInterviewQuestion(){
  const projects = (DATA.project_chamber || {}).projects || [];
  const p = projects[state.interviewProject] || {};
  state.interviewQuestion = (state.interviewQuestion + 1) % Math.max(1, (p.interview_questions || []).length);
  render();
}

function saveInterviewAnswer(){
  const answer = (document.getElementById('interview-answer') || {}).value || '';
  const checks = [...document.querySelectorAll('.interview-check')].filter(x=>x.checked).length;
  if(answer.trim().length < 40){ toast('Explain with enough detail to show ownership (at least 40 characters).'); return; }
  const key = 'lifeos_project_interviews';
  const rows = JSON.parse(localStorage.getItem(key) || '[]');
  const projects = (DATA.project_chamber || {}).projects || [];
  rows.push({project:(projects[state.interviewProject]||{}).id || '', question:state.interviewQuestion, score:checks, answer, at:new Date().toISOString()});
  localStorage.setItem(key, JSON.stringify(rows.slice(-50)));
  toast('Interview answer saved locally · self-score '+checks+'/'+document.querySelectorAll('.interview-check').length);
}

function recoveryMode(){
  state.plannedMin = 10;
  state.timerSec = 10 * 60;
  state.timerRunning = false; state.timerEnds=null; clearInterval(window._timerInt); studioSave();
  setTab(reviewCount() ? 'practice' : 'learning');
  toast('Recovery mode · one small proof, no backlog debt');
}

function filterSourceList(value){
  const query = String(value || '').trim().toLowerCase();
  document.querySelectorAll('[data-search]').forEach(node => {
    node.hidden = query && !String(node.dataset.search || '').includes(query);
  });
}

function selectCurriculum(index){
  state.selectedCurriculum = index; state.soloSource = '';
  const curriculum = (DATA.study_engine.curricula || [])[index];
  const sources = DATA.study_engine.sources || [];
  const first = firstAvailableCurriculumSource(curriculum,sources);
  state.selectedSource = sources.indexOf(first);
  render();
}

function openJourneyStep(sourcePath){
  const sourceIndex = (DATA.study_engine.sources || []).findIndex(source=>source.path===sourcePath);
  if(sourceIndex >= 0){ state.selectedSource=sourceIndex; state.soloSource=''; render(); }
}

async function refreshCurriculum(curriculum){
  const result = await apiPost('/api/study/refresh', {curriculum});
  if(result){ toast(`${result.created} bank(s) created · ${result.needs_verification} question(s) need review${result.missing_sources ? ` · ${result.missing_sources} unavailable source(s)` : ''}`); refreshState(); }
}

async function saveStudyNote(){
  const title = (document.getElementById('note-title') || {}).value || '';
  const subject = (document.getElementById('note-subject') || {}).value || '';
  const source_url = (document.getElementById('note-url') || {}).value || '';
  const content = (document.getElementById('note-content') || {}).value || '';
  if(!title.trim() || !content.trim()){ toast('Give the note a title and useful content first.'); return; }
  const result = await apiPost('/api/study/note', {title, subject, source_url, content});
  if(result){ toast('Source saved · '+result.path); refreshState(); }
}

async function createQuestionBank(source){
  const existing = (DATA.study_engine.banks || []).find(bank => bank.source && bank.source.path === source);
  let overwrite = false;
  if(existing){
    overwrite = confirm('Regenerating replaces this bank, including its verification states. Continue only if the source changed.');
    if(!overwrite) return;
  }
  const result = await apiPost('/api/study/bank', {source, overwrite});
  if(result){ toast('Grounded question bank created · verify it in Recall Studio'); location.hash='#practice'; showTab('practice'); refreshState(); }
}

async function revealPractice(questionId){
  const field = document.getElementById('recall-draft-'+questionId);
  const question = recallQuestion(DATA.study_engine);
  if(state.recallBusy || !field || question?.id !== questionId || state.revealedAnswer) return;
  const original=field.value, draft=original.trim();
  if(draft.length < 12){toast('Write at least 12 characters before checking the source.');field.focus();return;}
  const elapsed_seconds=recallElapsed();
  state.recallBusy=true;
  field.closest('form').querySelector('button').disabled=true;
  try{
    const result=await apiPost('/api/study/submit',{question_id:questionId,response:draft,elapsed_seconds});
    if(result){
      acknowledgeDraft(field,original);
      state.committedResponse=draft;
      state.recalledQuestion=question;
      state.revealedAnswer=result;
    }
  }finally{state.recallBusy=false;render();}
  (document.getElementById('recall-feedback') || document.getElementById(field.id))?.focus();
}

function recallElapsed(){
  return Math.min(14400,Math.max(0,Math.round((Date.now()-state.practiceStartedAt)/1000)));
}
async function ratePractice(rating){
  const feedback=state.revealedAnswer;
  if(!feedback || feedback.recorded || state.recallBusy) return;
  state.recallBusy=true; render();
  try{
    const result=await apiPost('/api/study/attempt',{question_id:feedback.question_id,rating,elapsed_seconds:recallElapsed(),response:state.committedResponse});
    if(result){feedback.recorded=true;feedback.attempt=result;}
  }finally{state.recallBusy=false;render();}
  (document.querySelector('.recall-retry') || document.getElementById('recall-feedback'))?.focus();
}
async function finishRecall(){
  if(state.recallBusy) return;
  state.recallBusy=true; render();
  const fresh=await refreshState();
  state.recallBusy=false;
  if(fresh){pickRecall('');}
  else render();
}

async function reviewGrounded(bankPath, questionId){
  const result = await apiPost('/api/study/review-answer', {question_id:questionId});
  if(!result) return;
  const desk = document.getElementById('grounded-review');
  if(!desk) return;
  desk.innerHTML = `<span class="eyebrow">Human verification · compare every word</span><h2>${esc(result.prompt)}</h2><div class="answer-sheet"><p>${esc(result.answer)}</p><span class="mono">${esc(result.citation)} · SHA ${esc((result.source_sha256||'').slice(0,12))}</span></div><p>Promote only when the prompt is clear, the answer is correct, and the citation really supports it.</p><div class="chips"><button class="btn primary" id="verify-question">Mark verified</button><button class="btn" id="reject-question">Return to draft</button></div>`;
  document.getElementById('verify-question').onclick = () => verifyGrounded(bankPath, questionId, 'verified');
  document.getElementById('reject-question').onclick = () => verifyGrounded(bankPath, questionId, 'draft');
}

async function verifyGrounded(bankPath, questionId, trust){
  const result = await apiPost('/api/study/trust', {bank:bankPath, question_id:questionId, trust});
  if(result){ toast('Question trust changed to '+trust); refreshState(); }
}

async function forgeExam(){
  const title = (document.getElementById('exam-title') || {}).value || 'Practice Exam';
  const subject = (document.getElementById('exam-subject') || {}).value || '';
  const count = Number((document.getElementById('exam-count') || {}).value || 10);
  const minutes = Number((document.getElementById('exam-minutes') || {}).value || 60);
  const result = await apiPost('/api/study/exam', {title, subject, count, minutes});
  if(result){ toast('Exam frozen · paper '+result.exam_path); refreshState(); }
}

function startQuickExam(){
  const count=Math.max(1,Math.min(20,Number((document.getElementById('exam-count')||{}).value||10)));
  const subject=((document.getElementById('exam-subject')||{}).value||'').toLowerCase();
  const questions=[];
  for(const bank of (DATA.study_engine.banks||[])){
    const sourceText=((bank.source||{}).title+' '+(bank.source||{}).path).toLowerCase();
    if(subject && !sourceText.includes(subject)) continue;
    for(const q of (bank.questions||[])) if(['verified','trusted'].includes(q.trust)) questions.push(q);
  }
  if(questions.length<count){ toast(`Only ${questions.length} verified questions match. Choose fewer or generate and verify more.`); return; }
  state.examSession={questions:questions.slice(0,count),index:0,started:Date.now()}; state.examResults=[]; render();
}

async function submitExamAnswer(){
  const session=state.examSession, q=session?.questions?.[session.index]; if(!q) return;
  const response=((document.getElementById('exam-answer')||{}).value||'').trim();
  if(response.length<12){toast('Write a complete attempt before grading.');return;}
  const result=await apiPost('/api/study/submit',{question_id:q.id,response,elapsed_seconds:Math.round((Date.now()-session.started)/1000)});
  if(result){state.examResults.push(result);session.index+=1;session.started=Date.now();render();}
}

async function copyText(value){
  try { await navigator.clipboard.writeText(value); toast('Path copied'); }
  catch(_error){ toast(value); }
}

function renderAgents(){
  const r = DATA.runs;
  const cards = (DATA.prompt_cards||[]).map(c => `<li><span><b>${esc(c.name)} (v${esc(c.version)})</b> — ${esc(c.goal)}<br><span class="mono">${esc(c.file)}</span></span><span class="pill copper">5/5 Offline Runner</span></li>`).join('');
  const runRows = (r.runs||[]).map(x => `<li><span><b class="mono">${esc(x.run_id)}</b> · ${esc(x.command)} · ${esc(x.model || (x.reviewers||[]).join(','))}<br><span class="mono">${esc(x.task || '')} · ${esc(x.started_at || x.date)}</span></span><span class="pill ${x.status==='ok'?'mint':'clay'}">${esc(x.status)}</span></li>`).join('');
  return `
    <section class="hero">
      <div class="eyebrow">Secondary system view · Reliability supports learning</div>
      <h1>System health</h1>
    </section>
    ${botCard()}
    <div class="grid c3">
      <div class="card stat"><span class="eyebrow">Total Logged Runs</span><div class="n">${r.total_matching}</div><div class="l">Status ok: ${(r.by_status||{}).ok || 0}</div></div>
      <div class="card stat"><span class="eyebrow">Avg Duration</span><div class="n">${r.avg_duration_s || '—'} s</div><div class="l">Across measured runs</div></div>
      <div class="card stat"><span class="eyebrow">Context Tokens</span><div class="n">${r.total_context_tokens}</div><div class="l">Core cap <= 2,000 tok</div></div>
    </div>
    <div class="card" style="margin-top:16px">
      <span class="eyebrow">Work Lane Separation · Prompt Lab Cards</span>
      <h2 class="sub">Synthetic Offline Prompt Cards</h2>
      <ul class="list">${cards}</ul>
    </div>
    <details class="card" style="margin-top:16px">
      <summary class="eyebrow" style="cursor:pointer">Immutable Execution Kernel Audit (logs/runs.jsonl) · tap to open</summary>
      <ul class="list">${runRows}</ul>
    </details>
  `;
}

function renderLoops(){
  const k = DATA.kaizen;
  const wk = k.weakest_area || {};
  return `
    <header class="page-heading"><h1>Weekly review</h1></header>
    ${weeklyReview()}
    <details class="week-sheet"><summary>Weekly priorities and recent wins</summary>${weeklyDecisions()}</details>
    <div class="grid c2">
      <details class="card quiet-details">
        <summary>Monthly system diagnostic · ${esc(k.month)}</summary>
        <h2 class="sub">5-Question Diagnostic (${k.from} to ${k.to})</h2>
        <ul class="list">
          <li><span><b>1. Routing waste:</b> ${k.routing_waste.total_runs} runs; ${Object.keys(k.routing_waste.non_ok_statuses||{}).length ? 'failed: ' + esc(Object.entries(k.routing_waste.non_ok_statuses).map(([s,n])=>n+' '+s).join(', ')) : 'no failed runs'}</span></li>
          <li><span><b>2. Move to Tier 0:</b> ${(k.tier0_candidates||[]).map(c=>esc(c.task+' ('+c.count+'x)')).join(', ') || 'none'}</span></li>
          <li><span><b>3. Top leverage change:</b> ${esc(plainCmd(k.top_change))}</span></li>
          <li><span><b>4. Weakest area (${esc(wk.area)}):</b> ${wk.proofs} proofs, ${wk.hours} h -> ${esc(plainCmd(wk.experiment))}</span></li>
          <li><span><b>5. Active 4-week trials:</b> ${(k.pending_trials||[]).length} in the change log</span></li>
        </ul>
      </details>
      <div class="paper">
        <h2>Your rules</h2>
        ${(DATA.laws||[]).length ? `<ol style="padding-left:20px;margin:0;display:grid;gap:6px">${DATA.laws.map(l => `<li value="${l.n||0}"><b>${esc(l.title)}</b> ${esc(l.detail)}</li>`).join('')}</ol>` : '<p>Your numbered rules appear here once you have written them down.</p>'}
      </div>
    </div>
  `;
}

function saveCheckin(val){
  state.checkin = val;
  localStorage.setItem('lifeos_checkin_'+isoLocal(new Date()), val);
  toast('Check-in recorded: ' + val);
  render();
}

function toggleTimer(){
  if(state.timerRunning){
    studioTick(); state.timerRunning=false; state.timerEnds=null; clearInterval(window._timerInt);
  } else {
    if(state.timerSec<=0) state.timerSec=state.plannedMin*60;
    state.timerRunning=true; state.timerEnds=Date.now()+state.timerSec*1000;
    clearInterval(window._timerInt);
    window._timerInt=setInterval(studioTick,1000);
  }
  studioSave(); studioUpdateClock();
}

function renderCommunications(){
  const c = DATA.communications || {channels:[],policy:{}};
  const marks = {gmail:'G',outlook:'O',whatsapp:'WA'};
  const labels = {ready:'ready',setup:'setup needed',planned:'planned'};
  const tones = ['Clear and warm','Short and direct','Professional','Friendly'];
  const channels = (c.channels || []).map(ch => `
    <article class="card channel">
      <div class="channel-mark">${esc(marks[ch.id] || ch.label.slice(0,2).toUpperCase())}</div>
      <div><h2 class="sub">${esc(ch.label)}</h2><p>${esc(ch.detail)}</p></div>
      <span class="pill ${ch.status==='ready'?'mint':ch.status==='setup'?'copper':'steel'}">${esc(labels[ch.status] || ch.status)}</span>
    </article>`).join('');
  return `
    <section class="hero">
      <div class="eyebrow">Communication Hub · calm, deliberate, supervised</div>
      <h1>Replies</h1>
      <p>Bring email and WhatsApp Business into one safe flow: inspect only when you ask, prepare a draft, let you edit it, and send only after an explicit confirmation.</p>
    </section>
    <div class="grid c2">
      <section class="channel-grid">${channels}</section>
      <section class="card reply-studio">
        <span class="eyebrow">Reply studio</span>
        <h2>Shape a reply before sending</h2>
        <label class="mono" for="reply-channel">Channel</label>
        <select class="input" id="reply-channel">${(c.channels||[]).map(ch=>`<option>${esc(ch.label)}</option>`).join('')}</select>
        <label class="mono" for="reply-tone">Tone</label>
        <select class="input" id="reply-tone">${tones.map(t=>`<option>${t}</option>`).join('')}</select>
        <label class="mono" for="reply-context">What must the reply achieve?</label>
        <textarea class="input" id="reply-context" rows="3" placeholder="Example: confirm Tuesday at 14:00, thank them, ask for the agenda"></textarea>
        <label class="mono" for="reply-draft">Your draft</label>
        <textarea class="input" id="reply-draft" rows="7" placeholder="Draft here, or ask your connected assistant to prepare one."></textarea>
        <div class="reply-actions"><button class="btn primary" onclick="copyReply()">Copy draft</button><button class="btn" onclick="saveReplyDraft()">Save on this device</button><button class="btn" onclick="clearReplyDraft()">Clear</button></div>
        <div class="privacy-note"><b>PRIVATE</b><span>Drafts stay in this browser. They are not added to the static export or Git repository.</span></div>
      </section>
    </div>
    <section class="card" style="margin-top:15px">
      <span class="eyebrow">Permission ladder</span><h2>You remain the final sender.</h2>
      <ol class="permission-ladder"><li><b>Read on request</b><br>Never monitor silently.</li><li><b>Summarize</b><br>Surface urgency and action.</li><li><b>Prepare a draft</b><br>Match your tone and facts.</li><li><b>Confirm, then send</b><br>No autonomous sending.</li></ol>
    </section>
    <section class="notice" style="margin-top:15px"><b>WhatsApp boundary:</b> LifeOS will use Meta's official WhatsApp Business Platform only. Personal-account scraping or browser automation is too fragile and risks account suspension.</section>`;
}

function replyDraftKey(){ return 'lifeos_reply_draft_v1'; }
function restoreReplyDraft(){
  const el=document.getElementById('reply-draft'); if(!el) return;
  try { const d=JSON.parse(localStorage.getItem(replyDraftKey())||'{}'); el.value=d.draft||''; document.getElementById('reply-context').value=d.context||''; } catch(_e){}
}
function saveReplyDraft(){
  localStorage.setItem(replyDraftKey(),JSON.stringify({draft:document.getElementById('reply-draft').value,context:document.getElementById('reply-context').value,updated:new Date().toISOString()})); toast('Draft saved privately on this device.');
}
function clearReplyDraft(){ localStorage.removeItem(replyDraftKey()); document.getElementById('reply-draft').value=''; document.getElementById('reply-context').value=''; toast('Local draft cleared.'); }
async function copyReply(){ const value=document.getElementById('reply-draft').value.trim(); if(!value){toast('Write or paste a draft first.');return;} try{await navigator.clipboard.writeText(value);toast('Draft copied. Nothing was sent.');}catch(_e){toast('Clipboard access was blocked; select the draft and copy it manually.');} }

function setSessionLength(minutes){
  if(state.timerRunning){ toast('Pause the current block before changing its length.'); return; }
  state.plannedMin = minutes;
  state.timerSec = minutes * 60; studioSave();
  render();
}

async function finishStudySession(){
  if(state.studioSaving) return;
  if(state.timerRunning) studioTick();
  const elapsedMin = state.plannedMin - (state.timerSec / 60);
  if(elapsedMin < 1){ toast('Study for at least one minute before logging the session.'); return; }
  const topicEl = document.getElementById('session-topic');
  const proofEl = document.getElementById('session-proof');
  const topic = topicEl ? topicEl.value : 'Study session';
  const originalProof=proofEl?.value || '';
  const proof=originalProof.trim(), mission=state.sessionMission;
  if(mission && !proof){ toast('Name the proof you produced before finishing.'); proofEl?.focus(); return; }
  const hours = Math.round((elapsedMin / 60) * 100) / 100;
  const note = (topic + (proof ? ' · proof: ' + proof : ' · recall proof pending')).slice(0,200);
  state.timerRunning=false; state.timerEnds=null; clearInterval(window._timerInt); studioSave(); studioUpdateClock();
  state.studioSaving=true;
  try {
    const res=await apiPost('/api/log',{action:'hours',area:'study',hours,note},true);
    if(res){
      if(proofEl){
        const key=draftKey(proofEl), current=document.getElementById(proofEl.id);
        if(current && draftKey(current)===key && current.value===originalProof) current.value='';
        if(state.drafts[key]===originalProof) clearDraft(key);
      }
      if(mission){
        state.sessionReceipt={minutes:Math.round(elapsedMin),proof,topic,track:mission.track,skill:mission.skill};
      }
      state.sessionMission=null; state.sessionInterrupted=false; state.sessionTopic='';
      state.timerSec=state.plannedMin*60; writeStudioRecord('study',null);
      toast('Study session saved: '+elapsedMin.toFixed(0)+' min'+(proof?' · proof recorded':''));
      await refreshState();
    }
  } finally { state.studioSaving=false; }
}

function markRecall(index, rating){
  const skill = ((DATA.learning.due_skills || [])[index] || {}).skill || 'skill';
  const key = 'lifeos_recall_' + isoLocal(new Date());
  const rows = JSON.parse(localStorage.getItem(key) || '[]');
  rows.push({skill, rating, at:new Date().toISOString()});
  localStorage.setItem(key, JSON.stringify(rows));
  toast('Recall rated ' + rating + '. Log a proof after solving or explaining it.');
}

async function submitHours(){
  const area = document.getElementById('q-area').value;
  const hours = document.getElementById('q-hours').value;
  const note = document.getElementById('q-note').value;
  const res = await apiPost('/api/log', {action:'hours', area, hours, note});
  if(res){ toast('Logged to hours.csv: ' + res.line); refreshState(); }
}

async function submitHealth(){
  const sleep = document.getElementById('h-sleep').value;
  const gym = document.getElementById('h-gym').value;
  const energy = document.getElementById('h-energy').value;
  const res = await apiPost('/api/log', {action:'health', sleep, gym, energy});
  if(res){ toast('Logged to health.csv: ' + res.line); refreshState(); }
}

async function submitNewTask(){
  const sentence = document.getElementById('t-sentence').value;
  const level = document.getElementById('t-level').value;
  const res = await apiPost('/api/task', {sentence, level});
  if(res){ toast('Created ' + res.path); refreshState(); }
}

function render(){
  const FOCUSABLE = '#view button,#view input,#view select,#view textarea,#view summary';
  const active = document.activeElement, before = active && active.matches && active.matches(FOCUSABLE) ? [...document.querySelectorAll(FOCUSABLE)] : null;
  const index = before ? before.indexOf(active) : -1, tag = active && active.tagName, wasTab = state.tab;
  const id=active?.id, key=id ? draftKey(active) : '', caret=active?.selectionStart, anchor=active?.selectionEnd;
  renderView();
  const field=id && document.getElementById(id);
  if(field && state.tab===wasTab && key===draftKey(field) && field.tagName===tag){
    field.focus({preventScroll:true});
    if(Number.isFinite(caret) && typeof field.setSelectionRange==='function') field.setSelectionRange(caret,anchor);
    return;
  }
  if(index >= 0 && state.tab === wasTab){
    const after = [...document.querySelectorAll(FOCUSABLE)];
    if(after.length === before.length && after[index] && after[index].tagName === tag && after[index] !== document.activeElement) after[index].focus({preventScroll: true});
  }
}
function renderView(){
  const el = document.getElementById('view');
  document.querySelectorAll('.nav').forEach(b => { const on = b.dataset.group ? b.dataset.group === groupOf(state.tab) : b.dataset.tab === state.tab; b.classList.toggle('on', on); if(on) b.setAttribute('aria-current', 'page'); else b.removeAttribute('aria-current'); });
  if(!['today','life','projects','tasks','study','recall','practice','drill','goals','applications','radar','mock','exam','mastery','career','build','system','agents','reflection','loops','communications','reply','learning'].includes(state.tab)) state.tab = 'today';
  if(state.tab === 'today') el.innerHTML = renderToday();
  else if(state.tab === 'life') bwRenderLife(el);
  else if(state.tab === 'projects' || state.tab === 'tasks') el.innerHTML = renderTasks();
  else if(state.tab === 'study') el.innerHTML = renderStudy();
  else if(state.tab === 'recall' || state.tab === 'practice') el.innerHTML = renderPractice();
  else if(state.tab === 'drill') el.innerHTML = renderDrill();
  else if(state.tab === 'goals') el.innerHTML = renderGoals() + directionExtras();
  else if(state.tab === 'applications') el.innerHTML = renderApplications();
  else if(state.tab === 'radar') el.innerHTML = renderRadar();
  else if(state.tab === 'mock') el.innerHTML = renderMock();
  else if(state.tab === 'exam') el.innerHTML = renderExam();
  else if(state.tab === 'mastery' || state.tab === 'career') el.innerHTML = renderCareer();
  else if(state.tab === 'build') el.innerHTML = renderProjectChamber();
  else if(state.tab === 'system' || state.tab === 'agents') el.innerHTML = renderAgents();
  else if(state.tab === 'reflection' || state.tab === 'loops') el.innerHTML = renderLoops();
  else if(state.tab === 'communications' || state.tab === 'reply') { el.innerHTML = renderCommunications(); restoreReplyDraft(); }
  else el.innerHTML = renderLearning();
  afterRender(el);
}
__LIFEOS_DRILL_JS__
restoreStudio();
applyStudioRoute(location.hash);
studioUpdateClock();
if(state.weeklyFocus) weeklyClock();
__LIFEOS_LIVE_JS__
</script>
</body>
</html>
"""
