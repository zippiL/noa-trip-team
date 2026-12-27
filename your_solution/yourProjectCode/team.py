#!/usr/bin/env python3
"""כלי הקוד של הצוות: שער היתכנות, בדיקות סוכן הבקרה, הכנת קלטים, יומן והרכבה.
שימוש: team.py gate|brief-logistics|brief-itinerary|audit|assemble|log <תרחיש> ...
"""
import datetime as dt, importlib.util, itertools, json, pathlib, sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
PACK = ROOT / 'instructions_and_data'
OUT = ROOT / 'your_solution' / 'outputs'
RUNS = HERE / 'runs'

spec = importlib.util.spec_from_file_location('validate', PACK / 'selfValidationTool' / 'validate.py')
V = importlib.util.module_from_spec(spec); spec.loader.exec_module(V)
W = V.World(str(PACK / 'data'))

FEMALE = {'noa', 'dana', 'yael'}          # חדר משותף: רק בני אותו מין
FRI_END, SAT_START = '16:00', '19:30'     # מנוחת שבת: אין פעילויות בחלון הזה
MAX_REPEAT = 2                            # אותה פעילות, לכל מטייל

def load(p): return json.loads(pathlib.Path(p).read_text(encoding='utf-8'))
def save(p, o):
    p = pathlib.Path(p); p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(o, ensure_ascii=False, indent=2), encoding='utf-8')
def scen(sid): return load(PACK / 'scenarios' / f'{sid}.json')
def hhmm(m): return f'{m//60:02d}:{m%60:02d}'

def options(scn, dest, ids):
    """כרטיסים תקפים לתאריכים."""
    res = {}
    for dr, date in (('outbound', scn['trip']['start_date']), ('return', scn['trip']['end_date'])):
        res[dr] = [t for t in W.transport.values() if t['city'] == dest and t['direction'] == dr
                   and V.dow(V.d_of(date)) in t['days']]
    return res

def min_cost(scn, dest, ids):
    """חסם תחתון מוכח: כרטיסים, חדרים, מסמכים ותחבורה מקומית, בלי אף פעילות."""
    T = {t['id']: t for t in scn['travelers']}
    nights = (V.d_of(scn['trip']['end_date']) - V.d_of(scn['trip']['start_date'])).days
    info = W.rules['destinations'][dest]
    opt = options(scn, dest, ids)
    fare = sum(min(t['price_pp'] for t in opt[d]) for d in opt)
    fee = sum(W.rules['documents'][d]['fee_pp_ils'] for d in info['documents'])
    per = fare + fee + info['local_transport_pp_per_day'] * (nights + 1)

    def room(occ, kind):
        lim = [T[i]['max_steps'] for i in occ if T[i]['max_steps'] is not None]
        return min(h['room_price_per_night'][kind] for h in W.hotels.values()
                   if h['city'] == dest and (not lim or h['steps'] <= min(lim))) * nights

    def best(group):
        if not group: return 0, {}
        first, rest = group[0], group[1:]
        c, s = best(rest); p = room([first], 'single')
        res = (c + p, {**s, first: p})
        for other in rest:
            c, s = best([x for x in rest if x != other]); p = room([first, other], 'double')
            cand = (c + p, {**s, first: p / 2, other: p / 2})
            if cand[0] < res[0]: res = cand
        return res

    rooms, share = 0, {}
    for g in ([i for i in ids if i in FEMALE], [i for i in ids if i not in FEMALE]):
        c, s = best(g); rooms += c; share.update(s)
    # תקרה אישית: החלק הזול ביותר האפשרי של כל מטייל
    cheapest = {}
    for i in ids:
        g = [x for x in ids if (x in FEMALE) == (i in FEMALE) and x != i]
        cheapest[i] = per + min([room([i], 'single')] + [room([i, o], 'double') / 2 for o in g])
    return round(per * len(ids) + rooms), cheapest

