"""Refresh _build/live_sessions.json from the NSMG Salesforce org, then rebuild the site pages.

Reads upcoming Clinical Grand Rounds, live CE and Weekly Webinar sessions from the portal's
instructor-led training (Redwing ILT) records, using the NSMG_Series__c field on the ILT Event:

  redwing__ILT_Event__c (NSMG_Series__c, NSMG_CE_Hours__c)
    -> redwing__ILT_Event_Class__c (links the event to each class's Learning record)
    -> redwing__ILT_Class__c (timezone, cancelled, hidden)
    -> redwing__ILT_Session__c (date, start time, end time)

Usage (monthly):
    python3 _build/sync_live_sessions.py            # uses the nsmgprod org alias
    python3 _build/sync_live_sessions.py --org nsmgdev --no-build
Then review the pages and publish:  git add -A && git commit -m "Refresh live sessions" && git push

Needs the Salesforce CLI (sf) logged in to the org. The rebuild step needs NSMG_CONTACT_EMAIL set
(see README.md); without it the data file is still written and the rebuild is skipped.
"""
import argparse, json, os, re, subprocess, sys
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_FILE = os.path.join(HERE, 'live_sessions.json')
ET = ZoneInfo('America/New_York')

# Series values shown on the site, the display title for each, and how many upcoming sessions to keep.
# Grand Rounds and the Weekly Webinar show one session at a time (the extra ones take over on the
# site once the first has passed); every upcoming live CE program is listed.
SERIES = {
    'Grand Rounds': {'title': 'Clinical Grand Rounds', 'keep': 3},
    'CE Live': {'title': None, 'keep': 6},  # None: use the event's own name
    'Weekly Webinar': {'title': 'NSMG Weekly Webinar', 'keep': 6},
}


def soql(org, q):
    r = subprocess.run(['sf', 'data', 'query', '-o', org, '--json', '-q', q], capture_output=True, text=True)
    try:
        data = json.loads(r.stdout)
    except json.JSONDecodeError:
        sys.exit(f'sf data query failed:\n{r.stderr or r.stdout}')
    if data.get('status') != 0:
        sys.exit(f"sf data query failed: {data.get('message') or data}")
    return data['result']['records']


def clean_event_name(name):
    """'vILT - Cervical Impairment Testing' -> 'Cervical Impairment Testing'."""
    name = re.sub(r'^\s*v?ILT\s*-\s*', '', name)
    name = re.sub(r'\s*-\s*FREE\s*$', '', name, flags=re.I)
    return name.strip().rstrip(':').strip()


def to_et(day, hhmm, tz):
    local = datetime.fromisoformat(f'{day}T{hhmm}').replace(tzinfo=ZoneInfo(tz or 'America/New_York'))
    return local.astimezone(ET)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--org', default='nsmgprod', help='sf org alias (default: nsmgprod)')
    ap.add_argument('--no-build', action='store_true', help='only rewrite the data file')
    args = ap.parse_args()

    series_list = ', '.join(f"'{s}'" for s in SERIES)
    links = soql(args.org, f"""
        SELECT redwing__Learning__c, redwing__ILT_Event__r.Name,
               redwing__ILT_Event__r.NSMG_Series__c, redwing__ILT_Event__r.NSMG_CE_Hours__c
        FROM redwing__ILT_Event_Class__c
        WHERE redwing__ILT_Event__r.NSMG_Series__c IN ({series_list})
          AND redwing__ILT_Event__r.redwing__Hide_On_ILT_Calendar__c = false""")
    event_by_learning = {l['redwing__Learning__c']: l['redwing__ILT_Event__r'] for l in links}

    sessions = soql(args.org, """
        SELECT redwing__Date__c, redwing__Start_Time__c, redwing__End_Time__c,
               redwing__ILT_Class__r.redwing__Learning__c, redwing__ILT_Class__r.redwing__Timezone__c
        FROM redwing__ILT_Session__c
        WHERE redwing__Date__c >= TODAY
          AND redwing__ILT_Class__r.redwing__Cancelled__c = false
          AND redwing__ILT_Class__r.redwing__Hide_On_ILT_Calendar__c = false
          AND redwing__ILT_Class__r.redwing__Learning__r.redwing__Published__c = true
        ORDER BY redwing__Date__c, redwing__Start_Time__c""")

    now = datetime.now(timezone.utc)
    out, warnings, kept = [], [], {s: 0 for s in SERIES}
    for s in sessions:
        cls = s['redwing__ILT_Class__r']
        ev = event_by_learning.get(cls['redwing__Learning__c'])
        if not ev:
            continue  # a class with no series (or another series, e.g. Conference)
        series = ev['NSMG_Series__c']
        if not (s['redwing__Start_Time__c'] and s['redwing__End_Time__c']):
            warnings.append(f"skipped {ev['Name']} on {s['redwing__Date__c']}: the session has no start/end time")
            continue
        start = to_et(s['redwing__Date__c'], s['redwing__Start_Time__c'], cls['redwing__Timezone__c'])
        end = to_et(s['redwing__Date__c'], s['redwing__End_Time__c'], cls['redwing__Timezone__c'])
        if end <= now or kept[series] >= SERIES[series]['keep']:
            continue
        kept[series] += 1
        ce = ev['NSMG_CE_Hours__c']
        if series != 'Weekly Webinar' and not ce:
            warnings.append(f"{ev['Name']}: NSMG_CE_Hours__c is empty, so no CE hours will show on the site")
        out.append({
            'series': series,
            'title': SERIES[series]['title'] or clean_event_name(ev['Name']),
            'event': ev['Name'],
            'start': start.isoformat(),
            'end': end.isoformat(),
            'ce_hours': (int(ce) if ce == int(ce) else ce) if ce else None,
        })

    if not kept['Grand Rounds']:
        warnings.append('no upcoming Grand Rounds session found: is next month\'s class created and published?')

    json.dump({'source': f'Salesforce org {args.org}: redwing__ILT_Session__c by ILT Event NSMG_Series__c '
                         '(written by _build/sync_live_sessions.py; edit by hand if needed)',
               'generated': now.astimezone(ET).isoformat(timespec='seconds'),
               'sessions': out},
              open(OUT_FILE, 'w'), indent=1, ensure_ascii=False)
    open(OUT_FILE, 'a').write('\n')

    print(f'wrote {os.path.relpath(OUT_FILE)} with {len(out)} sessions:')
    for o in out:
        t = datetime.fromisoformat(o['start'])
        ce = f" · {o['ce_hours']} CE" if o['ce_hours'] else ''
        print(f"  {t:%a %b %d %Y %I:%M %p} ET  {o['series']:<15} {o['title']}{ce}")
    for w in warnings:
        print('WARNING:', w)

    if args.no_build:
        return
    if not os.environ.get('NSMG_CONTACT_EMAIL'):
        print('\nNSMG_CONTACT_EMAIL is not set, so the pages were NOT rebuilt (they would show a placeholder email).\n'
              "Set it and run:  python3 _build/build.py")
        return
    subprocess.run([sys.executable, os.path.join(HERE, 'build.py')], check=True)
    print('\nNext: review the changes, then publish:\n  git add -A && git commit -m "Refresh live sessions" && git push')


if __name__ == '__main__':
    main()
