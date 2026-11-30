"""Refresh _build/live.json (upcoming live sessions and recent on-demand courses) from Salesforce.

READ-ONLY: runs `sf data query` (SOQL SELECTs) against the org and downloads the course thumbnails
from their public file links. It never writes to Salesforce. Normally run through
_build/refresh-live.sh, which also rebuilds the pages and shows the diff.

Live sessions ("Up next — live"): upcoming redwing__ILT_Session__c rows for ILT Events whose
NSMG_Series__c is Grand Rounds, CE Live or Weekly Webinar (skipping cancelled, hidden or unpublished
classes and anything already over), with CE hours from NSMG_CE_Hours__c. Sessions named
"Dec 8 - Topic" also carry the topic.
  redwing__ILT_Event__c -> redwing__ILT_Event_Class__c -> redwing__ILT_Class__c -> redwing__ILT_Session__c

On demand: the most recent active vILT learning plans (redwing__Training_Plan__c named "... vILT - ...",
newest first, the same rule as the portal's "New on demand" row): title, CE hours, a one-line
description and the thumbnail. No video links, record Ids or course links are written.
Hand-written titles/descriptions in _build/on_demand_text.json win over Salesforce (the refresh never
overwrites that file); use it for courses with no description in Salesforce.
"""
import argparse, hashlib, html, json, os, re, subprocess, sys
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
SITE_ROOT = os.path.dirname(HERE)
OUT_FILE = os.path.join(HERE, 'live.json')
TEXT_FILE = os.path.join(HERE, 'on_demand_text.json')
IMG_DIR = os.path.join(SITE_ROOT, 'images', 'on-demand')
ET = ZoneInfo('America/New_York')

SERIES_TITLES = {'Grand Rounds': 'Clinical Grand Rounds', 'CE Live': None, 'Weekly Webinar': 'NSMG Weekly Webinar'}
SESSIONS_PER_EVENT = 4   # the next one shows; the rest take over in the browser as each one ends
ON_DEMAND_COUNT = 6      # 4–8 tiles


def soql(org, q):
    r = subprocess.run(['sf', 'data', 'query', '-o', org, '--json', '-q', ' '.join(q.split())],
                       capture_output=True, text=True)
    try:
        data = json.loads(r.stdout)
    except json.JSONDecodeError:
        sys.exit(f'sf data query failed:\n{r.stderr or r.stdout}')
    if data.get('status') != 0:
        sys.exit(f"sf data query failed: {data.get('message') or data}")
    return data['result']['records']


def num(x):
    return None if x is None else (int(x) if float(x) == int(x) else float(x))


def clean_event_name(name):
    """'vILT - Cervical Impairment Testing' -> 'Cervical Impairment Testing'."""
    name = re.sub(r'^\s*v?ILT\s*-\s*', '', name)
    name = re.sub(r'\s*-\s*FREE\s*$', '', name, flags=re.I)
    return name.strip().rstrip(':').strip()


def session_topic(name):
    """'Dec 8 - What to Bring' -> 'Dec 8 – What to Bring' (same rule as the portal live card)."""
    m = re.match(r'^([A-Za-z]{3,9}\.? \d{1,2})\s*[-–—]\s*(\S.*)$', (name or '').strip())
    return f'{m.group(1)} – {m.group(2).strip()}' if m else None


def clean_course_title(name):
    """'01 - vILT - Lumbar Spine AOMSI - June 2025' -> 'Lumbar Spine AOMSI - June 2025'."""
    at = name.find('vILT - ')
    t = name[at + len('vILT - '):].strip() if at >= 0 else name.strip()
    return re.sub(r'^CGR\s*-\s*', 'Clinical Grand Rounds - ', t)


def one_line(desc, limit=150):
    """First sentence of a rich-text description, plain text, at most `limit` characters."""
    t = html.unescape(re.sub(r'<[^>]+>', ' ', desc or ''))
    t = re.sub(r'\s+', ' ', t).strip()
    if not t:
        return ''
    m = re.match(r'(.+?[.!?])(\s|$)', t)
    t = m.group(1) if m else t
    if len(t) > limit:
        t = t[:limit].rsplit(' ', 1)[0].rstrip(',;:–-') + '…'
    return t