def check_destination(scn, dest, ids, relax=()):
    T = {t['id']: t for t in scn['travelers']}
    info = W.rules['destinations'][dest]
    why = []
    end = V.d_of(scn['trip']['end_date'])
    if scn.get('abroad_only') and not info['abroad'] and 'abroad_only' not in relax:
        why.append('abroad_only: ההנהלה דורשת יעד בחו"ל')
    pr = info['passport']
    if pr and 'passport' not in relax:
        need = V.add_months(end, pr.get('min_validity_months_after_departure', 0))
        why += [f'passport: הדרכון של {T[i]["name"]} תקף עד {T[i]["passport_expires"]}, נדרש עד {need}'
                for i in ids if V.d_of(T[i]['passport_expires']) < need]
    total, cheapest = min_cost(scn, dest, ids)
    if 'budget' not in relax:
        if total > scn['group_budget_ils']:
            why.append(f'budget: המינימום האפשרי {total} ש"ח גדול מתקציב הקבוצה {scn["group_budget_ils"]}')
        why += [f'budget: המינימום האפשרי ל{T[i]["name"]} הוא {round(cheapest[i])} ש"ח, מעל התקרה {T[i]["personal_budget_ils"]}'
                for i in ids if T[i]['personal_budget_ils'] and cheapest[i] > T[i]['personal_budget_ils']]
    return {'destination': dest, 'possible': not why, 'min_cost': total, 'reasons': why}

def gate(sid):
    scn = scen(sid); ids = [t['id'] for t in scn['travelers']]
    res = [check_destination(scn, d, ids) for d in scn['destinations_allowed']]
    out = {'scenario_id': sid, 'status': 'feasible' if any(r['possible'] for r in res) else 'infeasible', 'destinations': res}
    if out['status'] == 'infeasible':
        alts = []
        for relax in ('budget', 'abroad_only', 'everyone_travels'):
            for d in scn['destinations_allowed']:
                who = ids
                if relax == 'everyone_travels':
                    info = W.rules['destinations'][d]
                    if scn.get('abroad_only') and not info['abroad']: continue
                    who = [i for i in ids if not any(f'של {t["name"]} ' in r for t in scn['travelers'] if t['id'] == i
                           for r in check_destination(scn, d, [i])['reasons'] if r.startswith('passport'))]
                    if len(who) == len(ids): continue
                c = check_destination(scn, d, who, [relax])
                if c['possible']: alts.append({'relaxes': [relax], 'destination': d, 'traveler_ids': who, 'min_cost': c['min_cost']})
        # לכל סוג ויתור, היעד הזול ביותר
        out['alternatives'] = [min(g, key=lambda a: a['min_cost']) for _, g in
                               itertools.groupby(alts, key=lambda a: a['relaxes'][0])]
    return out

def fits(scn, plan, a, date):
    """האם אפשר לקיים את הפעילות בתאריך הזה, בתוך חלון הזמן של הקבוצה."""
    wd = V.dow(V.d_of(date))
    if wd not in a['days']: return False
    o, c = V.hours_for(a, wd)
    lo, hi = V.tmin(o), V.tmin(c)
    info = W.rules['destinations'][plan['destination']]
    for t in (W.transport[x['transport_id']] for x in plan['transport']):
        if t['direction'] == 'outbound' and date == scn['trip']['start_date']:
            lo = max(lo, V.tmin(t['arrive']) + info['transfer_min'])
        if t['direction'] == 'return' and date == scn['trip']['end_date']:
            buf = W.rules['timing']['flight_checkin_buffer_min' if t['mode'] == 'flight' else 'bus_buffer_min']
            hi = min(hi, V.tmin(t['depart']) - buf - info['transfer_min'])
    if wd == 'fri': hi = min(hi, V.tmin(FRI_END))
    if wd == 'sat': lo = max(lo, V.tmin(SAT_START))
    return hi - lo >= a['duration_min']

def coverage(scn, plan, ids):
    """אף אחד לא נשכח: ארוחה מתאימה לכל מטייל בכל יום שבו זה אפשרי, ואין יום ריק."""
    T = {t['id']: t for t in scn['travelers']}
    days = {d['date']: d['items'] for d in plan['days']}
    acts = [a for a in W.acts.values() if a['city'] == plan['destination']]
    out = []
    for k in range((V.d_of(scn['trip']['end_date']) - V.d_of(scn['trip']['start_date'])).days + 1):
        date = str(V.d_of(scn['trip']['start_date']) + dt.timedelta(k))
        items = days.get(date, [])
        if not items and any(fits(scn, plan, a, date) for a in acts):
            out.append(f'empty_day: אין אף פעילות ב-{date} אף שאפשר לקיים')
        hungry = [i for i in ids
                  if not any(W.acts[x['activity_id']]['category'] == 'food' and i in x['traveler_ids'] for x in items)
                  and any(a['category'] == 'food' and fits(scn, plan, a, date)
                          and (T[i]['dietary'] != 'vegetarian' or a['vegetarian_ok']) for a in acts)]
        if hungry:
            out.append(f'meal: ב-{date} אין ארוחה מתאימה ל: {", ".join(T[i]["name"] for i in hungry)}')
    return out

