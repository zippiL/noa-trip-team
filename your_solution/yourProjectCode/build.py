#!/usr/bin/env python3
"""סוכן הנסיעות: מרכיב את trip_plan ואת יומן הריצה מתוך ההודעות השמורות ב-runs/. אפשר להריץ שוב בכל עת."""
import team
from team import RUNS, OUT, load, save, log, gate

NAMES = {'main': 'תוכנית', 'budget': 'חלופה: חריגה מהתקציב', 'abroad_only': 'חלופה: אילת', 'everyone_travels': 'חלופה: בלי מי שדרכונו לא תקף'}
def latest(d, stem):
    for n in ('final', 'r3', 'r2', 'r1'):
        p = d / f'{stem}_{n}.json'
        if p.exists(): return load(p)

def summary(job):
    hotels = ', '.join(l['hotel_id'] for l in job['lodging'])
    return f'{job["destination"]}: {", ".join(t["transport_id"] for t in job["transport"])}; מלונות {hotels}'

def build(sid):
    d = RUNS / sid
    (OUT / f'trace_{sid}.json').unlink(missing_ok=True)
    g = gate(sid)
    log(sid, 'travel_agent', 'propose', 1, f'פותח את {sid}: שער היתכנות, אחר כך לוגיסטיקה, תקציב פעילויות, מסלול ובקרה')
    for r in g['destinations']:
        log(sid, 'auditor', 'approve' if r['possible'] else 'veto', 1,
            f'{r["destination"]}: ' + (f'אפשרי, מינימום {r["min_cost"]} ש"ח' if r['possible'] else '; '.join(r['reasons'])))
    for j in load(d / 'logistics_r1.json')['jobs']:
        log(sid, 'logistics', 'propose', 1, f'{NAMES[j["key"]]}: {summary(j)}')
    it1 = load(d / 'itinerary_r1.json')
    for j in it1['jobs']:
        log(sid, 'itinerary', 'propose', 1, f'{NAMES[j["key"]]}: {sum(len(x["items"]) for x in j["days"])} פעילויות')
    vetoed = []
    for k, a in load(d / 'audit_round1.json').items():
        if a['approved']:
            log(sid, 'auditor', 'approve', 1, f'{NAMES[k]}: עומדת בכל הכללים')
        for v in a['vetoes']:
            vetoed.append(k)
            log(sid, 'auditor', 'veto', 1, f'{NAMES[k]} ({v["owner"]}): {v["reason"]}')
    if vetoed:
        log(sid, 'travel_agent', 'revise', 2, 'מחזיר את המסלול לתיקון אצל סוכן המסלול עם רשימת הפסילות')
        log(sid, 'itinerary', 'revise', 2, 'תיקן את המסלול לפי הפסילות')
        a2 = load(d / 'audit_round2.json')
        more = [(k, v) for k, a in a2.items() for v in a['vetoes']]
        for k, v in more:
            log(sid, 'auditor', 'veto', 2, f'{NAMES[k]} ({v["owner"]}): {v["reason"]}')
        if more:
            log(sid, 'travel_agent', 'revise', 3, 'מחזיר את הלינה לתיקון אצל סוכן הלוגיסטיקה')
            log(sid, 'logistics', 'revise', 3, summary(load(d / 'logistics_r2.json')['jobs'][0]))
    rnd = 3 if (d / 'logistics_r2.json').exists() else 2 if vetoed else 1
    if (d / 'itinerary_final.json').exists():
        log(sid, 'travel_agent', 'revise', rnd, 'תיקון ידני של נימוק שגוי ב-tradeoffs')
    lg, it = latest(d, 'logistics'), latest(d, 'itinerary')
    plans = team.merge(sid, lg, it)
    for k, p in plans.items():
        res = team.audit(sid, p)
        assert res['approved'], (sid, k, res['vetoes'])
        log(sid, 'auditor', 'approve', rnd, f'{NAMES[k]}: אושרה, עלות {res["computed"]["total"]} ש"ח')
    question = None
    if g['status'] == 'infeasible':
        question = (d / 'question.txt').read_text(encoding='utf-8').strip()
    team.assemble(sid, lg, it, question)
    if question:
        log(sid, 'travel_agent', 'escalate', rnd, question)
    else:
        log(sid, 'travel_agent', 'approve', rnd, 'התוכנית מוכנה')

for s in ('s1', 's2', 's3', 's4'):
    build(s)
