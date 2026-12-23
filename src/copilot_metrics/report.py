"""Self-contained HTML report."""
import math
from calendar import monthrange
from datetime import timedelta
from html import escape
from pathlib import Path

STYLE = """
:root{color-scheme:light;--page:#f9f9f9;--surface:#fff;--ink:#191919;--ink2:#666;--grid:#e7e7e7;--s1:#257de0;--track:#cce3fd}
@media(prefers-color-scheme:dark){:root{color-scheme:dark;--page:#0b0b0b;--surface:#191919;--ink:#efefef;--ink2:#9c9c9c;--grid:#303030;--s1:#338ced;--track:#0e3d7e}}
*{box-sizing:border-box}
body{margin:0;background:var(--page);color:var(--ink);font:15px/1.5 system-ui,sans-serif}
main{max-width:1040px;margin:auto;padding:32px 20px 64px}
h1{font-size:26px;margin:0}h2{font-size:18px;margin:0 0 4px}h3{font-size:14px;margin:0 0 8px}
p{margin:4px 0;max-width:75ch}.sub{color:var(--ink2);font-size:13px}
section,.tile{background:var(--surface);border:1px solid var(--grid);border-radius:8px;padding:18px}
section{margin-top:16px}.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px;margin-top:16px}
.value{font-size:28px;font-weight:600}.charts{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,400px),1fr));gap:24px;margin-top:14px}
.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;margin-top:12px;font-size:13px}
th,td{padding:7px 8px;text-align:right;border-bottom:1px solid var(--grid);white-space:nowrap;font-variant-numeric:tabular-nums}
th{color:var(--ink2);font-weight:500}th:first-child,td:first-child,.t{text-align:left}
th button{all:unset;cursor:pointer}th button:focus-visible,.hit:focus-visible{outline:2px solid var(--s1)}
th[aria-sort=ascending] button:after{content:" \\2191"}th[aria-sort=descending] button:after{content:" \\2193"}
svg{width:100%;max-width:560px;height:auto;display:block}svg text{fill:var(--ink2);font-size:12px}svg text.v{fill:var(--ink)}
.grid{stroke:var(--grid)}.mark{fill:var(--s1)}.line{fill:none;stroke:var(--s1);stroke-width:2;stroke-linejoin:round}
.dot{fill:var(--s1);stroke:var(--surface);stroke-width:2}.hit{fill:transparent}g:hover>.mark{opacity:.8}
.meter{height:8px;border-radius:4px;background:var(--track);margin:12px 0;overflow:hidden}.meter div{height:100%;background:var(--s1);border-radius:4px}
li{margin:4px 0;max-width:80ch}#tip{position:fixed;display:none;pointer-events:none;background:var(--surface);border:1px solid var(--grid);border-radius:6px;padding:6px 10px;font-size:13px;box-shadow:0 2px 8px #0003}
#tip b{display:block}#tip span{color:var(--ink2)}
"""

SCRIPT = """
const tip=document.getElementById('tip');
function show(e){const h=e.currentTarget,r=h.getBoundingClientRect();tip.replaceChildren();
const b=document.createElement('b'),s=document.createElement('span');b.textContent=h.dataset.value;s.textContent=h.dataset.label;tip.append(b,s);
tip.style.display='block';const x=e.clientX||r.left+r.width/2,y=e.clientY||r.top;
tip.style.left=Math.max(4,Math.min(x+12,innerWidth-tip.offsetWidth-8))+'px';tip.style.top=Math.max(4,y-tip.offsetHeight-8)+'px'}
document.querySelectorAll('.hit').forEach(h=>{for(const n of['pointermove','focus'])h.addEventListener(n,show);
for(const n of['pointerleave','blur'])h.addEventListener(n,()=>tip.style.display='none')});
document.querySelectorAll('table.sort th').forEach((th,i)=>th.querySelector('button').addEventListener('click',()=>{
const t=th.closest('table'),up=th.getAttribute('aria-sort')==='descending',col=[...th.parentNode.children].indexOf(th);
t.querySelectorAll('th').forEach(o=>o.removeAttribute('aria-sort'));th.setAttribute('aria-sort',up?'ascending':'descending');
const key=r=>r.children[col].dataset.sort;
t.tBodies[0].append(...[...t.tBodies[0].rows].sort((a,b)=>{const x=key(a),y=key(b);
if(x===''||y==='')return (x==='')-(y==='');const n=x-y,c=isNaN(n)?x.localeCompare(y):n;return up?c:-c}))}));
"""