def to_et(day, hhmm, tz):
    return datetime.fromisoformat(f'{day}T{hhmm}').replace(tzinfo=ZoneInfo(tz or 'America/New_York')).astimezone(ET)


def slug(s):
    return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')[:60]


def live_sessions(org, now, warnings):
    links = soql(org, f"""
        SELECT redwing__Learning__c, redwing__ILT_Event__r.Name,
               redwing__ILT_Event__r.NSMG_Series__c, redwing__ILT_Event__r.NSMG_CE_Hours__c
        FROM redwing__ILT_Event_Class__c
        WHERE redwing__ILT_Event__r.NSMG_Series__c IN ({', '.join(f"'{s}'" for s in SERIES_TITLES)})
          AND redwing__ILT_Event__r.redwing__Hide_On_ILT_Calendar__c = false
          AND redwing__ILT_Event__r.redwing__Learning__r.redwing__Published__c = true""")
    event_by_learning = {l['redwing__Learning__c']: l['redwing__ILT_Event__r'] for l in links}
    rows = soql(org, """
        SELECT Name, redwing__Date__c, redwing__Start_Time__c, redwing__End_Time__c,
               redwing__ILT_Class__r.redwing__Learning__c, redwing__ILT_Class__r.redwing__Timezone__c
        FROM redwing__ILT_Session__c
        WHERE redwing__Date__c >= YESTERDAY
          AND redwing__ILT_Class__r.redwing__Cancelled__c = false
          AND redwing__ILT_Class__r.redwing__Hide_On_ILT_Calendar__c = false
          AND redwing__ILT_Class__r.redwing__Learning__r.redwing__Published__c = true
        ORDER BY redwing__Date__c, redwing__Start_Time__c""")
    out, per_event = [], {}
    for s in rows:
        cls = s['redwing__ILT_Class__r']
        ev = event_by_learning.get(cls['redwing__Learning__c'])
        if not ev:
            continue  # no series, or another series (Conference)
        if not (s['redwing__Start_Time__c'] and s['redwing__End_Time__c']):
            warnings.append(f"skipped {ev['Name']} on {s['redwing__Date__c']}: no start/end time")
            continue
        tz = cls['redwing__Timezone__c']
        start, end = to_et(s['redwing__Date__c'], s['redwing__Start_Time__c'], tz), to_et(s['redwing__Date__c'], s['redwing__End_Time__c'], tz)
        if end <= now or per_event.get(ev['Name'], 0) >= SESSIONS_PER_EVENT:
            continue
        per_event[ev['Name']] = per_event.get(ev['Name'], 0) + 1
        series = ev['NSMG_Series__c']
        ce = num(ev['NSMG_CE_Hours__c'])
        if series != 'Weekly Webinar' and not ce:
            warnings.append(f"{ev['Name']}: NSMG_CE_Hours__c is empty, so no CE hours will show")
        out.append({'event': slug(ev['Name']), 'series': series,
                    'title': SERIES_TITLES[series] or clean_event_name(ev['Name']),
                    'topic': session_topic(s['Name']),
                    'start': start.isoformat(), 'end': end.isoformat(), 'ce_hours': ce})
    if not any(o['series'] == 'Grand Rounds' for o in out):
        warnings.append("no upcoming Grand Rounds: is next month's event created and published in Appinium?")
    return out


