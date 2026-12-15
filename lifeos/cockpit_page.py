"""The Study Atelier page of `lifeos cockpit` as one HTML template string (moved out of cockpit.py so that module is about
data and serving, not markup). It has no imports and no logic; `cockpit.render_cockpit_html` fills it."""
COCKPIT_HTML_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="theme-color" content="#1B2821">
<meta name="color-scheme" content="light dark">
<meta name="apple-mobile-web-app-capable" content="yes"><meta name="mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-title" content="LifeOS"><meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<link rel="icon" href="/icon-192.png"><link rel="apple-touch-icon" href="/icon-180.png"><link rel="manifest" href="/manifest.webmanifest">
<title>Braille × LifeOS · cockpit</title>
<style>
html,body{max-width:100%;overflow-x:clip;-webkit-text-size-adjust:100%}body{padding-top:env(safe-area-inset-top)}.dot{cursor:pointer;background:none;font:inherit;padding:0}.dayp{margin-top:14px;padding-top:12px;border-top:1px solid var(--hair);font-size:.9rem}.dayp h3{margin:0 0 6px;font-size:1rem}.dayp p{margin:4px 0}
:root{
  color-scheme:light;
  --desk:#F2F5F8;--paper:#FFFFFF;--paper-2:#E9EEF4;--ink:#141A23;--muted:#536071;--faint:#5C687A;
  --rail:#101723;--rail-2:#182233;--rail-text:#F7F9FC;--line:#D5DCE6;--line-strong:#AAB5C5;
  --blue:#5046E5;--red:#C43E4D;--moss:#087F72;--ochre:#9A4A0B;--shadow:0 24px 60px rgba(22,34,52,.10);
  --text:var(--ink);--mute:var(--muted);--dim:var(--faint);--surface:var(--paper);--surface-2:var(--paper-2);--surface-3:#232A25;
  --hair:rgba(28,26,23,.13);--copper:var(--ochre);--copper-ink:#704512;--mint:var(--moss);--steel:var(--blue);--clay:var(--red);
  --on-paper:var(--ink);--on-paper-dim:var(--muted);--font-display:'Segoe UI Variable Display','Segoe UI',Arial,sans-serif;
  --font-serif:'Segoe UI Variable Text','Segoe UI',Arial,sans-serif;--font-sans:'Segoe UI Variable Text','Segoe UI',Arial,sans-serif;--font-mono:'Cascadia Mono',Consolas,monospace;
  --r:14px;--r-s:8px;--r-lg:20px;--gutter:clamp(18px,3.2vw,52px);
}
body.night{color-scheme:dark;--desk:#080B12;--paper:#111722;--paper-2:#182131;--ink:#F4F7FB;--muted:#B9C3D2;--faint:#8D99AB;--rail:#070A10;--rail-2:#101722;--rail-text:#F8FAFD;--line:#2E3A4C;--line-strong:#58677D;--blue:#9B96FF;--red:#FF8D9B;--moss:#55D6C2;--ochre:#FFB067;--shadow:0 28px 72px rgba(0,0,0,.45);--hair:rgba(244,247,251,.14);--text:#F4F7FB;--mute:#B9C3D2;--dim:#8D99AB;--surface:#111722;--surface-2:#182131;--on-paper:#F4F7FB;--on-paper-dim:#B9C3D2}
*,*::before,*::after{box-sizing:border-box}
html{scroll-behavior:smooth} body{margin:0;background:radial-gradient(circle at 72% -10%,color-mix(in srgb,var(--blue) 9%,transparent),transparent 35rem),var(--desk);color:var(--text);font-family:var(--font-sans);line-height:1.58;min-height:100dvh}
button,input,select,textarea{font:inherit} button:focus-visible,input:focus-visible,select:focus-visible,textarea:focus-visible{outline:3px solid color-mix(in srgb,var(--blue) 55%,transparent);outline-offset:2px}
h1,h2,h3{margin:0;line-height:1.12} h1{font:680 clamp(2.15rem,4.8vw,4.5rem)/.98 var(--font-display);letter-spacing:-.055em} h2{font:650 clamp(1.35rem,2.4vw,2.05rem)/1.1 var(--font-display);letter-spacing:-.025em} h3{font-size:1rem;font-weight:700}
h2.sub{font-family:inherit;font-size:1rem;font-weight:700;line-height:1.12;letter-spacing:0}
.eyebrow{font:600 .68rem/1.4 var(--font-mono);letter-spacing:.13em;text-transform:uppercase;color:var(--ochre)} .mono{font:400 .72rem/1.55 var(--font-mono);color:var(--mute)}
.shell{display:grid;min-height:100dvh}.rail{background:linear-gradient(180deg,var(--rail),var(--rail-2));color:var(--rail-text);align-self:stretch;z-index:5;border-right:1px solid rgba(255,255,255,.09)}.rail-in{position:sticky;top:0;max-height:100dvh;overflow:auto;padding:24px 15px;box-sizing:border-box}
@media (min-width:920px){.shell{grid-template-columns:248px minmax(0,1fr)}}
.brand{padding:4px 10px 22px;border-bottom:1px solid rgba(255,255,255,.12);margin-bottom:11px}.brand b{font:700 1.25rem/1.2 var(--font-display);letter-spacing:-.035em;display:block;margin:3px 0}.brand .mono{color:rgba(247,249,252,.68)}
.rail-tools{display:flex;gap:6px;margin-top:13px}.rail-tool{border:1px solid rgba(255,255,255,.22);background:rgba(255,255,255,.04);color:var(--rail-text);padding:7px 10px;border-radius:8px;cursor:pointer;font-size:.72rem}
.grp{padding:17px 11px 6px;font:600 .62rem/1 var(--font-mono);letter-spacing:.14em;text-transform:uppercase;color:rgba(238,232,218,.43)}
.nav{display:flex;align-items:center;justify-content:space-between;padding:10px 11px;text-decoration:none;color:rgba(247,249,252,.72);font-size:.84rem;cursor:pointer;border:0;border-left:3px solid transparent;background:transparent;width:100%;text-align:left;border-radius:8px}
.nav:hover{background:rgba(255,255,255,.07);color:var(--rail-text)}.nav.on{background:linear-gradient(90deg,rgba(155,150,255,.20),rgba(155,150,255,.06));color:#fff;border-left-color:#A6A1FF}.nav .mono{color:rgba(247,249,252,.50)}
.main{padding:var(--gutter);max-width:1540px;width:100%;min-width:0}.hero{padding:clamp(20px,3vw,38px);border:1px solid var(--line);border-radius:var(--r-lg);margin-bottom:24px;background:linear-gradient(135deg,color-mix(in srgb,var(--paper) 97%,var(--blue)),var(--paper));box-shadow:0 1px 0 rgba(255,255,255,.35)}.hero h1{max-width:920px;margin:10px 0 13px}.hero p{max-width:76ch;color:var(--muted);font-size:1.02rem}
.grid{display:grid;gap:15px}@media (min-width:700px){.grid.c2{grid-template-columns:repeat(2,minmax(0,1fr))}.grid.c3{grid-template-columns:repeat(3,minmax(0,1fr))}.grid.c4{grid-template-columns:repeat(4,minmax(0,1fr))}}
.card{background:var(--paper);color:var(--text);border:1px solid var(--line);border-radius:var(--r);padding:20px;display:grid;gap:11px;align-content:start;box-shadow:0 1px 2px rgba(22,34,52,.05)}.card:hover{border-color:var(--line-strong)}
.stat{box-shadow:none;border-width:0 0 1px;background:transparent;padding:14px 2px}.stat .n{font:400 2.4rem/1 var(--font-display)}.stat .l{color:var(--mute);font-size:.8rem}
.pill{display:inline-flex;align-items:center;gap:6px;padding:3px 8px;border-radius:var(--r-s);font:600 .62rem/1.4 var(--font-mono);letter-spacing:.055em;text-transform:uppercase;border:1px solid var(--line);color:var(--mute)}.pill.copper{color:var(--ochre);border-color:color-mix(in srgb,var(--ochre) 45%,var(--line))}.pill.mint{color:var(--moss);border-color:color-mix(in srgb,var(--moss) 45%,var(--line))}.pill.steel{color:var(--blue);border-color:color-mix(in srgb,var(--blue) 45%,var(--line))}.pill.clay{color:var(--red);border-color:color-mix(in srgb,var(--red) 45%,var(--line))}
.chips{display:flex;flex-wrap:wrap;gap:7px;margin:9px 0}.chip{padding:7px 11px;border:1px solid var(--line);border-radius:var(--r-s);font-size:.78rem;cursor:pointer;background:transparent;color:var(--mute)}.chip:hover,.chip.on{border-color:var(--blue);color:var(--blue);background:color-mix(in srgb,var(--blue) 7%,transparent)}
.btn{padding:10px 15px;border-radius:var(--r-s);border:1px solid var(--line-strong);background:var(--paper);color:var(--text);cursor:pointer;font-size:.82rem;font-weight:700}.btn:hover{transform:translateY(-1px);border-color:var(--blue);box-shadow:0 6px 18px rgba(40,48,72,.12)}.btn.primary{background:var(--blue);color:#fff;border-color:var(--blue)}body.night .btn.primary{color:#0A0C12}.btn.danger{color:var(--red);border-color:var(--red)}
.input{width:100%;padding:11px 12px;border-radius:var(--r-s);border:1px solid var(--line);background:var(--paper);color:var(--text);font-size:.86rem}.input::placeholder{color:var(--faint);opacity:1}select.input option{background:var(--paper);color:var(--text)}textarea.input{resize:vertical;line-height:1.55}
.bar{height:5px;background:var(--line);overflow:hidden}.bar b{display:block;height:100%;background:var(--ochre)}.bar.mint b{background:var(--moss)}
.list{list-style:none;margin:0;padding:0}.list li{display:flex;justify-content:space-between;align-items:flex-start;gap:12px;padding:11px 0;border-top:1px solid var(--hair);font-size:.86rem}.list li:first-child{border-top:0}
.paper,.desk-paper{background:var(--paper);color:var(--on-paper);border:1px solid var(--line);border-radius:18px;padding:clamp(25px,4vw,54px);font:400 1.01rem/1.75 var(--font-serif);box-shadow:var(--shadow)}.paper h2,.desk-paper h2{font-family:var(--font-display);color:var(--on-paper);margin-bottom:10px}
.notice{border-left:3px solid var(--ochre);padding:10px 14px;background:color-mix(in srgb,var(--ochre) 8%,transparent);font-size:.84rem}.learning-loop{display:grid;grid-template-columns:repeat(5,1fr);border:1px solid var(--line);margin-top:18px}.learning-step{padding:11px;border-right:1px solid var(--line);font-size:.73rem;color:var(--mute)}.learning-step:last-child{border-right:0}.learning-step b{display:block;color:var(--text);font:650 .65rem var(--font-mono);margin-bottom:4px}
.focus-card{background:linear-gradient(160deg,var(--paper),color-mix(in srgb,var(--paper) 90%,var(--blue)));border-top:5px solid var(--blue);box-shadow:var(--shadow)}.session-clock{font:720 clamp(3.6rem,8vw,6.8rem)/.9 var(--font-display);letter-spacing:-.075em;color:var(--blue)}.soft{background:var(--paper-2)}
.atelier{display:grid;gap:18px;align-items:start}.syllabus{background:transparent;border:0;border-right:1px solid var(--line);padding-right:15px}.work-surface{min-width:0}.evidence-margin{border-left:1px solid var(--line);padding-left:16px;position:sticky;top:20px}.book-spine{display:block;width:100%;text-align:left;padding:11px 10px;border:0;border-bottom:1px solid var(--line);background:transparent;color:var(--mute);cursor:pointer}.book-spine:hover,.book-spine.on{color:var(--text);border-left:3px solid var(--blue);padding-left:13px;background:color-mix(in srgb,var(--blue) 10%,transparent)}
.note-body{white-space:pre-wrap;word-wrap:break-word;font:400 1rem/1.72 var(--font-serif);max-width:78ch;margin:0}.margin-note{padding:12px 0;border-bottom:1px solid var(--line);font-size:.8rem}.margin-note b{display:block;color:var(--blue)}
.trust-pipeline{display:grid;grid-template-columns:repeat(4,1fr);border:1px solid var(--line);margin:12px 0}.trust-step{padding:12px;border-right:1px solid var(--line);font-size:.75rem}.trust-step:last-child{border:0}.trust-step strong{display:block;font-family:var(--font-mono);font-size:.66rem;text-transform:uppercase;color:var(--blue)}
.review-prompt{font:400 clamp(1.55rem,3.2vw,2.55rem)/1.2 var(--font-display);max-width:26ch}.answer-sheet{border-left:4px solid var(--moss);background:color-mix(in srgb,var(--moss) 8%,var(--paper));padding:20px;font-family:var(--font-serif);line-height:1.7}.exam-seal{border:1px dashed var(--red);padding:14px;color:var(--red);font-family:var(--font-mono)}
.project-card summary{cursor:pointer;list-style:none}.project-card summary::-webkit-details-marker{display:none}.project-meta{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px}.steps{counter-reset:build-step;list-style:none;margin:0;padding:0;display:grid;gap:8px}.steps li{counter-increment:build-step;padding:10px 12px 10px 40px;border-top:1px solid var(--line);position:relative;font-size:.84rem}.steps li::before{content:counter(build-step);position:absolute;left:10px;color:var(--ochre);font-family:var(--font-mono)}.interview{border-top:4px solid var(--blue)}.rubric{display:grid;gap:7px}.rubric label{display:flex;gap:8px;align-items:flex-start;font-size:.82rem;color:var(--mute)}
.channel-grid{display:grid;gap:13px}.channel{display:grid;grid-template-columns:42px minmax(0,1fr) auto;gap:13px;align-items:start}.channel-mark{width:42px;height:42px;border-radius:12px;display:grid;place-items:center;background:color-mix(in srgb,var(--blue) 12%,var(--paper));color:var(--blue);font:750 .78rem var(--font-mono)}.channel p{margin:4px 0 0;color:var(--muted);font-size:.82rem}.permission-ladder{counter-reset:permission;list-style:none;padding:0;margin:0;display:grid;grid-template-columns:repeat(4,1fr);border:1px solid var(--line)}.permission-ladder li{counter-increment:permission;padding:15px;border-right:1px solid var(--line);font-size:.78rem}.permission-ladder li:last-child{border-right:0}.permission-ladder li::before{content:'0' counter(permission);display:block;color:var(--ochre);font:650 .66rem var(--font-mono);margin-bottom:7px}.reply-studio{border-top:5px solid var(--moss)}.reply-actions{display:flex;flex-wrap:wrap;gap:8px}.privacy-note{display:flex;gap:10px;align-items:flex-start;color:var(--muted);font-size:.78rem}.privacy-note b{color:var(--moss)}
.journey-tabs{display:flex;gap:7px;overflow:auto;padding-bottom:8px}.journey-step{position:relative;padding:14px 14px 14px 48px;border:1px solid var(--line);border-radius:12px;margin:9px 0;background:var(--paper);cursor:pointer;color:var(--text);width:100%;text-align:left}.journey-step::before{content:attr(data-step);position:absolute;left:13px;top:13px;width:24px;height:24px;border-radius:50%;display:grid;place-items:center;background:var(--paper-2);color:var(--muted);font:650 .65rem var(--font-mono)}.journey-step.complete::before{content:'✓';background:var(--moss);color:#07110F}.journey-step.current{border-color:var(--blue);box-shadow:0 0 0 3px color-mix(in srgb,var(--blue) 12%,transparent)}.journey-step.current::before{background:var(--blue);color:#0A0C12}.journey-step small{display:block;color:var(--muted);margin-top:3px}.streak-card{background:linear-gradient(140deg,color-mix(in srgb,var(--ochre) 14%,var(--paper)),var(--paper));border-color:color-mix(in srgb,var(--ochre) 45%,var(--line))}.streak-number{font:750 3.4rem/.9 var(--font-display);color:var(--ochre)}.gap-card{border-left:4px solid var(--red)}.score-badge{font:700 1.1rem var(--font-mono);color:var(--moss)}
.learn-mission{position:relative;overflow:hidden;padding:clamp(26px,4vw,48px);border-radius:var(--r-lg);background:linear-gradient(145deg,#121A2E,#263B68 58%,#5046E5);color:#fff;box-shadow:0 24px 60px rgba(27,39,78,.24);margin-bottom:18px}.learn-mission::after{content:'';position:absolute;right:-110px;top:-150px;width:330px;height:330px;border:64px solid rgba(255,255,255,.06);border-radius:50%;pointer-events:none}.learn-mission>*{position:relative;z-index:1}.learn-mission .eyebrow,.learn-mission .mono,.learn-mission .quiet-details summary{color:#D8D6FF}.learn-mission h1{max-width:16ch;margin:10px 0 12px}.learn-mission p{max-width:64ch;color:#E1E6F3}.learn-mission .learning-loop,.learn-mission .learning-step{border-color:rgba(255,255,255,.22)}.learn-mission .learning-step{color:#D8DEEB}.learn-mission .learning-step b{color:#fff}.learn-mission .btn:not(.primary){background:transparent;color:#fff;border-color:rgba(255,255,255,.45)}.learn-mission .btn.primary{background:#fff;color:#25205F;border-color:#fff}.resume-card{display:flex;align-items:center;justify-content:space-between;gap:16px;border-left:5px solid var(--ochre);margin-bottom:18px}.proof-receipt{border-left:5px solid var(--moss);background:linear-gradient(135deg,color-mix(in srgb,var(--moss) 10%,var(--paper)),var(--paper));margin-bottom:18px}.receipt-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:1px;background:var(--line);border:1px solid var(--line);border-radius:10px;overflow:hidden}.receipt-grid div{background:var(--paper);padding:12px}.receipt-grid b{display:block;font-size:.78rem}.receipt-grid span{color:var(--muted);font-size:.8rem}.handoff{display:grid;gap:8px}@media(min-width:700px){.handoff{grid-template-columns:minmax(0,1fr) auto;align-items:end}}.learn-progress{display:grid;gap:14px;margin-bottom:20px}@media(min-width:960px){.learn-progress{grid-template-columns:minmax(0,1.3fr) minmax(320px,.7fr)}}.track-grid{display:grid;gap:10px}.track-row{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:6px 14px;padding:12px 0;border-top:1px solid var(--hair)}.track-row:first-child{border-top:0}.track-row p{grid-column:1/3;margin:0;color:var(--muted);font-size:.82rem}.track-row progress{grid-column:1/3;width:100%;height:8px;border:0;border-radius:99px;overflow:hidden;background:var(--line)}.track-row progress::-webkit-progress-bar{background:var(--line);border-radius:99px}.track-row progress::-webkit-progress-value{background:linear-gradient(90deg,var(--blue),var(--moss));border-radius:99px}.track-row progress::-moz-progress-bar{background:var(--blue);border-radius:99px}.track-row.current{padding-left:12px;border-left:3px solid var(--blue)}.evidence-pipeline{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1px;background:var(--line);border:1px solid var(--line);border-radius:12px;overflow:hidden}.pipeline-step{background:var(--paper);padding:15px}.pipeline-step strong{display:block;font:720 1.65rem/1 var(--font-display);margin-bottom:5px}.pipeline-step span{font-size:.76rem;color:var(--muted)}@media(max-width:699px){.resume-card{align-items:stretch;flex-direction:column}.resume-card .btn{width:100%}}
.compass{display:grid;gap:18px}.compass-hero{position:relative;overflow:hidden;padding:clamp(26px,4vw,54px);border-radius:var(--r-lg);background:linear-gradient(145deg,#171E31,#202B49 62%,#443C84);color:#fff;box-shadow:0 24px 60px rgba(20,28,52,.22)}.compass-hero::after{content:'';position:absolute;width:340px;height:340px;border-radius:50%;right:-150px;top:-180px;border:70px solid rgba(255,255,255,.05)}.compass-hero .eyebrow,.compass-hero .mono{color:#C9C6FF}.compass-hero h1{max-width:16ch;margin:10px 0 14px}.compass-hero p{max-width:62ch;color:#D8DEEB}.compass-focus{font:650 clamp(1.05rem,2vw,1.35rem)/1.45 var(--font-display);padding-left:14px;border-left:3px solid #FFB067}.compass-grid{display:grid;gap:16px}.recommendation{display:grid;grid-template-columns:36px 1fr;gap:12px;padding:15px 0;border-top:1px solid var(--line)}.recommendation:first-of-type{border-top:0}.recommendation-mark{width:32px;height:32px;border-radius:50%;display:grid;place-items:center;background:color-mix(in srgb,var(--blue) 12%,var(--paper));color:var(--blue);font:700 .72rem var(--font-mono)}.recommendation p{margin:3px 0 0;color:var(--muted);font-size:.82rem}.course-grid{display:grid;gap:10px}.course{padding:16px;border-radius:12px;background:var(--paper-2);border-left:4px solid var(--blue)}.course b{display:block;margin:4px 0}.pulse{display:grid;grid-template-columns:repeat(4,1fr);gap:1px;background:var(--line);border:1px solid var(--line);border-radius:14px;overflow:hidden}.pulse div{background:var(--paper);padding:15px}.pulse strong{display:block;font:650 1.7rem/1 var(--font-display);margin-top:5px}.quiet-details{margin-top:2px}.quiet-details summary{cursor:pointer;color:var(--muted);font-size:.82rem}.today-actions{display:flex;flex-wrap:wrap;gap:8px;margin-top:18px}@media (min-width:1000px){.compass-grid{grid-template-columns:minmax(0,1.25fr) minmax(320px,.75fr)}}@media (max-width:700px){.pulse{grid-template-columns:repeat(2,1fr)}.compass-hero{border-radius:18px}.today-actions .btn{flex:1 1 100%}}
.focus-mode .rail{display:none}.focus-mode .shell{display:block}.focus-mode .main{max-width:1100px;margin:auto}.focus-mode .evidence-margin,.focus-mode .syllabus{display:none}.focus-mode .atelier{display:block}.theme-toggle{margin-left:auto}
.toast{position:fixed;right:22px;bottom:22px;background:var(--rail);color:var(--rail-text);border-left:4px solid var(--ochre);padding:11px 16px;font-size:.82rem;display:none;z-index:99;box-shadow:var(--shadow)}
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
      <span class="eyebrow">LifeOS · one place</span>
      <b>Braille · LifeOS</b>
      <span class="mono" id="week-badge"></span>
      <div class="rail-tools"><button class="rail-tool" onclick="findOpen()">Find</button><button class="rail-tool" onclick="toggleFocus()">Focus</button><button class="rail-tool" id="theme-toggle" onclick="toggleTheme()">Use dark</button></div>
    </div>
    __LIFEOS_NAV_HTML__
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
  <div class="phone-tools"><button class="rail-tool" onclick="findOpen()">Find</button><button class="rail-tool" onclick="toggleFocus()">Focus</button><button class="rail-tool" id="theme-toggle2" onclick="toggleTheme()">Use dark</button></div>
  <main class="main" id="view"></main>
</div>
<div class="toast" id="toast" role="status" aria-live="polite"></div>
<script>
const DATA = __LIFEOS_DATA_JSON__;
const WRITE_NONCE = "__LIFEOS_WRITE_NONCE__";
let state = { tab: (location.hash.replace('#','') || 'today'), lane: 'study', status: 'all', projectTrack: 'all', projectStage: 'all', interviewProject: 0, interviewQuestion: 0, sourceQuery: '', soloSource: '', highlightTask: '', selectedSource: 0, selectedCurriculum: 0, practiceIndex: 0, practiceMode: '', revealedAnswer: null, committedResponse: '', practiceStartedAt: Date.now(), examSession: null, examResults: [], sessionReceipt: null, sessionTopic: '', sessionInterrupted: false, checkin: localStorage.getItem('lifeos_checkin_'+isoLocal(new Date())) || '', timerSec: 35*60, plannedMin: 35, timerRunning: false };
if(localStorage.getItem('lifeos_theme') === 'night') document.body.classList.add('night');

function esc(value){
  return String(value ?? '').replace(/[&<>"']/g, ch => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));
}

function toast(msg){
  const el = document.getElementById('toast');
  el.textContent = msg; el.style.display = 'block';
  clearTimeout(window._toastTimer);
  window._toastTimer = setTimeout(()=>{ el.style.display = 'none'; }, 3200);
}

async function apiPost(path, payload){
  try {
    const r = await fetch(path, {method:'POST', headers:{'Content-Type':'application/json','X-LifeOS-Nonce':WRITE_NONCE}, body:JSON.stringify(payload)});
    const d = await r.json();
    if(!r.ok) throw new Error(d.error || 'Request failed');
    if(typeof draftsSent === 'function') draftsSent(payload);
    return d;
  } catch(e) {
    toast(location.protocol === 'file:' ? 'Static export mode (run `lifeos cockpit --serve` to write directly): ' + e.message : 'Not saved: ' + e.message);
    return null;
  }
}

function showTab(tab){
  state.tab = tab;
    render(); window.scrollTo(0, 0);
  const h = document.querySelector('#view h1'); if(h){ h.setAttribute('tabindex', '-1'); h.focus({preventScroll:true}); }
}
function setTab(tab){ location.hash = '#' + tab; showTab(tab); }
window.addEventListener('hashchange', () => { const t = location.hash.replace('#', '') || 'today'; if(t !== state.tab) showTab(t); });

function toggleFocus(){
  document.body.classList.toggle('focus-mode');
  toast(document.body.classList.contains('focus-mode') ? 'Focus mode · the desk is now quiet' : 'Atelier navigation restored');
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
  if(event.key === 'Escape' && document.body.classList.contains('focus-mode')) toggleFocus();
  if((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k'){
    event.preventDefault(); findOpen();
  }
});
(function(){ const w = DATA.week, m = String(w.week || '').match(/W([0-9]+)/), f = d => { const x = new Date(d + 'T12:00:00'); return isNaN(x) ? d : x.toLocaleDateString('en-GB', {day:'numeric', month:'short'}); }; document.getElementById('week-badge').textContent = (m ? 'W' + m[1] + ' · ' : '') + f(w.from) + ' – ' + f(w.to); })();
document.getElementById('nav-tasks-count').textContent = DATA.tasks.length;
document.getElementById('nav-runs-count').textContent = DATA.runs.total_matching;
document.getElementById('nav-source-count').textContent = DATA.study_engine.source_count;
document.getElementById('nav-recall-count').textContent = DATA.study_engine.due_count;
document.getElementById('nav-exam-count').textContent = DATA.study_engine.exams.length;
document.getElementById('nav-mastery').textContent = DATA.learning.mastery_pct + '%';
document.getElementById('nav-project-count').textContent = (DATA.project_chamber.projects || []).length;
syncThemeButton();

function studySessionKey(){ return 'lifeos_study_session_v1'; }
function studySessionStore(){ try{return typeof sessionStorage === 'undefined' ? null : sessionStorage;}catch(_e){return null;} }
function saveStudySession(endsAt=0){
  const store=studySessionStore(); if(!store) return;
  const topic=document.getElementById('session-topic'); if(topic) state.sessionTopic=topic.value;
  try{store.setItem(studySessionKey(),JSON.stringify({plannedMin:state.plannedMin,timerSec:state.timerSec,running:state.timerRunning,endsAt,topic:state.sessionTopic||''}));}catch(_e){}
}
function clearStudySession(){ const store=studySessionStore(); if(store){try{store.removeItem(studySessionKey());}catch(_e){}} }
function restoreStudySession(){
  const store=studySessionStore(); if(!store) return;
  try{
    const saved=JSON.parse(store.getItem(studySessionKey())||'null'); if(!saved) return;
    const planned=Number(saved.plannedMin), limit=planned*60; if(!Number.isFinite(planned)||planned<1||planned>240) return;
    let remaining=Number(saved.timerSec); if(saved.running&&Number(saved.endsAt)>0) remaining=Math.ceil((Number(saved.endsAt)-Date.now())/1000);
    if(!Number.isFinite(remaining)||remaining<0||remaining>limit) return;
    state.plannedMin=planned; state.timerSec=remaining; state.timerRunning=false; state.sessionInterrupted=Boolean(saved.running)||remaining<limit; state.sessionTopic=String(saved.topic||'').slice(0,160);
  }catch(_e){}
}

function careerMission(){
  const direction=DATA.career_direction||{}, tracks=direction.tracks||[];
  const weakest=tracks.find(t=>t.title===direction.weakest_track)||tracks.slice().sort((a,b)=>(Number(a.evidence_pct)||0)-(Number(b.evidence_pct)||0))[0];
  if(!weakest) return {exists:false,track:'',skill:'',proof:''};
  return {exists:true,track:weakest.title||'Career foundation',skill:weakest.next_skill||'Evidence',proof:weakest.next_proof||'Produce one small proof without AI help'};
}
function missionMinutes(){return state.checkin==='low-energy'?10:25;}
function startCareerMission(){
  const mission=careerMission(), minutes=missionMinutes(); state.sessionReceipt=null; state.sessionInterrupted=false; state.plannedMin=minutes;
  if(!state.timerRunning) state.timerSec=minutes*60; state.sessionTopic=mission.skill; render(); saveStudySession();
  const proof=document.getElementById('session-proof'); if(proof&&mission.exists&&!proof.value){proof.value=mission.proof;draftSave(proof);} if(proof){proof.focus();proof.scrollIntoView({behavior:'smooth',block:'center'});}
}

function renderLearning(){
  const l=DATA.learning, s=DATA.study_engine, direction=DATA.career_direction||{tracks:[]}, mission=careerMission();
  const focus=(l.focus_tasks||[]).map((t,i)=>`<li><span><b>${i+1}. ${esc(t.goal)}</b><br><span class="mono">${esc(t.id)}${t.due?' · due '+esc(t.due):''}</span></span><span class="pill copper">${esc(t.status)}</span></li>`).join('')||'<li><span>No open study task. Choose one source and define a proof.</span></li>';
  const mins=String(Math.floor(state.timerSec/60)).padStart(2,'0'), secs=String(state.timerSec%60).padStart(2,'0');
  const verified=(s.trust_counts.verified||0)+(s.trust_counts.trusted||0), streak=s.streak||{current:0,longest:0,active_days_7:0,nudge:'Complete one recall today.'};
  const weather=verified>=10&&s.due_count<=8?'Clear for a timed mock':verified?'Building — verify more coverage':'No trusted questions yet';
  const tracks=(direction.tracks||[]).map(t=>{const pct=Math.min(100,Math.max(0,Number(t.evidence_pct)||0));return `<div class="track-row${t.title===direction.weakest_track?' current':''}"><b>${esc(t.title)}</b><span class="mono">${pct}% evidence</span><progress value="${pct}" max="100" aria-label="${esc(t.title)} evidence ${pct}%"></progress><p>Next: <b>${esc(t.next_skill||'Choose a skill')}</b> · ${esc(t.next_proof||'Define one checkable proof')}</p></div>`;}).join('')||'<p class="mono">Add AI, Data and ML career tracks in cockpit.json to compare evidence coverage.</p>';
  const topicOptions=[mission.exists?mission.skill:'',...(l.focus_tasks||[]).map(t=>t.goal),'Independent recall practice'].filter((v,i,a)=>v&&a.indexOf(v)===i).map(v=>`<option value="${esc(v)}" ${v===state.sessionTopic?'selected':''}>${esc(v)}</option>`).join('');
  const receipt=state.sessionReceipt?`<section class="card proof-receipt" role="status" aria-live="polite"><span class="eyebrow">Proof receipt · recorded in your LifeOS log</span><h2>${esc(state.sessionReceipt.proof)}</h2><div class="receipt-grid"><div><b>Focused time</b><span>${esc(state.sessionReceipt.minutes)} minutes</span></div><div><b>Career track</b><span>${esc(state.sessionReceipt.track)}</span></div><div><b>Skill</b><span>${esc(state.sessionReceipt.skill)}</span></div><div><b>Learning block</b><span>${esc(state.sessionReceipt.topic)}</span></div></div>${state.sessionReceipt.next_move?`<p><b>Next move queued:</b> ${esc(state.sessionReceipt.next_move)}</p>`:`<div class="handoff"><label><span class="mono">Tomorrow’s first move</span><input id="receipt-next" class="input" placeholder="Small enough to start without planning"></label><button class="btn primary" onclick="queueTomorrowMove()">Queue next move</button></div>`}</section>`:'';
  const interrupted=state.sessionInterrupted&&state.timerSec>0?`<section class="card resume-card"><div><span class="eyebrow">Interrupted block saved</span><h2>Resume your ${esc(state.plannedMin)}-minute block.</h2><p class="mono">${mins}:${secs} remaining · ${esc(state.sessionTopic||'learning block')}</p></div><button class="btn primary" onclick="toggleTimer()">Resume</button></section>`:'';
  const minutes=missionMinutes();
  return `${receipt}${interrupted}<section class="learn-mission" aria-labelledby="learning-mission-title"><div class="eyebrow">Today’s career mission · one proof, not another course</div><h1 id="learning-mission-title">${mission.exists?esc(mission.proof):'Choose your next proof'}</h1><p>${mission.exists?`<b>${esc(mission.track)}</b> needs stronger evidence in <b>${esc(mission.skill)}</b>. Finish something you can show, test or explain without help.`:'Connect your AI, Data and ML tracks to the knowledge map, then choose the smallest proof you can finish today.'}</p><div class="today-actions">${mission.exists?`<button class="btn primary" onclick="startCareerMission()">${minutes===10?'Start 10-minute gentle proof':'Start 25-minute proof sprint'}</button>`:''}<button class="btn" onclick="setTab('mastery')">Open the knowledge map</button><button class="btn" onclick="setTab('practice')">Recall what is due · ${s.due_count}</button></div><details class="quiet-details"><summary>Capture → Learn → Recall → Exam → Reflect</summary><div class="learning-loop"><div class="learning-step"><b>01 · CAPTURE</b>Keep the source and its origin</div><div class="learning-step"><b>02 · LEARN</b>Read for one clear outcome</div><div class="learning-step"><b>03 · RECALL</b>Commit before revealing</div><div class="learning-step"><b>04 · EXAM</b>Reproduce under constraints</div><div class="learning-step"><b>05 · REFLECT</b>Name the misconception</div></div></details></section>
  <div class="learn-progress"><section class="card"><span class="eyebrow">AI · Data · ML evidence coverage</span><h2>Grow the weakest track on purpose.</h2><div class="track-grid">${tracks}</div><p class="mono">Progress means demonstrated skill against your target—not videos watched or notes collected.</p></section><section class="card"><span class="eyebrow">Learning pipeline</span><h2>Turn material into memory.</h2><div class="evidence-pipeline"><div class="pipeline-step"><strong>${s.source_count||0}</strong><span>Sources</span></div><div class="pipeline-step"><strong>${verified}</strong><span>Verified</span></div><div class="pipeline-step"><strong>${s.attempt_count||0}</strong><span>Attempts</span></div><div class="pipeline-step"><strong>${s.due_count||0}</strong><span>Due now</span></div></div><p class="mono">Capture less. Verify the source. Retrieve more than you reread.</p></section></div>
  <div class="atelier"><aside class="syllabus" aria-label="Queue and sources"><span class="eyebrow">Today’s choices</span><ul class="list">${focus}</ul><button class="book-spine" onclick="setTab('practice')"><b>Retrieve what is due</b><br><span class="mono">${s.due_count} question${s.due_count===1?'':'s'}</span></button><button class="book-spine" onclick="setTab('study')"><b>Open the library</b><br><span class="mono">${s.source_count} grounded sources</span></button><button class="book-spine" onclick="recoveryMode()"><b>Recovery mode</b><br><span class="mono">10 quiet minutes · no debt</span></button></aside>
  <section class="work-surface desk-paper focus-card"><span class="eyebrow">Focus contract · AI stays closed until the attempt ends</span><div class="session-clock" id="session-clock">${mins}:${secs}</div><h2>What will exist when this block ends?</h2><select id="session-topic" class="input">${topicOptions}</select><input id="session-proof" class="input" maxlength="160" placeholder="One proof: query, code or explanation"><div class="chips">${[10,25,35,45].map(n=>`<button class="chip ${state.plannedMin===n?'on':''}" onclick="setSessionLength(${n})">${n} min</button>`).join('')}</div><div class="chips"><button class="btn primary" id="timer-toggle" onclick="toggleTimer()">${state.timerRunning?'Pause':'Begin the contract'}</button><button class="btn" onclick="finishStudySession()">Finish with proof</button><button class="btn" onclick="toggleFocus()">Quiet the room</button></div></section>
  <aside class="evidence-margin" aria-label="Evidence notes"><span class="eyebrow">Evidence margin</span><div class="margin-note"><b>Exam weather</b>${esc(weather)}</div><div class="margin-note"><b>Question trust</b>${verified} verified · ${s.trust_counts.grounded||0} waiting for review</div><div class="margin-note"><b>Learning rhythm</b>${l.study_hours} h study · ${l.german_hours} h language this week</div><div class="margin-note"><b>Proof shelf</b>${l.mastery_pct}% re-proved after the reset</div><div class="margin-note"><b>Study streak</b>${streak.current} day${streak.current===1?'':'s'} · best ${streak.longest}</div><p class="mono">Ctrl+K finds any page, source or task. Escape leaves focus mode.</p></aside></div>
  <div class="grid c3" style="margin-top:22px"><section class="card streak-card"><span class="eyebrow">Evidence streak</span><div class="streak-number">${streak.current}</div><h3>${streak.active_days_7}/7 active days this week</h3><p>${esc(streak.nudge)}</p><button class="btn" onclick="setTab('practice')">Protect the chain</button></section><section class="card soft"><span class="eyebrow">Quick evidence log</span><select id="q-area" class="input">${areaOptions()}</select><input id="q-hours" class="input" type="number" step="0.25" placeholder="Focused hours"><input id="q-note" class="input" placeholder="What can you now reproduce without help?"><button class="btn primary" onclick="submitHours()">Place proof on the shelf</button></section><section class="card"><span class="eyebrow">A useful ending</span><ul class="list"><li><span>Retrieve before rereading</span><span class="pill mint">Memory</span></li><li><span>Check against an exact source</span><span class="pill steel">Truth</span></li><li><span>Name the error, not your mood</span><span class="pill clay">Reflect</span></li><li><span>Choose the next smallest proof</span><span class="pill copper">Return</span></li></ul></section></div>`;
}

function renderPractice(){
  const s = DATA.study_engine;
  const due = s.due || [];
  const q = due[Math.min(state.practiceIndex, Math.max(0,due.length-1))];
  const pv = practiceView(s, state.practiceMode);
  if(pv.mode === 'verify') return practiceSwitch(pv) + verifyDesk(s, pv);
  if(!q){
    return `${practiceSwitch(pv)}<section class="hero"><div class="eyebrow">Recall Studio · commitment before feedback</div><h1>Your memory desk is clear.</h1><p>No verified question is due.${pv.verify ? ` ${pv.verify} grounded draft${pv.verify===1?'':'s'} wait to be checked.` : ' Open a source and create a bank.'}</p>${pv.verify ? `<button class="btn primary" onclick="setPracticeMode('verify')">Verify ${pv.verify} draft${pv.verify===1?'':'s'}</button>` : ''}</section>`;
  }
  const evaluation = state.revealedAnswer?.evaluation;
  const feedback = state.revealedAnswer ? `<div class="answer-sheet"><span class="eyebrow">Corrective feedback</span>${evaluation?.graded?`<div class="score-badge">${Math.round((evaluation.score||0)*100)}% rubric coverage</div>${(evaluation.missing_concepts||[]).length?`<p><b>Repair these ideas:</b> ${(evaluation.missing_concepts||[]).map(esc).join(' · ')}</p>`:'<p>All explicit key points were present.</p>'}`:''}<p>${esc(state.revealedAnswer.answer)}</p><span class="mono">${esc(state.revealedAnswer.citation)}</span></div>${state.revealedAnswer.recorded?`<button class="btn primary" onclick="state.revealedAnswer=null;state.committedResponse='';state.practiceIndex=0;refreshState()">Continue to the next due item</button>`:`<div class="chips"><button class="chip" onclick="ratePractice('again')">Again · missed</button><button class="chip" onclick="ratePractice('hard')">Hard · partial</button><button class="chip" onclick="ratePractice('good')">Good · correct</button><button class="chip" onclick="ratePractice('easy')">Easy · fluent</button></div>`}` : `<button class="btn primary" onclick="revealPractice(${esc(JSON.stringify(q.id))})">Commit answer & reveal source</button>`;
  return `
    ${practiceSwitch(pv)}<section class="hero"><div class="eyebrow">Recall Studio · ${state.practiceIndex+1} of ${due.length}</div><h1>Answer before you look.</h1><p class="mono">Source and answer remain sealed until you commit. “Good” means substantially correct without notes.</p></section>
    <div class="atelier">
      <aside class="syllabus" aria-label="Queue and sources"><span class="eyebrow">Due queue</span>${due.map((x,i)=>`<button class="book-spine ${i===state.practiceIndex?'on':''}" onclick="selectPractice(${i})"><b>${esc(x.prompt)}</b><br><span class="mono">${esc(x.trust)} · ${esc(x.due)}</span></button>`).join('')}</aside>
      <section class="desk-paper work-surface"><span class="eyebrow">Closed source · ${esc(q.type)} · difficulty ${Number(q.difficulty)||2}</span><div class="review-prompt">${esc(q.prompt)}</div><textarea id="recall-draft" class="input" rows="8" ${state.revealedAnswer?'disabled':''} placeholder="Commit your explanation, code outline or derivation here before revealing...">${esc(state.committedResponse)}</textarea>${feedback}</section>
      <aside class="evidence-margin" aria-label="Evidence notes"><div class="margin-note"><b>Source seal</b>${esc(q.source_path)}</div><div class="margin-note"><b>Trust</b>${esc(q.trust)} · SHA ${esc((q.source_sha256||'').slice(0,10))}</div><div class="margin-note"><b>Last result</b>${esc(q.last_rating || 'first retrieval')}</div><p class="mono">Answers are fetched only from the nonce-protected localhost server. Static exports never contain them.</p></aside>
    </div>`;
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
function scoreCard(){ const c = DATA.scorecard; if(!c) return ''; const todo = c.items.find(i => !i.done); const pct = c.total ? Math.round(c.done * 100 / c.total) : 0; const tier = {none:'Not started. A minimum day is a check-in plus one answer.', minimum:'Minimum day done. That counts.', solid:'Solid day. Anything more is a bonus.', strong:'Strong day. Close the laptop proud.'}[c.tier || 'none']; return `<section class="card"><span class="eyebrow">Today’s scorecard · ${c.done}/${c.total}</span><div class="bar mint"><b style="width:${pct}%"></b></div><p class="q" style="margin:4px 0 0"><b>${tier}</b>${todo && c.tier !== 'strong' ? ' Next: ' + esc(todo.label) + '.' : ''}</p><ul class="list">${c.items.map(i => `<li><span>${i.done ? '✓' : '○'} ${esc(i.label)}</span><span class="mono">${esc(i.detail)}</span></li>`).join('')}</ul><p class="empty">Misses never carry over. Tomorrow starts clean.</p></section>`; }
function rescueCard(){ const due = (DATA.study_engine || {}).due_count || 0; const c = DATA.scorecard || {}; if(c.tier && c.tier !== 'none') return ''; const go = due ? "setTab('practice')" : "document.getElementById('h-sleep').focus()"; return `<section class="card rescue"><span class="eyebrow">10-minute rescue</span><h2>${due ? 'Answer the next due question without notes.' : 'Log tonight’s check-in.'}</h2><p>${due ? 'One question, then stop if you must. That already makes it a day that counts.' : 'Sleep and energy take ten seconds and keep today’s record honest.'}</p><div><button class="btn primary" onclick="${go}">Start the 10-minute rescue</button></div></section>`; }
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
function renderToday(){
  const shape = todayShape(state.checkin);
  const w = DATA.week, pf = DATA.profile || {}, h = w.health || {}, life = DATA.life || {};
  const active = (DATA.tasks || []).filter(t => !['done','archived'].includes(t.status));
  const hour = new Date().getHours();
  const greeting = hour < 5 ? 'Late night' : hour < 12 ? 'Good morning' : hour < 18 ? 'Good afternoon' : 'Good evening';
  const recommendations = [];
  if(DATA.study_engine.due_count) recommendations.push({title:`Retrieve ${DATA.study_engine.due_count} due question${DATA.study_engine.due_count===1?'':'s'}`, detail:'Begin with memory, before rereading.', tab:'practice'});
  if((DATA.now.top3 || []).length) recommendations.push({title:'Move the first weekly priority', detail:DATA.now.top3[0], tab:'projects'});
  else if(active.length) recommendations.push({title:'Advance the next open outcome', detail:active[0].goal, tab:'projects'});
  if(h.sleep_avg && h.sleep_avg < 7) recommendations.push({title:'Protect tonight’s recovery', detail:`Sleep is averaging ${h.sleep_avg} h. Choose a finish time before adding more work.`, tab:'life'});
  else recommendations.push({title:'Protect the physical base', detail:`Gym ${h.gym_days || 0} day${h.gym_days===1?'':'s'} this week · energy ${h.energy_avg || 'not logged'}/5.`, tab:'life'});
  if(recommendations.length < 3) recommendations.push({title:'Create one visible proof', detail:'Log the smallest result that makes today real.', tab:'today'});
  const recs = recommendations.slice(0, shape.moves).map((r,i) => `<div class="recommendation"><span class="recommendation-mark">0${i+1}</span><div><b>${esc(r.title)}</b><p>${esc(r.detail)}</p><button class="chip" onclick="setTab('${r.tab}')">Start</button></div></div>`).join('');
  const wk = weekStrip(), slot = currentSlot(), ck = Object.assign({gym:null, energy:null}, state.ck||{});
  const dayName = ['Sun','Mon','Tue','Wed','Thu','Fri','Sat'][new Date().getDay()], gymToday = (life.gym||{})[dayName];
  const todayIso = isoLocal(new Date()), classToday = (life.classes||[]).filter(c => c.date === todayIso).map(c => c.what), nextClass = (life.classes||[]).find(c => c.date > todayIso), nowHm = new Date().toTimeString().slice(0,5), plan = (life.schedule||[]).filter(x => x.time >= nowHm).slice(0,4);
  const classHtml = classToday.length ? `<div class="slot next"><span class="t">Class</span><span>${esc(classToday.join(' · '))}</span></div>` : (nextClass ? `<p class="empty">No class today. Next: ${esc(nextClass.date)} ${esc(nextClass.what)}</p>` : ''), planHtml0 = plan.length ? plan.map((x,i) => `<div class="slot ${i===0?'next':''}"><span class="t">${esc(x.time)}</span><span>${esc(x.what)}</span></div>`).join('') : `<p class="empty">${(life.schedule||[]).length ? 'Nothing else planned today. Rest counts.' : 'Add your day to life/week.md, one line per time, e.g. “- 05:00 Wake, water, gym bag”.'}</p>`;
  const planHtml = classHtml + planHtml0;
  const dls = (DATA.now.deadlines || []).map(x => `<li><span>${esc(x)}</span><span class="pill clay">Deadline</span></li>`).join('');
  const courses = (pf.courses || []).map(course => `<div class="course"><span class="mono">${esc(course.code)}</span><b>${esc(course.title)}</b>${course.focus ? `<span class="mono">Current focus · ${esc(course.focus)}</span>` : ''}</div>`).join('');
  const direction = (pf.targets || []).slice(0,3).map(t => `<li><span><b>${esc(t.title)}</b><br><span class="mono">${esc(t.when)}${t.detail ? ' · '+esc(t.detail) : ''}</span></span></li>`).join('');
  return `
    <div class="compass">
      <section class="compass-hero"><div class="eyebrow">Daily Compass · ${new Date().toLocaleDateString(undefined,{weekday:'long',month:'long',day:'numeric'})}</div><h1>${greeting}${pf.owner ? ', ' + esc(pf.owner) : ''}.</h1><div class="lead">${esc(pf.focus || 'Write your why in one sentence: set "focus" in cockpit.json.')}</div>${shape.gentle ? '<p class="mono">Gentle day · one move, one check-in. Tap “I’m ready” to bring the full day back.</p>' : ''}<div class="today-actions"><button class="btn ${state.checkin==='100%'?'primary':''}" onclick="saveCheckin('100%')">I’m ready</button><button class="btn ${state.checkin==='low-energy'?'primary':''}" onclick="saveCheckin('low-energy')">Keep today gentle</button><button class="btn" onclick="setTab('learning')">Start a focus block</button></div></section>
      ${rescueCard()}
      ${shape.week ? `<section class="card"><span class="eyebrow">Your week</span>${wk.html}${dayPanel()}</section>` : ''}
      <div class="today-grid">
        <section class="card"><span class="eyebrow">Recommended next moves</span><h2>${shape.gentle ? 'One move is enough today.' : 'Three useful moves. Not twenty obligations.'}</h2>${recs}</section>
        <div class="grid">
          <section class="card"><span class="eyebrow">Right now${slot ? ' · ' + String(slot.hour).padStart(2,'0') + ':00' : ''}</span>${slot ? `<div class="q">${esc(slot.question)}</div><input id="p-answer" class="input" maxlength="200" placeholder="A few words is enough. Dictation works (Win+H)." onkeydown="if(event.key==='Enter')submitPulse()"><button class="btn primary" onclick="submitPulse()">Save answer</button>` : '<p class="empty">The hourly questions run 07:00 to 22:00. Outside that window, sleep is the job.</p>'}</section>
          <section class="card"><span class="eyebrow">Today</span>${gymToday ? `<div class="gymday">${esc(gymToday)}</div>` : ''}${planHtml}</section>
        </div>
      </div>
      ${shape.score ? scoreCard() : ''}
      <section class="card"><span class="eyebrow">Evening check-in</span><h3>Ten seconds. This is the one that counts.</h3><div class="grid c2"><input id="h-sleep" class="input" type="number" step="0.5" min="0" max="14" placeholder="Sleep last night (hours)"><input id="h-note" class="input" maxlength="200" placeholder="One line: what did you prove today?"></div><div class="row"><span class="mono" style="align-self:center">Moved today</span><button class="tap ${ck.gym==='yes'?'on':''}" data-ck="gym" data-v="yes" onclick="setCk('gym','yes')">Yes</button><button class="tap ${ck.gym==='no'?'on':''}" data-ck="gym" data-v="no" onclick="setCk('gym','no')">No</button><span class="mono" style="align-self:center;margin-left:12px">Energy</span>${[1,2,3,4,5].map(n => `<button class="tap ${ck.energy===n?'on':''}" data-ck="energy" data-v="${n}" onclick="setCk('energy',${n})">${n}</button>`).join('')}</div><button class="btn primary" onclick="submitCheckin()">Save evening check-in</button></section>
      ${shape.extras ? `<details class="card quiet-details"><summary>Courses, direction, focus hours, deadlines</summary><div class="grid c2"><div><span class="eyebrow">Direction${pf.horizon ? ' · ' + esc(pf.horizon) : ''}</span><ul class="list">${direction || '<li><span>Add targets to cockpit.json.</span></li>'}</ul></div><div><span class="eyebrow">Courses</span><div class="course-grid">${courses || '<p class="mono">Add courses to cockpit.json.</p>'}</div></div></div><div class="grid c2"><div><span class="eyebrow">Focus hours</span><select id="q-area" class="input">${areaOptions()}</select><input id="q-hours" class="input" type="number" step="0.5" placeholder="Focused hours"><input id="q-note" class="input" placeholder="What changed because you showed up?"><button class="btn" onclick="submitHours()">Log hours</button></div><div><span class="eyebrow">External deadlines</span><ul class="list">${dls || '<li><span>No external deadline recorded.</span></li>'}</ul></div></div></details>` : ''}
    </div>
  `;
}
function renderTasks(){
  const lanes = ['all','personal','study','lab','work'];
  const statuses = ['all','doing','inbox','done'];
  const filtered = DATA.tasks.filter(t => (state.lane==='all' || t.lane===state.lane) && (state.status==='all' || t.status===state.status));
  const cards = filtered.map(t => {
    const pillColor = t.status==='done'?'mint':(t.status==='doing'?'copper':'steel');
    const checks = (t.checklist||[]).map(c => `<li style="justify-content:flex-start"><input type="checkbox" ${c.done?'checked':''} disabled> <span style="${c.done?'text-decoration:line-through;color:var(--dim)':''}">${esc(c.text)}</span></li>`).join('');
    return `
      <div class="card${state.highlightTask===t.id?' hl':''}" id="task-${esc(t.id)}">
        <div style="display:flex;justify-content:space-between;gap:8px;align-items:center">
          <span class="mono">${esc(t.id)}</span>
          <div style="display:flex;gap:6px">
            <span class="pill">${esc(t.lane)}</span>
            <span class="pill">${esc(t.level)}</span>
            <span class="pill ${pillColor}">${esc(t.status)}</span>
          </div>
        </div>
        <h3>${esc(t.goal)}</h3>
        ${t.done_when ? `<div class="notice"><b>Done when:</b> ${esc(t.done_when)}</div>` : ''}
        <div class="mono">Route: ${esc(t.route || 'Claude -> Codex')} ${t.due ? ' · Due: '+esc(t.due) : ''} · Results: ${Number(t.results_count)||0}</div>
        ${checks ? `<ul class="list">${checks}</ul>` : ''}
      </div>
    `;
  }).join('');
  return `
    <section class="hero">
      <div class="eyebrow">Hand-off Bus · tasks/T-YYMMDD-name.md</div>
      <h1>Study & Project Plan (${filtered.length})</h1>
      <p class="mono">Study is the default lane. Personal projects remain available without taking over the learning space.</p>
      <div class="chips">
        ${lanes.map(l => `<button class="chip ${state.lane===l?'on':''}" onclick="state.lane='${l}';render()">Lane: ${l}</button>`).join('')}
      </div>
      <div class="chips">
        ${statuses.map(s => `<button class="chip ${state.status===s?'on':''}" onclick="state.status='${s}';render()">Status: ${s}</button>`).join('')}
      </div>
    </section>
    <div class="card" style="margin-bottom:16px">
      <span class="eyebrow">Create Standardized Hand-Off File</span>
      <div class="grid c3">
        <input id="t-sentence" class="input" placeholder="One-sentence task goal...">
        <select id="t-level" class="input"><option value="L2">L2 (branch / PR)</option><option value="L1">L1 (organize)</option><option value="L3">L3 (needs my explicit yes)</option></select>
        <button class="btn primary" onclick="submitNewTask()">+ Create Task File</button>
      </div>
    </div>
    <div class="grid c2">${cards || '<div class="card">No matching tasks.</div>'}</div>
  `;
}

function renderStudy(){
  const s = DATA.study_engine;
  const sources = s.sources || [];
  const curricula = s.curricula || [];
  const curriculum = curricula[state.selectedCurriculum] || curricula[0];
  const candidate = sources[state.selectedSource];
  const solo = state.soloSource ? sources.find(source=>source.path===state.soloSource) : null;
  const selected = solo || ((candidate && curriculum?.steps?.some(step=>step.source_path===candidate.path)) ? candidate : sources.find(source=>source.path===curriculum?.steps?.[0]?.source_path) || sources[0]);
  const bank = selected ? (s.banks||[]).find(b=>b.source && b.source.path===selected.path) : null;
  const steps = (curriculum?.steps || []).map((step,index)=>`<button class="journey-step ${esc(step.status)}" data-step="${String(index+1).padStart(2,'0')}" onclick="openJourneyStep(${esc(JSON.stringify(step.source_path))})"><b>${esc(step.title)}</b><small>${(step.outcomes||[]).map(esc).join(' · ')}</small></button>`).join('');
  return `
    <section class="hero">
      <div class="eyebrow">Learning Journey · lesson → attempt → feedback → gap repair → exam</div>
      <h1>See where you came from and what comes next.</h1>
      <p>Choose a path, study the current lesson, generate grounded questions and prove recall. Progress moves only when an evidence-bearing attempt succeeds.</p>
      <div class="journey-tabs">${curricula.map((row,index)=>`<button class="chip ${index===state.selectedCurriculum?'on':''}" onclick="selectCurriculum(${index})">${esc(row.title)} · ${row.progress_pct}%</button>`).join('')}</div>
    </section>
    <div class="atelier">
      <aside class="syllabus" aria-label="Queue and sources">
        <span class="eyebrow">${esc(curriculum?.skill || 'Study path')}</span>
        <div class="bar" style="margin:10px 0"><b style="width:${Number(curriculum?.progress_pct)||0}%"></b></div>
        <span class="mono">${Number(curriculum?.completed_steps)||0} / ${curriculum?.steps?.length||0} lessons proved</span>
        <div style="margin-top:12px">${steps||'<p class="mono">Add a curriculum manifest to begin.</p>'}</div>
        <button class="btn" onclick="refreshCurriculum(${esc(JSON.stringify(curriculum?.id||''))})">Generate missing questions</button>
      </aside>
      <section class="work-surface desk-paper">
        ${selected ? `<span class="eyebrow">${esc(selected.subject)} · source SHA ${esc(selected.sha256.slice(0,10))}</span><h2>${esc(selected.title)}</h2><div class="note-body md">${mdSafe(selected.content || selected.excerpt)}</div>` : '<h2>The desk is waiting.</h2><p>Paste a note in the capture margin, or add Markdown under learning/sources.</p>'}
      </section>
      <aside class="evidence-margin" aria-label="Evidence notes">
        <span class="eyebrow">Lesson evidence</span>
        ${selected ? `<div class="margin-note"><b>Path</b>${esc(selected.path)}</div><div class="margin-note"><b>Outline</b>${(selected.headings||[]).slice(0,8).map(h=>esc(h)).join('<br>') || 'No headings found'}</div><div class="margin-note"><b>Question bank</b>${bank ? bank.question_count+' questions · '+(bank.counts.verified||0)+' verified' : 'Not created yet'}</div><button class="btn primary" onclick="createQuestionBank(${esc(JSON.stringify(selected.path))})">${bank?'Regenerate grounded bank':'Create grounded questions'}</button>` : ''}
        <hr style="border:0;border-top:1px solid var(--line);margin:18px 0">
        <span class="eyebrow">Capture a note</span>
        <input id="note-title" class="input" placeholder="Title">
        <input id="note-subject" class="input" placeholder="Subject, e.g. Cloud Computing">
        <input id="note-url" class="input" placeholder="Optional source URL">
        <textarea id="note-content" class="input" rows="8" placeholder="Paste trusted notes here. Markdown headings become grounded recall prompts."></textarea>
        <button class="btn" onclick="saveStudyNote()">Save to the local library</button>
      </aside>
    </div>
  `;
}

function renderExam(){
  const s = DATA.study_engine;
  const verified = (s.trust_counts.verified||0) + (s.trust_counts.trusted||0);
  const subjects = [...new Set((s.sources||[]).map(x=>x.subject).filter(Boolean))];
  const exams = (s.exams||[]).map(e=>`<li><span><b>${esc(e.title)}</b><br><span class="mono">${esc(e.path)}</span></span><button class="chip" onclick="copyText(${esc(JSON.stringify(e.path))})">Copy path</button></li>`).join('');
  if(state.examSession){
    const session=state.examSession, q=session.questions[session.index];
    if(!q){
      const graded=state.examResults.filter(x=>x.evaluation?.graded), score=graded.length?Math.round(100*graded.reduce((sum,x)=>sum+(x.evaluation.score||0),0)/graded.length):0;
      return `<section class="hero"><div class="eyebrow">Quick test complete</div><h1>${score}% rubric coverage</h1><p>${graded.length} answers scored and added to your gap model. Weak concepts now return to Recall Studio and the source journey.</p></section><div class="grid c2"><section class="card"><h2>Result</h2><div class="streak-number">${score}%</div><p>${state.examResults.filter(x=>(x.evaluation?.score||0)<.7).length} answer(s) need repair.</p></section><section class="card gap-card"><h2>Next move</h2><p>Open Recall Studio for spaced repair, or revisit the cited lesson before trying a new test.</p><button class="btn primary" onclick="state.examSession=null;state.examResults=[];setTab('practice')">Open gap clinic</button></section></div>`;
    }
    return `<section class="hero"><div class="eyebrow">Interactive test · ${session.index+1} of ${session.questions.length}</div><h1>Commit before feedback.</h1><p>The answer stays sealed until submission. Each rubric-scored answer updates your gap and streak evidence.</p></section><section class="desk-paper" style="max-width:900px;margin:auto"><div class="bar"><b style="width:${Math.round(100*session.index/session.questions.length)}%"></b></div><div class="review-prompt" style="margin:30px 0">${esc(q.prompt)}</div><textarea id="exam-answer" class="input" rows="10" placeholder="Write the complete answer from memory..."></textarea><button class="btn primary" onclick="submitExamAnswer()">Lock answer and grade</button></section>`;
  }
  return `
    <section class="hero"><div class="eyebrow">Exam Forge · blueprint before questions · separate sealed key</div><h1>Practise the exam you will actually face.</h1><p>Only human-verified, source-grounded questions can enter a mock. The printable paper contains no answers; its key is written separately under learning/exam-keys.</p></section>
    <div class="trust-pipeline"><div class="trust-step"><strong>Draft · ${s.trust_counts.draft||0}</strong>Not eligible</div><div class="trust-step"><strong>Grounded · ${s.trust_counts.grounded||0}</strong>Exact source span</div><div class="trust-step"><strong>Verified · ${s.trust_counts.verified||0}</strong>Human checked</div><div class="trust-step"><strong>Trusted · ${s.trust_counts.trusted||0}</strong>Clean practice history</div></div>
    <div class="atelier">
      <aside class="syllabus" aria-label="Queue and sources"><span class="eyebrow">Blueprint coverage</span>${subjects.map(subject=>`<div class="margin-note"><b>${esc(subject)}</b>${(s.sources||[]).filter(x=>x.subject===subject).length} source(s)</div>`).join('')||'<p class="mono">Capture sources first.</p>'}</aside>
      <section class="desk-paper work-surface"><span class="eyebrow">Test now or freeze a paper</span><h2>Exam Blueprint</h2><label class="mono">Name</label><input id="exam-title" class="input" value="Practice Exam"><label class="mono">Subject or module</label><select id="exam-subject" class="input"><option value="">Mixed verified questions</option>${subjects.map(x=>`<option value="${esc(x)}">${esc(x)}</option>`).join('')}</select><div class="grid c2"><div><label class="mono">Questions</label><input id="exam-count" class="input" type="number" min="1" max="50" value="10"></div><div><label class="mono">Minutes</label><input id="exam-minutes" class="input" type="number" min="5" max="240" value="60"></div></div><div class="exam-seal">${verified} verified questions currently available. The engine refuses an exam larger than verified coverage.</div><div class="chips"><button class="btn primary" onclick="startQuickExam()">Start interactive test</button><button class="btn" onclick="forgeExam()">Create printable paper & key</button></div></section>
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
  state.timerRunning = false;
  setTab(DATA.study_engine.due_count ? 'practice' : 'learning');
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
  const firstPath = curriculum?.steps?.[0]?.source_path;
  const sourceIndex = (DATA.study_engine.sources || []).findIndex(source=>source.path===firstPath);
  state.selectedSource = Math.max(0, sourceIndex);
  render();
}

function openJourneyStep(sourcePath){
  const sourceIndex = (DATA.study_engine.sources || []).findIndex(source=>source.path===sourcePath);
  if(sourceIndex >= 0){ state.selectedSource=sourceIndex; state.soloSource=''; render(); }
}

async function refreshCurriculum(curriculum){
  const result = await apiPost('/api/study/refresh', {curriculum});
  if(result){ toast(`${result.created} bank(s) created · ${result.needs_verification} question(s) need review`); refreshState(); }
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

function selectPractice(index){
  state.practiceIndex = index;
  state.revealedAnswer = null;
  state.committedResponse = '';
  state.practiceStartedAt = Date.now();
  render();
}

async function revealPractice(questionId){
  const draft = ((document.getElementById('recall-draft') || {}).value || '').trim();
  if(draft.length < 12){ toast('Commit a real answer before opening the source.'); return; }
  const elapsed_seconds = Math.max(0, Math.round((Date.now() - state.practiceStartedAt) / 1000));
  const result = await apiPost('/api/study/submit', {question_id:questionId, response:draft, elapsed_seconds});
  if(result){ state.committedResponse=draft; state.revealedAnswer = result; render(); }
}

async function ratePractice(rating){
  const due = DATA.study_engine.due || [];
  const question = due[Math.min(state.practiceIndex, Math.max(0,due.length-1))];
  if(!question) return;
  const elapsed_seconds = Math.max(0, Math.round((Date.now() - state.practiceStartedAt) / 1000));
  const result = await apiPost('/api/study/attempt', {question_id:question.id, rating, elapsed_seconds, response:state.committedResponse});
  if(result){ toast('Review recorded · next due '+result.due); refreshState(); }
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
      <h1>System Health, Agents & Audit Trail</h1>
    </section>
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
    <section class="hero">
      <div class="eyebrow">Learning reflection · Weekly inner loop & monthly Kaizen</div>
      <h1>Reflect, Adjust, Repeat (${esc(k.month)})</h1>
    </section>
    <div class="grid c2">
      <div class="card">
        <span class="eyebrow">Monthly System Health (lifeos kaizen)</span>
        <h2 class="sub">5-Question Diagnostic (${k.from} to ${k.to})</h2>
        <ul class="list">
          <li><span><b>1. Routing waste:</b> ${k.routing_waste.total_runs} runs; non-ok: ${esc(JSON.stringify(k.routing_waste.non_ok_statuses))}</span></li>
          <li><span><b>2. Move to Tier 0:</b> ${(k.tier0_candidates||[]).map(c=>esc(c.task+' ('+c.count+'x)')).join(', ') || 'none'}</span></li>
          <li><span><b>3. Top leverage change:</b> ${esc(k.top_change)}</span></li>
          <li><span><b>4. Weakest area (${esc(wk.area)}):</b> ${wk.proofs} proofs, ${wk.hours} h -> ${esc(wk.experiment)}</span></li>
          <li><span><b>5. Active 4-week trials:</b> ${(k.pending_trials||[]).length} in system/changes.md</span></li>
        </ul>
      </div>
      <div class="paper">
        <span class="eyebrow" style="color:var(--ochre)">The Code · from your rules.md</span>
        <h2>Your rules</h2>
        ${(DATA.laws||[]).length ? `<ol style="padding-left:20px;margin:0;display:grid;gap:6px">${DATA.laws.map(l => `<li><b>${esc(l.title)}</b> ${esc(l.detail)}</li>`).join('')}</ol>` : '<p>No numbered rules found. Add a "## The Code" list to rules.md and they appear here.</p>'}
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
  state.timerRunning = !state.timerRunning;
  if(state.timerRunning) state.sessionInterrupted = false;
  if(window._timerInt) clearInterval(window._timerInt);
  const button = document.getElementById('timer-toggle');
  if(button) button.textContent = state.timerRunning ? 'Pause' : 'Start closed-book block';
  if(state.timerRunning){
    const endsAt = Date.now() + state.timerSec * 1000;
    saveStudySession(endsAt);
    window._timerInt = setInterval(()=>{
      state.timerSec = Math.max(0, Math.ceil((endsAt - Date.now()) / 1000));
      if(state.timerSec > 0){
        const clock = document.getElementById('session-clock');
        if(clock){
          const mins = String(Math.floor(state.timerSec/60)).padStart(2,'0');
          const secs = String(state.timerSec%60).padStart(2,'0');
          clock.textContent = mins + ':' + secs;
        }
      } else {
        state.timerRunning = false;
        clearInterval(window._timerInt);
        saveStudySession();
        if(button) button.textContent = 'Start closed-book block';
        toast('Attempt-first block complete. Explain the answer before opening AI feedback.');
      }
    }, 1000);
  } else saveStudySession();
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
      <h1>Reply well without giving away control.</h1>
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
  state.timerSec = minutes * 60;
  state.sessionTopic = '';
  state.sessionInterrupted = false;
  render();
  saveStudySession();
}

async function finishStudySession(){
  const elapsedMin = state.plannedMin - (state.timerSec / 60);
  if(elapsedMin < 1){ toast('Study for at least one minute before logging the session.'); return; }
  const topicEl = document.getElementById('session-topic');
  const proofEl = document.getElementById('session-proof');
  const topic = topicEl ? topicEl.value : 'Study session';
  const proof = proofEl ? proofEl.value.trim() : '';
  if(!proof){ toast('Name the proof you produced before finishing.'); if(proofEl) proofEl.focus(); return; }
  const hours = Math.round((elapsedMin / 60) * 100) / 100;
  const note = (topic + ' · proof: ' + proof).slice(0,200);
  state.timerRunning = false;
  if(window._timerInt) clearInterval(window._timerInt);
  const res = await apiPost('/api/log', {action:'hours', area:'study', hours, note});
  if(res){
    const mission=careerMission();
    state.sessionReceipt={minutes:Math.round(elapsedMin),proof,topic,track:mission.track||'General learning',skill:mission.skill||topic,next_move:'',task_path:''};
    clearDraft('session-proof'); clearStudySession(); state.timerSec=state.plannedMin*60; state.sessionInterrupted=false;
    toast('Proof recorded: '+elapsedMin.toFixed(0)+' focused minutes.'); if(!await refreshState()) render();
  }
}

async function queueTomorrowMove(){
  const input=document.getElementById('receipt-next'), sentence=input?input.value.trim():'';
  if(!sentence){toast('Write the smallest useful next move first.');if(input)input.focus();return;}
  const res=await apiPost('/api/task',{sentence,level:'L2'});
  if(res&&state.sessionReceipt){state.sessionReceipt.next_move=sentence;state.sessionReceipt.task_path=res.path||'';clearDraft('receipt-next');toast('Next move queued in Tasks.');render();}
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
  const el = document.getElementById('view');
  document.querySelectorAll('.nav').forEach(b => { const on = b.dataset.group ? b.dataset.group === groupOf(state.tab) : b.dataset.tab === state.tab; b.classList.toggle('on', on); if(on) b.setAttribute('aria-current', 'page'); else b.removeAttribute('aria-current'); });
  if(state.tab === 'today') el.innerHTML = renderToday();
  else if(state.tab === 'life') el.innerHTML = renderLife();
  else if(state.tab === 'projects' || state.tab === 'tasks') el.innerHTML = renderTasks();
  else if(state.tab === 'study') el.innerHTML = renderStudy();
  else if(state.tab === 'recall' || state.tab === 'practice') el.innerHTML = renderPractice();
  else if(state.tab === 'drill') el.innerHTML = renderDrill();
  else if(state.tab === 'radar') el.innerHTML = renderRadar();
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
restoreStudySession();
render();
__LIFEOS_LIVE_JS__
</script>
</body>
</html>
"""