def fmt(value, digits=0):
    return "–" if value is None else f"{value:,.{digits}f}"


def ratio(top, bottom):
    return top / bottom if top is not None and bottom else None


def day(moment):
    return f"{moment:%b} {moment.day}, {moment.year}"


def write_report(store, out, now):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    path = out / "report.html"
    path.write_text(render(store, now), encoding="utf-8")
    return path


def render(store, now):
    sessions = store.query("""
        SELECT s.*, lines_added + lines_removed AS lines, m.models, m.model_count,
               m.input_tokens, m.output_tokens, m.cache_read_tokens
        FROM cli_sessions s LEFT JOIN (
            SELECT session_id, string_agg(model, ', ' ORDER BY model) AS models, count(*) AS model_count,
                   sum(input_tokens)::BIGINT AS input_tokens, sum(output_tokens)::BIGINT AS output_tokens,
                   sum(cache_read_tokens)::BIGINT AS cache_read_tokens
            FROM cli_session_models GROUP BY session_id) m USING (session_id)
        ORDER BY credits DESC NULLS LAST, started_at DESC""")
    quotas = store.query("SELECT * FROM quota_snapshots WHERE NOT unlimited ORDER BY taken_at")
    login = store.query("SELECT login FROM quota_snapshots ORDER BY taken_at DESC LIMIT 1")
    runs = store.query("SELECT source, arg_max(status, ran_at) AS status, "
                       "arg_max(reason, ran_at) AS reason FROM source_runs GROUP BY source ORDER BY source")
    name = f": {login[0]['login']}" if login and login[0]["login"] else ""
    title = escape(f"Copilot metrics{name}")
    body = "".join([
        f"<h1>{title}</h1><p class=sub>Generated {day(now)}, {now:%H:%M} UTC</p>",
        coverage(sessions, quotas, runs),
        tiles(sessions),
        model_section(store),
        timeline_section(sessions),
        session_section(sessions),
        budget_section(quotas),
        billing_section(store, runs),
        NOTES,
    ])
    return (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title>'
            f"<style>{STYLE}</style></head><body><main>{body}</main>"
            f'<div id="tip" role="status"></div><script>{SCRIPT}</script></body></html>')


def complete(sessions):
    """Sessions usable for efficiency ratios."""
    return [s for s in sessions if s["complete"] and s["credits"] is not None]


def total(rows, key):
    return sum(r[key] or 0 for r in rows)


def coverage(sessions, quotas, runs):
    parts = []
    if sessions:
        dates = [s["started_at"] for s in sessions]
        done = sum(s["complete"] for s in sessions)
        parts.append(f"<b>{done} of {len(sessions)}</b> Copilot CLI sessions on this computer have final "
                     f"totals ({day(min(dates))} to {day(max(dates))}).")
    else:
        parts.append("No Copilot CLI sessions have been collected.")
    current = budget_quota(quotas)
    if current and current["used"] is not None and current["reset_date"]:
        start = month_before(current["reset_date"])
        local = sum(s["credits"] or 0 for s in sessions
                    if start <= s["started_at"].date() < current["reset_date"])
        parts.append(f"Since {day(start)}, GitHub counts <b>{fmt(current['used'])}</b> credits used on every "
                     f"device and app; the CLI sessions here account for <b>{fmt(local, 1)}</b>.")
    problems = "".join(f"<li>{escape(r['source'])} {escape(r['status'])}: {escape(r['reason'] or '')}</li>"
                       for r in runs if r["status"] != "ok")
    return (f"<section><h2>Coverage</h2><p>{' '.join(parts)}</p>"
            f"{f'<ul class=sub>{problems}</ul>' if problems else ''}</section>")


def tiles(sessions):
    done = complete(sessions)
    credits = total(done, "credits")
    share = ratio(total(done, "cache_read_tokens"), total(done, "input_tokens"))
    values = [
        ("Credits per session", fmt(ratio(credits, len(done)), 1), f"{fmt(credits, 1)} credits, {len(done)} sessions"),
        ("Lines changed per credit", fmt(ratio(total(done, "lines"), credits), 1), f"{fmt(total(done, 'lines'))} lines added or removed"),
        ("Input read from cache", "–" if share is None else f"{share:.0%}", "Cached input costs less"),
        ("Output tokens per credit", fmt(ratio(total(done, "output_tokens"), credits)), f"{fmt(total(done, 'output_tokens'))} output tokens"),
    ]
    return ('<div class="tiles">' + "".join(
        f'<div class="tile"><div class="sub">{a}</div><div class="value">{b}</div><div class="sub">{c}</div></div>'
        for a, b, c in values) + "</div><p class=sub>From complete Copilot CLI sessions only.</p>")