def fetch_thumb(url, name, warnings):
    """Download a course image once, resized to 640px wide JPEG, into images/on-demand/."""
    if not url or not url.lower().startswith('https://'):
        return None
    os.makedirs(IMG_DIR, exist_ok=True)
    fname = f'{slug(name)}-{hashlib.sha1(url.encode()).hexdigest()[:8]}.jpg'
    path = os.path.join(IMG_DIR, fname)
    if not os.path.exists(path):
        tmp = path + '.download'
        try:
            # curl uses the system certificate store (python.org builds of Python may have none).
            subprocess.run(['curl', '-sSfL', '--max-time', '60', '-o', tmp, url], check=True, capture_output=True)
            subprocess.run(['sips', '-s', 'format', 'jpeg', '-s', 'formatOptions', '80', '--resampleWidth', '640',
                            tmp, '--out', path], check=True, capture_output=True)
        except Exception as e:  # keep going without the image
            warnings.append(f'thumbnail for "{name}" could not be downloaded ({e.__class__.__name__})')
            return None
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)
    return f'images/on-demand/{fname}'


def on_demand(org, warnings):
    texts = json.load(open(TEXT_FILE)) if os.path.exists(TEXT_FILE) else {}
    plans = soql(org, f"""
        SELECT Name, Credits_Earned__c, redwing__Description__c,
               redwing__Background_Image_URL_For_Tile__c, redwing__Background_Image_URL__c
        FROM redwing__Training_Plan__c
        WHERE Name LIKE '%vILT - %' AND redwing__Status__c = 'Active'
        ORDER BY CreatedDate DESC, Id DESC LIMIT {ON_DEMAND_COUNT}""")
    out = []
    for p in plans:
        title = clean_course_title(p['Name'])
        hand = texts.get(title, {})
        desc = hand.get('description') or one_line(p['redwing__Description__c'])
        if not desc:
            warnings.append(f'on demand "{title}": no description in Salesforce; add one to _build/on_demand_text.json')
        if p['Credits_Earned__c'] is None:
            warnings.append(f'on demand "{title}": Credits_Earned__c is empty, so no CE hours will show')
        out.append({'title': hand.get('title') or title, 'source_title': title, 'ce_hours': num(p['Credits_Earned__c']),
                    'description': desc,
                    'image': fetch_thumb(p['redwing__Background_Image_URL_For_Tile__c'] or p['redwing__Background_Image_URL__c'], title, warnings)})
    return out


def main():
    ap = argparse.ArgumentParser(description='Refresh _build/live.json from Salesforce (read-only).')
    ap.add_argument('--org', default='nsmgprod', help='sf org alias (default: nsmgprod)')
    args = ap.parse_args()
    now = datetime.now(timezone.utc)
    warnings = []
    data = {'source': f'Salesforce org {args.org} (read-only), written by _build/sync_live.py. '
                      'Hand-written course text goes in _build/on_demand_text.json.',
            'generated': now.astimezone(ET).isoformat(timespec='seconds'),
            'sessions': live_sessions(args.org, now, warnings),
            'on_demand': on_demand(args.org, warnings)}
    with open(OUT_FILE, 'w') as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
        f.write('\n')

    # Remove thumbnails no longer used.
    used = {os.path.basename(c['image']) for c in data['on_demand'] if c['image']}
    if os.path.isdir(IMG_DIR):
        for f in os.listdir(IMG_DIR):
            if f not in used:
                os.remove(os.path.join(IMG_DIR, f))

    print(f"Live sessions ({len(data['sessions'])}, Eastern):")
    for s in data['sessions']:
        t = datetime.fromisoformat(s['start'])
        print(f"  {t:%a %b %d %I:%M %p}  {s['series']:<15} {s['title']}" + (f"  [{s['topic']}]" if s['topic'] else '')
              + (f"  · {s['ce_hours']:g} CE" if s['ce_hours'] else ''))
    if not data['sessions']:
        print('  none upcoming: the "Up next — live" section will be hidden')
    print(f"On demand ({len(data['on_demand'])}):")
    for c in data['on_demand']:
        print(f"  {c['title']}" + (f"  · {c['ce_hours']:g} CE" if c['ce_hours'] else '') + ('' if c['image'] else '  (no image)'))
    for w in warnings:
        print('WARNING:', w)


if __name__ == '__main__':
    main()