def audit(sid, plan):
    """סוכן הבקרה: מחזיר פסילות, כל אחת עם הסוכן שאחראי לתיקון."""
    scn = scen(sid); relax = plan.get('relaxes', [])
    T = {t['id']: t for t in scn['travelers']}
    ids = plan.get('traveler_ids') or list(T)
    p = dict(plan, _relax=relax, traveler_ids=ids, budget={'total': 0})
    fails = []
    V.compute(W, scn, p, fails)
    comp = p.get('_computed', {})
    fails = [f for f in fails if 'budget.total' not in f]
    owner = lambda f: 'logistics' if f.split(':')[0] in ('transport', 'lodging', 'passport', 'documents') or 'H-' in f else 'itinerary'
    vetoes = [{'owner': owner(f), 'reason': f} for f in fails]
    def veto(o, r): vetoes.append({'owner': o, 'reason': r})
    for i in ids:  # תקרה אישית נאכפת גם בחלופה שחורגת מתקציב הקבוצה
        cap = T[i]['personal_budget_ils']
        if 'budget' in relax and cap and comp.get('per_traveler', {}).get(i, 0) > cap:
            veto('itinerary', f'budget: {T[i]["name"]} מעל התקרה האישית ({comp["per_traveler"][i]} > {cap})')
    for lo in plan.get('lodging', []):
        for r in lo['rooms']:
            if len({i in FEMALE for i in r['traveler_ids']}) > 1:
                veto('logistics', f'rooms: חדר משותף רק לבני אותו מין ({r["traveler_ids"]})')
    if plan.get('days') and 'budget' not in relax:
        vetoes += [{'owner': 'itinerary', 'reason': r} for r in coverage(scn, plan, ids)]
    if len(plan.get('lodging', [])) > 1 and 'budget' not in relax:
        left = scn['group_budget_ils'] - comp.get('total', 0)
        for lo in plan['lodging']:
            guests = [i for r in lo['rooms'] for i in r['traveler_ids']]
            if len(guests) == 1 and left > 0.1 * scn['group_budget_ils']:
                veto('logistics', f'isolation: {T[guests[0]]["name"]} ישן/ה לבד ב-{lo["hotel_id"]}, בנפרד מכולם, ונשארו {round(left)} ש"ח בתקציב')
    count = {}
    for day in plan.get('days', []):
        wd = V.dow(V.d_of(day['date']))
        for it in day['items']:
            if (wd == 'fri' and it['end'] > FRI_END) or (wd == 'sat' and it['start'] < SAT_START):
                veto('itinerary', f'shabbat: {it["activity_id"]} {day["date"]} {it["start"]}-{it["end"]} בתוך חלון מנוחת השבת')
            for i in it['traveler_ids']:
                count[(i, it['activity_id'])] = count.get((i, it['activity_id']), 0) + 1
    for a in sorted({a for (i, a), n in count.items() if n > MAX_REPEAT and W.acts[a]['category'] != 'food'}):
        veto('itinerary', f'variety: {a} חוזרת יותר מ-{MAX_REPEAT} פעמים לאותו מטייל')
    if plan.get('days'):
        warns = V.soft_checks(W, scn, plan)
        noted = {t['traveler_id'] for t in plan.get('tradeoffs', [])}
        for w in warns:
            who = 'noa' if 'נועה' in w else 'itai'
            if who in ids and who not in noted:
                veto('logistics' if 'H-' in w else 'itinerary', w + ' (אין tradeoff)')
    return {'approved': not vetoes, 'vetoes': vetoes, 'computed': comp}

def brief_logistics(sid):
    scn, g = scen(sid), gate(sid)
    if g['status'] == 'feasible':
        jobs = [{'key': 'main', 'relaxes': [], 'destinations': [d['destination'] for d in g['destinations'] if d['possible']],
                 'traveler_ids': [t['id'] for t in scn['travelers']]}]
    else:
        jobs = [{'key': a['relaxes'][0], 'relaxes': a['relaxes'], 'destinations': [a['destination']],
                 'traveler_ids': a['traveler_ids']} for a in g['alternatives']]
    dests = {d for j in jobs for d in j['destinations']}
    return {'scenario': scn, 'gate': g, 'jobs': jobs,
            'transport': [t for d in dests for o in options(scn, d, []).values() for t in o],
            'hotels': [h for h in W.hotels.values() if h['city'] in dests]}