def table(headers, rows, sortable=False, text_columns=(0,)):
    """Rows hold (display, sort key) pairs."""
    def cls(i):
        return ' class="t"' if i in text_columns else ""
    head = "".join(f"<th{cls(i)}>{f'<button>{h}</button>' if sortable else h}</th>" for i, h in enumerate(headers))
    lines = "".join("<tr>" + "".join(
        f'<td{cls(i)} data-sort="{escape("" if key is None else str(key))}">{escape(str(shown))}</td>'
        for i, (shown, key) in enumerate(row)) + "</tr>" for row in rows)
    return (f'<div class="scroll"><table{" class=sort" if sortable else ""}><thead><tr>{head}</tr></thead>'
            f"<tbody>{lines}</tbody></table></div>")


def num(value, digits=0):
    return fmt(value, digits), value


def model_section(store):
    rows = store.query("""
        WITH counts AS (SELECT session_id, count(*) AS n FROM cli_session_models GROUP BY session_id)
        SELECT model, count(*) AS sessions, sum(requests)::BIGINT AS requests, sum(m.credits) AS credits,
               sum(input_tokens)::BIGINT AS input_tokens, sum(output_tokens)::BIGINT AS output_tokens,
               sum(cache_read_tokens)::BIGINT AS cached,
               sum(lines_added + lines_removed) FILTER (n = 1)::BIGINT AS lines,
               sum(m.credits) FILTER (n = 1) AS solo_credits,
               sum(api_ms) FILTER (n = 1)::BIGINT AS api_ms
        FROM cli_session_models m JOIN cli_sessions s USING (session_id) JOIN counts USING (session_id)
        WHERE s.complete AND s.credits IS NOT NULL
        GROUP BY model ORDER BY credits DESC NULLS LAST""")
    if not rows:
        return "<section><h2>Model comparison</h2><p>No complete sessions yet.</p></section>"
    body = []
    for r in rows:
        share = ratio(r["cached"], r["input_tokens"])
        body.append([
            (r["model"], r["model"]), num(r["sessions"]), num(r["requests"]), num(r["credits"], 1),
            num(ratio(r["credits"], r["sessions"]), 1), num(r["output_tokens"]),
            ("–" if share is None else f"{share:.0%}", share), num(r["lines"]),
            num(ratio(r["lines"], r["solo_credits"]), 1),
            num(None if r["api_ms"] is None else r["api_ms"] / 1000, 1)])
    return ("<section><h2>Model comparison</h2><p class=sub>Lines and API time are logged per session, not per "
            "model, so they count only sessions that used one model.</p>"
            + table(["Model", "Sessions", "Requests", "Credits", "Credits / session", "Output tokens",
                     "Cached input", "Lines", "Lines / credit", "API sec"], body, True)
            + "</section>")


def buckets(dates):
    """Return (unit, bucket function, every bucket start from first to last date)."""
    first, last = min(dates), max(dates)
    span = (last - first).days
    if span <= 31:
        unit, floor = "day", lambda d: d
    elif span <= 366:
        unit, floor = "week", lambda d: d - timedelta(days=d.weekday())
    else:
        unit, floor = "month", lambda d: d.replace(day=1)
    starts, current = [], floor(first)
    while current <= last:
        starts.append(current)
        step = {"day": 1, "week": 7, "month": monthrange(current.year, current.month)[1]}[unit]
        current += timedelta(days=step)
    return unit, floor, starts


def grouped(pairs):
    """Sum (date, value) pairs into evenly spaced buckets, including empty ones."""
    unit, floor, starts = buckets([d for d, _ in pairs])
    sums = dict.fromkeys(starts, 0)
    for moment, value in pairs:
        sums[floor(moment)] += value or 0
    return unit, list(sums.items())


def timeline_section(sessions):
    done = complete(sessions)
    if not done:
        return "<section><h2>Sessions over time</h2><p>No complete sessions yet.</p></section>"
    charts = []
    for key, label, digits in (("credits", "Credits", 1), ("lines", "Lines changed", 0)):
        unit, data = grouped([(s["started_at"].date(), s[key]) for s in done])
        charts.append(columns(f"{label} per {unit}", data, unit, label.lower(), digits))
    return ("<section><h2>Sessions over time</h2><p class=sub>Complete sessions, by start date (UTC).</p>"
            f'<div class="charts">{"".join(charts)}</div></section>')


