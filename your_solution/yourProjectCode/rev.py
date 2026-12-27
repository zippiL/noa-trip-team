"""סוכן הנסיעות: מכין בקשת תיקון לסוכן המסלול מתוך פסילות הבקרה. שימוש: rev.py <תרחיש> <סבב>"""
import sys, team
sid, rnd = sys.argv[1], int(sys.argv[2])
d = team.RUNS / sid
inp = team.load(d / 'itinerary_input.json')
aud = team.load(d / f'audit_round{rnd-1}.json')
prev = team.load(d / f'itinerary_r{rnd-1}.json')
for j in inp['jobs']:
    j['vetoes'] = [v['reason'] for v in aud[j['key']]['vetoes']]
    j['previous'] = next(p for p in prev['jobs'] if p['key'] == j['key'])
team.save(d / f'itinerary_input_r{rnd}.json', inp)