def brief_itinerary(sid, logistics):
    """logistics: פלט סוכן הלוגיסטיקה. תקציב הפעילויות נקבע רק אחרי ההזמנות."""
    scn = scen(sid); T = {t['id']: t for t in scn['travelers']}
    jobs = []
    for j in logistics['jobs']:
        docs = [{'doc_id': x, 'traveler_ids': j['traveler_ids']} for x in W.rules['destinations'][j['destination']]['documents']]
        a = audit(sid, dict(j, days=[], documents=docs))
        info = W.rules['destinations'][j['destination']]
        tr = [W.transport[t['transport_id']] for t in j['transport']]
        arr = max(V.tmin(t['arrive']) for t in tr if t['direction'] == 'outbound') + info['transfer_min']
        dep = min(V.tmin(t['depart']) - W.rules['timing']['flight_checkin_buffer_min' if t['mode'] == 'flight' else 'bus_buffer_min']
                  for t in tr if t['direction'] == 'return') - info['transfer_min']
        spent = a['computed']
        left = scn['group_budget_ils'] - spent['total']
        jobs.append({'key': j['key'], 'relaxes': j['relaxes'], 'destination': j['destination'], 'traveler_ids': j['traveler_ids'],
                     'dates': [str(V.d_of(scn['trip']['start_date']) + dt.timedelta(k)) for k in range(5)],
                     'first_day_earliest_start': hhmm(arr), 'last_day_latest_end': hhmm(dep),
                     'group_activity_budget': None if 'budget' in j['relaxes'] else left,
                     'personal_activity_budget': {i: T[i]['personal_budget_ils'] - spent['per_traveler'][i]
                                                  for i in j['traveler_ids'] if T[i]['personal_budget_ils']},
                     'activities': [x for x in W.acts.values() if x['city'] == j['destination']]})
    return {'travelers': scn['travelers'], 'rules': {'friday_latest_end': FRI_END, 'saturday_earliest_start': SAT_START,
            'max_same_activity_per_traveler': MAX_REPEAT,
            'repeat_limit_excludes': 'food', 'every_traveler_one_meal_per_day_when_possible': True, 'no_empty_day_when_possible': True}, 'jobs': jobs}

def merge(sid, logistics, itinerary):
    days = {j['key']: j for j in itinerary['jobs']}
    plans = {}
    for j in logistics['jobs']:
        it = days[j['key']]
        docs = W.rules['destinations'][j['destination']]['documents']
        plans[j['key']] = {'destination': j['destination'], 'traveler_ids': j['traveler_ids'], 'relaxes': j['relaxes'],
            'transport': j['transport'], 'lodging': j['lodging'], 'days': it['days'],
            'documents': [{'doc_id': d, 'traveler_ids': j['traveler_ids']} for d in docs],
            'tradeoffs': j.get('tradeoffs', []) + it.get('tradeoffs', [])}
    return plans

def assemble(sid, logistics, itinerary, question=None):
    plans = merge(sid, logistics, itinerary)
    for p in plans.values():
        c = audit(sid, p)['computed']
        p['budget'] = {'total': c['total'], 'by_category': c['by_category']}
    g = gate(sid)
    if g['status'] == 'feasible':
        p = plans['main']; p.pop('relaxes')
        out = {'scenario_id': sid, 'status': 'feasible', **p}
    else:
        out = {'scenario_id': sid, 'status': 'infeasible',
               'violated_constraints': [f'{d["destination"]}: {r}' for d in g['destinations'] for r in d['reasons']],
               'question_for_human': question, 'alternatives': list(plans.values())}
    save(OUT / f'trip_plan_{sid}.json', out)
    return out

def log(sid, agent, action, rnd, summary):
    p = OUT / f'trace_{sid}.json'
    t = load(p) if p.exists() else []
    t.append({'step': len(t) + 1, 'agent': agent, 'action': action, 'summary': summary, 'round': int(rnd)})
    save(p, t)

if __name__ == '__main__':
    cmd, sid, *rest = sys.argv[1:]
    d = RUNS / sid
    if cmd == 'gate': res = gate(sid); save(d / 'gate.json', res)
    elif cmd == 'brief-logistics': res = brief_logistics(sid); save(d / 'logistics_input.json', res)
    elif cmd == 'brief-itinerary': res = brief_itinerary(sid, load(rest[0])); save(d / 'itinerary_input.json', res)
    elif cmd == 'audit':
        res = {k: audit(sid, p) for k, p in merge(sid, load(rest[0]), load(rest[1])).items()}
        save(d / f'audit_round{rest[2]}.json', res)
    elif cmd == 'assemble': res = assemble(sid, load(rest[0]), load(rest[1]), rest[2] if len(rest) > 2 else None)
    elif cmd == 'log': log(sid, *rest); res = 'ok'
    print(json.dumps(res, ensure_ascii=False))