def nice_ceiling(value):
    if value <= 0:
        return 1
    power = 10 ** math.floor(math.log10(value))
    return next(step * power for step in (1, 2, 4, 5, 10) if step * power >= value)


def axis(top, width, left, base, height):
    out = []
    for i in range(3):
        value, y = top * i / 2, base - height * i / 2
        out.append(f'<line class="grid" x1="{left}" x2="{width}" y1="{y}" y2="{y}"/>'
                   f'<text x="{left - 8}" y="{y + 4}" text-anchor="end">{value:,.10g}</text>')
    return "".join(out)


def columns(title, data, unit, noun, digits):
    width, left, base, height = 460, 52, 170, 140
    top = nice_ceiling(max(v for _, v in data))
    slot = (width - left) / len(data)
    bar = max(1, min(24, slot - 2))
    peak = max(range(len(data)), key=lambda i: data[i][1])
    every = math.ceil(len(data) / 5)
    marks = [axis(top, width, left, base, height)]
    for i, (start, value) in enumerate(data):
        x, h = left + slot * i + (slot - bar) / 2, height * value / top
        shape = ""
        if h > 0:
            r = min(4, bar / 2, h)
            shape = (f'<path class="mark" d="M{x:.1f},{base}v{-(h - r):.1f}q0,{-r:.1f} {r:.1f},{-r:.1f}'
                     f'h{bar - 2 * r:.1f}q{r:.1f},0 {r:.1f},{r:.1f}v{h - r:.1f}z"/>')
        label = f"{'Week of ' if unit == 'week' else ''}{f'{start:%b %Y}' if unit == 'month' else day(start)}"
        marks.append(f'<g>{shape}{hit(left + slot * i, base - height, slot, height, f"{fmt(value, digits)} {noun}", label)}</g>')
        if i == peak and value > 0:
            marks.append(f'<text class="v" x="{x + bar / 2:.1f}" y="{base - h - 6:.1f}" text-anchor="middle">{fmt(value, digits)}</text>')
        if i % every == 0:
            short = f"{start:%b %Y}" if unit == "month" else f"{start:%b} {start.day}"
            marks.append(f'<text x="{left + slot * (i + .5):.1f}" y="{base + 20}" text-anchor="middle">{short}</text>')
    return figure(title, marks)


def hit(x, y, w, h, value, label):
    value, label = escape(value), escape(label)
    return (f'<rect class="hit" x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" tabindex="0" '
            f'role="img" aria-label="{label}: {value}" data-value="{value}" data-label="{label}"/>')


def figure(title, marks):
    return f'<div><h3>{escape(title)}</h3><svg viewBox="0 0 470 200" role="group" aria-label="{escape(title)}">{"".join(marks)}</svg></div>'


def session_section(sessions):
    if not sessions:
        return "<section><h2>Sessions</h2><p>No sessions yet.</p></section>"
    rows = [[
        (f"{s['started_at']:%Y-%m-%d %H:%M}", s["started_at"].isoformat()),
        (s["project"] or "–", s["project"]), (s["models"] or "–", s["models"]),
        num(s["credits"], 1), num(s["lines_added"]), num(s["lines_removed"]), num(s["output_tokens"]),
        num(ratio(s["lines"], s["credits"]) if s["complete"] else None, 1),
        *[(status, status) for status in [
            "incomplete" if not s["complete"] else "resumed" if s["shutdowns"] > 1 else "complete"]],
    ] for s in sessions]
    return ("<section><h2>Sessions</h2><p class=sub>Most expensive first; select a heading to sort. Incomplete sessions "
            "have no final totals and are left out of the ratios above. Resumed sessions are complete.</p>"
            + table(["Started (UTC)", "Project", "Models", "Credits", "Added", "Removed", "Output tokens",
                     "Lines / credit", "Status"], rows, True, (0, 1, 2, 8)) + "</section>")


def budget_quota(quotas):
    """The latest limited quota with the largest allowance."""
    usable = [q for q in quotas if q["allowance"]]
    if not usable:
        return None
    latest = max(q["taken_at"] for q in usable)
    return max((q for q in usable if q["taken_at"] == latest), key=lambda q: q["allowance"])


def month_before(moment):
    year, month = (moment.year - 1, 12) if moment.month == 1 else (moment.year, moment.month - 1)
    return moment.replace(year=year, month=month, day=min(moment.day, monthrange(year, month)[1]))


