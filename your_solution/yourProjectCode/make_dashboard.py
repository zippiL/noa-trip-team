#!/usr/bin/env python3
"""בונה את dashboard.html מתוך התוצרים ונתוני החבילה. הרצה: python3 make_dashboard.py"""
import json
import team

data = {
    'items': {**{k: v['name'] for k, v in team.W.transport.items()},
              **{k: v['name'] for k, v in team.W.hotels.items()},
              **{k: v['name'] for k, v in team.W.acts.items()}},
    'dest': {k: v['name'] for k, v in team.W.rules['destinations'].items()},
    'scenarios': [],
}
for sid in ('s1', 's2', 's3', 's4'):
    scn = team.scen(sid)
    plan = team.load(team.OUT / f'trip_plan_{sid}.json')
    options = plan.get('alternatives') or [plan]
    for o in options:
        o['computed'] = team.audit(sid, o)['computed']
    data['scenarios'].append({
        'id': sid, 'title': scn['title'], 'story': scn['story'], 'budget': scn['group_budget_ils'],
        'names': {t['id']: t['name'] for t in scn['travelers']},
        'caps': {t['id']: t['personal_budget_ils'] for t in scn['travelers']},
        'status': plan['status'], 'violated': plan.get('violated_constraints', []),
        'question': plan.get('question_for_human'), 'options': options,
        'trace': team.load(team.OUT / f'trace_{sid}.json')})

page = (team.HERE / 'dashboard_template.html').read_text(encoding='utf-8')
blob = json.dumps(data, ensure_ascii=False).replace('<', '\\u003c')
(team.HERE / 'dashboard.html').write_text(page.replace('__DATA__', blob), encoding='utf-8')
print('dashboard.html')