def budget_section(quotas):
    current = budget_quota(quotas)
    if not current or current["used"] is None:
        return "<section><h2>Credit budget</h2><p>No allowance has been collected.</p></section>"
    share = current["used"] / current["allowance"]
    reset = f"; resets {day(current['reset_date'])}" if current["reset_date"] else ""
    # One point per day: later snapshots replace earlier ones.
    history = list({q["taken_at"].date(): q for q in quotas if q["quota_id"] == current["quota_id"]
                    and q["login"] == current["login"] and q["used"] is not None}.values())
    trend = (f'<div class="charts">{line("Credits used, last snapshot each day", history)}</div>' if len(history) > 1
             else "<p class=sub>The trend appears once there are snapshots from two days. GitHub gives no history, "
                  "so run this regularly.</p>")
    return (f"<section><h2>Credit budget</h2><p><b>{fmt(current['used'])}</b> of {fmt(current['allowance'])} "
            f"credits used ({share:.1%}){reset}.</p>"
            f'<div class="meter" role="img" aria-label="{share:.1%} used"><div style="width:{min(100, max(0, share * 100)):.1f}%"></div></div>'
            f"{trend}</section>")


def line(title, history):
    width, left, base, height = 460, 52, 170, 140
    top = nice_ceiling(max(q["used"] for q in history))
    first, last = history[0]["taken_at"], history[-1]["taken_at"]
    span = (last - first).total_seconds() or 1
    points = [(left + 8 + (width - left - 50) * (q["taken_at"] - first).total_seconds() / span,
               base - height * q["used"] / top, q) for q in history]
    marks = [axis(top, width, left, base, height),
             f'<polyline class="line" points="{" ".join(f"{x:.1f},{y:.1f}" for x, y, _ in points)}"/>']
    x, y, q = points[-1]
    marks.append(f'<circle class="dot" cx="{x:.1f}" cy="{y:.1f}" r="5"/>'
                 f'<text class="v" x="{x:.1f}" y="{y - 10:.1f}" text-anchor="middle">{fmt(q["used"])}</text>')
    edges = [left, *((a[0] + b[0]) / 2 for a, b in zip(points, points[1:])), width]
    for (_, _, q), start, end in zip(points, edges, edges[1:]):
        marks.append(hit(start, base - height, end - start, height, f"{fmt(q['used'])} credits",
                         f"{day(q['taken_at'])}, {q['taken_at']:%H:%M} UTC"))
    marks.append(f'<text x="{left}" y="{base + 20}">{first:%b} {first.day}</text>')
    if last.date() != first.date():
        marks.append(f'<text x="{width}" y="{base + 20}" text-anchor="end">{last:%b} {last.day}</text>')
    return figure(title, marks)


def billing_section(store, runs):
    rows = store.query("""
        SELECT coalesce(model, product) AS model, sum(gross_quantity) AS credits, sum(gross_amount) AS gross,
               sum(net_amount) AS net, sum(input_tokens)::BIGINT AS input, sum(output_tokens)::BIGINT AS output
        FROM billing_daily GROUP BY 1 ORDER BY credits DESC NULLS LAST""")
    if not rows:
        reason = next((r["reason"] for r in runs if r["source"] == "billing" and r["status"] != "ok"), None)
        text = f"No billing data: {escape(reason)}." if reason else "No billing data has been collected."
        return f"<section><h2>Billing</h2><p>{text}</p></section>"
    daily = store.query("SELECT day, sum(gross_quantity) AS credits FROM billing_daily GROUP BY day ORDER BY day")
    unit, data = grouped([(r["day"], r["credits"]) for r in daily])
    body = [[(r["model"] or "–", r["model"]), num(r["credits"], 1), num(r["gross"], 2), num(r["net"], 2),
             num(r["input"]), num(r["output"])] for r in rows]
    return ("<section><h2>Billing</h2><p class=sub>All Copilot use billed to your account. Token counts start "
            "around December 1, 2026.</p>"
            f'<div class="charts">{columns(f"Credits per {unit}", data, unit, "credits", 1)}</div>'
            + table(["Model", "Credits", "Cost before discounts ($)", "Billed ($)", "Input tokens",
                     "Output tokens"], body, True) + "</section>")


NOTES = """<section><h2>Notes</h2><ul>
<li>Session figures cover only Copilot CLI logs on this computer. Editor, web and other-device use is not in them.</li>
<li>The credit budget covers all your Copilot use. It comes from an undocumented GitHub endpoint that may change.</li>
<li>Billing exists only for Copilot plans you pay for yourself.</li>
<li>Lines changed measure volume, not quality. Sessions spent on questions or reviews may change none.</li>
</ul></section>"""
