"""Writes the NSMG public static site into ~/nsmg-public-site (plain HTML/CSS, no build step in the repo).
Content comes verbatim from the portal LWCs in ~/nsmg-community (certData.js / fellowshipData.js via data.json).
The public contact email is read from the NSMG_CONTACT_EMAIL environment variable (set it yourself)."""
import json, os, re, html

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get('NSMG_SITE_OUT') or os.path.expanduser('~/nsmg-public-site')  # override to build elsewhere (tests)
D = json.load(open(os.path.join(HERE, 'data.json')))
E = html.escape
SITE = 'https://www.nationalspinemanagement.com'
PORTAL = 'https://nsmg.my.site.com/nsmg/s/'
LOGIN = 'https://nsmg.my.site.com/nsmg/s/login'
SCHED = 'https://nsmg.my.site.com/schedule/s/flow/CreateAppointment'
YOUTUBE = 'https://www.youtube.com/@DrWilliamOwens'
AIC_PORTAL = 'https://nsmg.my.site.com/nsmg/s/advanced-imaging-certification'
FS_PORTAL = 'https://nsmg.my.site.com/nsmg/s/fellowship-in-spine-management'
# Live sessions: the portal's ILT calendar (Grand Rounds, Weekly Webinar, live CE), and the General Membership
# checkout page (same link as the portal homepage "Join Now" button).
LIVE_CAL = 'https://nsmg.my.site.com/nsmg/s/learning-calendar'
MEMBERSHIP = 'https://nsmg.my.site.com/nsmg/s/learning-plan-detail-standard?ltui__urlRecordId=a2sRc00000lFIcfIAG'
# 2027 National Conference links, copied from the portal homepage components (nsmgConferenceCard buttonUrl / hotelUrl).
# The portal stores the registration link as a site path; the portal base is prefixed here.
CONF_REGISTER = 'https://nsmg.my.site.com/nsmg/s/learning-activity-detail-standard?ltui__urlRecordId=a1jRc000006eNwvIAE&ltui__urlRedirect=learning-activity-detail-standard'
CONF_HOTEL = 'https://www.marriott.com/event-reservations/reservation-link.mi?id=1794501919101&key=GRP&app=resvlink&_branch_match_id=1652725825054783307&_branch_referrer=H4sIAAAAAAAAA8soKSkottLXTywo0MtNLCrKzC8p0UvOz9UvSi0uy0wtN7LPTLE1NLc0MTUwtDS0NDQwVMtOrbR1DwpQSywosAWpysnMy1arK0pNSy0qysxLj08qyi8vTi2ydc4oys9NBQB9I7QtYQAAAA%3D%3D'
LINKEDIN = 'https://www.linkedin.com/in/william-owens-dc-fsbt-58a85719/'
ADDR = {'street': '1275 Main Street, Suite 110', 'city': 'Buffalo', 'region': 'NY', 'zip': '14209'}
PHONE, PHONE_TEL = '716-228-3847', '+17162283847'
EMAIL = os.environ.get('NSMG_CONTACT_EMAIL') or 'EMAIL-NOT-SET'
ORG = 'National Spine Management Group'
ROMAN = ['I', 'II', 'III']

MODS = D['MODULES']; COURSES = D['COURSES']; BIB = D['BIBLIOGRAPHY']; ROTS = D['ROTATIONS']; ICONS = D['ICONS']
TOTAL_H = sum(m['h'] for m in MODS)
C_H = [sum(m['h'] for m in MODS[i * 6:i * 6 + 6]) for i in range(3)]

STAR = '<svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2l2.6 5.6 6.1.7-4.5 4.2 1.2 6L12 15.6 6.6 18.5l1.2-6L3.3 8.3l6.1-.7z" fill="#D4A017"/></svg>'

# ---------------------------------------------------------------- LIVE & ON DEMAND (data: _build/live.json)
# live.json is rewritten from Salesforce by _build/refresh-live.sh (sync_live.py); it can also be edited by hand.
# Times are Eastern. Sessions already over at build time are dropped, and in the browser a small script hides
# sessions that end after the build, brings forward each event's next session and hides the whole
# "Up next — live" section when nothing is left.
from datetime import datetime as _dt, timezone as _tz
LIVE_DATA = json.load(open(os.path.join(HERE, 'live.json')))
BUILD_NOW = _dt.now(_tz.utc)
GR_WHEN = 'Monthly, usually the 4th Tuesday'  # Grand Rounds schedule wording used across the site
LIVE_MAX_ROWS = 4
SERIES_LABEL = {'Grand Rounds': 'Grand Rounds · Free', 'CE Live': 'CE Live', 'Weekly Webinar': 'Weekly Webinar'}
CE_NOTE = {'Grand Rounds': 'survey and quiz after the session'}
LOCK = ('<svg class="lc-lock" viewBox="0 0 16 16" aria-hidden="true" focusable="false"><path d="M4.5 7V5a3.5 3.5 0 0 1 7 0v2h.5A1.5 1.5 0 0 1 13.5 '
        '8.5v5A1.5 1.5 0 0 1 12 15H4a1.5 1.5 0 0 1-1.5-1.5v-5A1.5 1.5 0 0 1 4 7h.5Zm1.5 0h4V5a2 2 0 0 0-4 0v2Z"/></svg>')


def _clock(t):
    return t.strftime('%I:%M').lstrip('0'), t.strftime('%p')


def _time_range(a, b):
    (ta, pa), (tb, pb) = _clock(a), _clock(b)
    return f'{ta}–{tb} {pb}' if pa == pb else f'{ta} {pa}–{tb} {pb}'


def _ce(h):
    return f'{h:g} CE hour' + ('' if h == 1 else 's')


def upcoming_sessions():
    rows = [s for s in LIVE_DATA['sessions'] if s['series'] in SERIES_LABEL and _dt.fromisoformat(s['end']) > BUILD_NOW]
    return sorted(rows, key=lambda s: s['start'])


def live_html(tint=False):
    """The "Up next — live" card, styled after the portal's live card. Empty string when nothing is upcoming."""
    sessions = upcoming_sessions()
    if not sessions:
        return ''
    rows, seen, visible = '', set(), 0
    for s in sessions:
        a, b = _dt.fromisoformat(s['start']), _dt.fromisoformat(s['end'])
        first = s['event'] not in seen
        seen.add(s['event'])
        show = first and visible < LIVE_MAX_ROWS
        visible += show
        members = s['series'] == 'Weekly Webinar'
        ce = ''
        if s.get('ce_hours'):
            note = CE_NOTE.get(s['series'])
            ce = f'<span class="lc-ce">{_ce(s["ce_hours"])}</span>' + (f'<span class="lc-note">· {E(note)}</span>' if note else '')
        topic = f'<span class="lc-topic">{E(s["topic"])}</span>' if s.get('topic') else ''
        if members:
            act = (f'<a class="lc-btn lc-join" href="{E(MEMBERSHIP)}">{LOCK}<span class="lc-jt"><span class="lc-jl">Members only</span>'
                   f'<span class="lc-jd" aria-hidden="true"> · </span><span class="lc-jc">Join now</span></span>'
                   f'<span class="sr-only"> to attend the {E(s["title"])}</span></a>')
        else:
            act = f'<a class="lc-btn lc-reg" href="{LIVE_CAL}">Register<span class="sr-only"> for {E(s["title"])}, {a:%B} {a.day}</span></a>'
        rows += f'''
    <li class="lc-row{' lc-teaser' if members else ''}" data-event="{E(s['event'])}" data-end="{E(s['end'])}"{'' if show else ' hidden'}>
     <div class="lc-date" aria-hidden="true"><span class="lc-month">{a:%b}</span><span class="lc-day">{a.day}</span></div>
     <div class="lc-body">
      <span class="lc-series">{E(SERIES_LABEL[s['series']])}</span>
      <span class="lc-title">{E(s['title'])}</span>{topic}
      <span class="lc-when"><span class="sr-only">{a:%A, %B} {a.day}, </span><time datetime="{E(s['start'])}">{a:%a} · {_time_range(a, b)} ET</time>{ce}</span>
     </div>
     <div class="lc-action">{act}</div>
    </li>'''
    return f'''
<section class="band{' tintband' if tint else ''} uplive" id="up-next" aria-labelledby="up-next-title">
 <div class="wrap">
  <div class="livecard">
   <div class="lc-head"><p class="lc-eyebrow">Live &amp; CE</p><h2 id="up-next-title">Up next — live</h2></div>
   <ul class="lc-rows">{rows}
   </ul>
   <div class="lc-foot"><a href="{LIVE_CAL}">See all live sessions →</a></div>
  </div>
 </div>
</section>
<script>
// Drop sessions that ended after this page was built, show each event's next session (up to {LIVE_MAX_ROWS} rows),
// and hide the section when nothing is left. Without JavaScript the page shows what was upcoming at build time.
(function(){{
  var sec=document.getElementById('up-next'); if(!sec)return;
  var now=Date.now(), seen={{}}, shown=0;
  [].forEach.call(sec.querySelectorAll('.lc-row'),function(r){{
    if(Date.parse(r.getAttribute('data-end'))<=now){{r.remove();return;}}
    var ev=r.getAttribute('data-event'), show=!seen[ev]&&shown<{LIVE_MAX_ROWS};
    seen[ev]=1; if(show)shown++; r.hidden=!show;
  }});
  if(!shown)sec.hidden=true;
}})();
</script>'''


def on_demand_html(root, tint=False):
    items = LIVE_DATA.get('on_demand') or []
    if not items:
        return ''
    tiles = ''
    for c in items:
        img = (f'<img src="{root}{E(c["image"])}" alt="" width="640" height="360" loading="lazy">' if c.get('image')
               else '<span class="od-ph" aria-hidden="true">NSMG</span>')
        ce = f'<span class="lc-ce">{_ce(c["ce_hours"])}</span>' if c.get('ce_hours') else ''
        desc = f'<p class="od-desc">{E(c["description"])}</p>' if c.get('description') else ''
        tiles += f'''
   <li class="od-tile">
    <div class="od-thumb">{img}<span class="od-lock">{LOCK}Members only</span></div>
    <div class="od-body">
     <h3>{E(c['title'])}</h3>{ce}{desc}
     <a class="od-link" href="{E(MEMBERSHIP)}">Join to watch<span class="sr-only">: {E(c['title'])}</span> <span aria-hidden="true">→</span></a>
    </div>
   </li>'''
    return f'''
<section class="band{' tintband' if tint else ''}" id="on-demand">
 <div class="wrap">
  <p class="eyebrow">On demand</p>
  <h2>New on demand</h2>
  <p class="sub">Recorded NSMG sessions and CE courses. Members watch them any time in the Member Portal.</p>
  <ul class="od-grid">{tiles}
  </ul>
 </div>
</section>'''


def sessions_ld():
    """schema.org EducationEvent for each public session (Grand Rounds, CE Live); not the members-only webinar."""
    out = []
    for s in upcoming_sessions():
        if s['series'] not in ('Grand Rounds', 'CE Live'):
            continue
        topic = re.sub(r'^[A-Za-z]{3,9}\.? \d{1,2} – ', '', s.get('topic') or '')
        gr = s['series'] == 'Grand Rounds'
        name = f'NSMG Clinical Grand Rounds: {topic}' if gr and topic else (f'NSMG {s["title"]}' if gr else s['title'])
        desc = ((f'{topic}. ' if topic else '') +
                ('Free live Clinical Grand Rounds on Zoom for all clinicians. 1 CE hour, earned by completing the survey and quiz after the session.'
                 if gr else 'Live continuing-education program from National Spine Management Group, online.')
                + (f' {_ce(s["ce_hours"])}.' if s.get('ce_hours') and not gr else ''))
        ev = {'@context': 'https://schema.org', '@type': 'EducationEvent', 'name': name, 'description': desc,
              'startDate': s['start'], 'endDate': s['end'], 'eventStatus': 'https://schema.org/EventScheduled',
              'eventAttendanceMode': 'https://schema.org/OnlineEventAttendanceMode',
              'location': {'@type': 'VirtualLocation', 'url': LIVE_CAL},
              'image': [SITE + '/images/nsmg-share.png'],
              'organizer': {'@type': 'Organization', 'name': ORG, 'url': SITE + '/'}}
        if gr:
            ev['isAccessibleForFree'] = True
            ev['offers'] = {'@type': 'Offer', 'url': LIVE_CAL, 'price': '0', 'priceCurrency': 'USD',
                            'availability': 'https://schema.org/InStock'}
        else:
            ev['offers'] = {'@type': 'Offer', 'url': LIVE_CAL, 'availability': 'https://schema.org/InStock'}
        out.append(ev)
    return out


def courses_ld():
    """schema.org Course for each on-demand title that has a description (Google requires one; add missing
    descriptions in _build/on_demand_text.json). Members only; no course links or Ids."""
    out = []
    for c in LIVE_DATA.get('on_demand') or []:
        if not c.get('description'):
            continue
        co = {'@context': 'https://schema.org', '@type': 'Course', 'name': c['title'],
              'provider': {'@type': 'Organization', 'name': ORG, 'url': SITE + '/'},
              'isAccessibleForFree': False, 'inLanguage': 'en',
              'hasCourseInstance': {'@type': 'CourseInstance', 'courseMode': 'Online'},
              'offers': {'@type': 'Offer', 'category': 'Subscription', 'url': MEMBERSHIP}}
        co['description'] = c['description']
        if c.get('ce_hours'):
            co['numberOfCredits'] = c['ce_hours']
        if c.get('image'):
            co['image'] = SITE + '/' + c['image']
        out.append(co)
    return out


# ---------------------------------------------------------------- VIDEOS (data: _build/videos.json)
# videos.json is rewritten from the channel's public RSS feed by _build/sync_videos.py (daily GitHub Action).
VIDEO_DATA = json.load(open(os.path.join(HERE, 'videos.json'))) if os.path.exists(os.path.join(HERE, 'videos.json')) else {'videos': []}
VIDEOS = VIDEO_DATA['videos']
VIDEO_TEASER = 3
VIDEO_NOTE = 'For education only. Not medical or legal advice.'
PLAY = ('<svg viewBox="0 0 68 48" aria-hidden="true" focusable="false"><path d="M66.5 7.7a8.5 8.5 0 0 0-6-6C55.2.3 34 .3 34 .3s-21.2 0-26.5 1.4a8.5 8.5 0 0 0-6 6'
        'C.1 13 .1 24 .1 24s0 11 1.4 16.3a8.5 8.5 0 0 0 6 6C12.8 47.7 34 47.7 34 47.7s21.2 0 26.5-1.4a8.5 8.5 0 0 0 6-6C67.9 35 67.9 24 67.9 24s0-11-1.4-16.3z" fill="#0c2340"/>'
        '<path d="M27 34.5 44.5 24 27 13.5z" fill="#d4a017"/></svg>')


def _vtitle(v):
    return ' '.join(v['title'].split())


def _vdate(v):
    d = _dt.fromisoformat(v['published'])
    return f'{d:%b} {d.day}, {d.year}'


def video_tiles(root, items):
    """Video tiles in the "New on demand" style. Each thumbnail is a plain link to YouTube; the script in page()
    swaps it for the youtube-nocookie player on click, so nothing loads from YouTube until a visitor asks."""
    tiles = ''
    for v in items:
        t = _vtitle(v)
        img = (f'<img src="{root}{E(v["image"])}" alt="" width="480" height="360" loading="lazy">' if v.get('image')
               else '<span class="od-ph" aria-hidden="true">NSMG</span>')
        tiles += f'''
   <li class="od-tile vid-tile">
    <div class="od-thumb vid-thumb"><a class="vid-play" href="https://www.youtube.com/watch?v={E(v['id'])}" data-video="{E(v['id'])}" data-title="{E(t)}">{img}<span class="vid-btn">{PLAY}</span><span class="sr-only">Play video: {E(t)}</span></a></div>
    <div class="od-body">
     <h3>{E(t)}</h3><time class="vid-date" datetime="{E(v['published'])}">{_vdate(v)}</time>
    </div>
   </li>'''
    return f'<ul class="od-grid vid-grid">{tiles}\n  </ul>'


def videos_html(root, tint=False):
    """The 3 newest videos, for the home, Live & CE and About pages. Empty string when there are none."""
    if not VIDEOS:
        return ''
    return f'''
<section class="band{' tintband' if tint else ''}" id="videos" aria-labelledby="videos-title">
 <div class="wrap">
  <p class="eyebrow">Videos</p>
  <h2 id="videos-title">Videos from Dr. Owens</h2>
  <p class="sub">Talks, interviews and Grand Rounds clips from Dr. William J. Owens Jr. on YouTube.</p>
  {video_tiles(root, VIDEOS[:VIDEO_TEASER])}
  <p class="vid-note">{VIDEO_NOTE}</p>
  <p class="vid-more"><a href="{root}videos/">See all videos <span aria-hidden="true">→</span></a></p>
 </div>
</section>'''


def videos_ld(items):
    """schema.org VideoObject for each video shown (Google: name, thumbnailUrl and uploadDate required)."""
    return [{'@context': 'https://schema.org', '@type': 'VideoObject', 'name': _vtitle(v),
             'thumbnailUrl': [SITE + '/' + v['image']] if v.get('image') else [f'https://i.ytimg.com/vi/{v["id"]}/hqdefault.jpg'],
             'uploadDate': v['published'], 'embedUrl': f'https://www.youtube.com/embed/{v["id"]}',
             'url': f'https://www.youtube.com/watch?v={v["id"]}', 'inLanguage': 'en',
             'author': {'@type': 'Person', 'name': 'William J. Owens Jr., DC, FSBT', 'url': SITE + '/about/'},
             'publisher': {'@type': 'Organization', 'name': ORG, 'url': SITE + '/', 'logo': {'@type': 'ImageObject', 'url': SITE + '/images/nsmg-logo.png'}}}
            for v in items]


def ld(obj):
    return '<script type="application/ld+json">\n' + json.dumps(obj, ensure_ascii=False, indent=1) + '\n</script>'


def crumbs_ld(items):
    return {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': i + 1, 'name': n, 'item': u} for i, (n, u) in enumerate(items)]}


def faq_ld(faq):
    return {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [
        {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in faq]}


def faq_html(faq, title):
    items = ''.join(f'<div class="qa"><h3>{E(q)}</h3><p>{E(a)}</p></div>' for q, a in faq)
    return f'''
<section class="band" id="faq">
 <div class="wrap">
  <p class="eyebrow">Questions</p>
  <h2>{E(title)}</h2>
  <div class="faq">{items}</div>
 </div>
</section>'''


SHARE_MAP = {
    'index.html': 'share-home.png',
    'advanced-imaging-certification/index.html': 'share-advanced-imaging-certification.png',
    'fellowship-in-spine-management/index.html': 'share-fellowship.png',
    'national-conference/index.html': 'share-national-conference.png',
    'about/index.html': 'share-about.png',
    'contact/index.html': 'share-contact.png',
}

def page(path, title, desc, body, lds, active='', not_found=False):
    depth = path.count('/')
    root = '../' * depth
    canon = SITE + '/' + (path.rsplit('index.html', 1)[0])
    cur = lambda key: ' aria-current="page"' if key == active else ''
    if not_found:
        # GitHub Pages serves 404.html at whatever path was requested, so links resolve against a fixed base:
        # "/" on the custom domain, "/nsmg-public-site/" on the temporary github.io address.
        head_extra = ('<base href="/">\n<script>if(/\\.github\\.io$/.test(location.hostname))'
                      'document.querySelector("base").href="/nsmg-public-site/";</script>\n'
                      '<meta name="robots" content="noindex">')
    else:
        head_extra = f'<link rel="canonical" href="{canon}">\n<meta name="robots" content="index, follow">'
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
{head_extra}
<meta property="og:type" content="website">
<meta property="og:site_name" content="{ORG}">
<meta property="og:title" content="{E(title)}">
<meta property="og:description" content="{E(desc)}">
<meta property="og:url" content="{canon}">
<meta property="og:image" content="{SITE}/images/share/{SHARE_MAP.get(path, 'share-home.png')}">
<meta property="og:image:alt" content="{E(title)}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{root}images/nsmg-icon.png">
<link rel="apple-touch-icon" href="{root}images/nsmg-icon.png">
<link rel="stylesheet" href="{root}styles.css">
<script>document.documentElement.classList.add('js');</script>
{chr(10).join(ld(x) for x in lds)}
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="site-header">
 <div class="wrap bar">
  <a class="brand" href="{root or './'}"><img src="{root}images/nsmg-logo.png" alt="" width="40" height="48"><span><b>National Spine Management Group</b><small>Leaders in Academic Spinal Care</small></span></a>
  <nav aria-label="Main" class="main-nav">
   <button type="button" class="nav-toggle" aria-expanded="false" aria-controls="nav-links"><span class="nav-toggle-bars" aria-hidden="true"></span><span class="nav-toggle-label">Menu</span></button>
   <div class="nav-links" id="nav-links">
   <a href="{root or './'}"{cur('home')}>Home</a>
   <details class="menu">
    <summary>Certifications</summary>
    <div class="menu-list">
     <a href="{root}advanced-imaging-certification/"{cur('aic')}>Advanced Imaging Certification</a>
     <a href="{root}fellowship-in-spine-management/"{cur('fs')}>Fellowship in Spine Management</a>
    </div>
   </details>
   <a href="{root}live-ce/"{cur('live')}>Live &amp; CE</a>
   <a href="{root}videos/"{cur('videos')}>Videos</a>
   <a href="{root}national-conference/"{cur('conf')}>Conference</a>
   <a href="{root}about/"{cur('about')}>About</a>
   <a href="{root}contact/"{cur('contact')}>Contact</a>
   <a href="{PORTAL}">Member Portal</a>
   <a class="nav-social" href="{YOUTUBE}" target="_blank" rel="noopener">Dr. Owens on YouTube</a>
   <a class="nav-social" href="{LINKEDIN}" target="_blank" rel="noopener">Dr. Owens on LinkedIn</a>
   </div>
   <span class="social-icons"><a href="{YOUTUBE}" target="_blank" rel="noopener" aria-label="Dr. Owens on YouTube" title="Dr. Owens on YouTube"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M22.54 6.42a2.78 2.78 0 0 0-1.94-2C18.88 4 12 4 12 4s-6.88 0-8.6.46a2.78 2.78 0 0 0-1.94 2A29 29 0 0 0 1 11.75a29 29 0 0 0 .46 5.33A2.78 2.78 0 0 0 3.4 19c1.72.46 8.6.46 8.6.46s6.88 0 8.6-.46a2.78 2.78 0 0 0 1.94-2 29 29 0 0 0 .46-5.25 29 29 0 0 0-.46-5.33z"></path><polygon points="9.75 15.02 15.5 11.75 9.75 8.48 9.75 15.02"></polygon></svg></a><a href="{LINKEDIN}" target="_blank" rel="noopener" aria-label="Dr. Owens on LinkedIn" title="Dr. Owens on LinkedIn"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M16 8a6 6 0 0 1 6 6v7h-4v-7a2 2 0 0 0-4 0v7h-4v-7a6 6 0 0 1 6-6z"></path><rect x="2" y="9" width="4" height="12"></rect><circle cx="4" cy="4" r="2"></circle></svg></a></span>
   <a class="btn gold sm" href="{LOGIN}">Member Login</a>
  </nav>
 </div>
</header>
<main id="main">
{body}
</main>
<footer class="site-footer">
 <div class="wrap foot">
  <div>
   <p class="fname">National Spine Management Group</p>
   <p class="ftag">Leaders in Academic Spinal Care</p>
  </div>
  <div>
   <address>{ADDR['street']}, {ADDR['city']}, {ADDR['region']} {ADDR['zip']}<br>
   <a href="tel:{PHONE_TEL}">{PHONE}</a> · <a href="mailto:{EMAIL}">{EMAIL}</a></address>
  </div>
  <nav aria-label="Footer">
   <a href="{root}advanced-imaging-certification/">Advanced Imaging Certification</a>
   <a href="{root}fellowship-in-spine-management/">Fellowship in Spine Management</a>
   <a href="{root}live-ce/">Live &amp; CE</a>
   <a href="{root}videos/">Videos from Dr. Owens</a>
   <a href="{root}national-conference/">2027 National Conference</a>
   <a href="{root}about/">About Dr. Owens</a>
   <a href="{root}contact/">Contact</a>
   <a href="{PORTAL}">Member Portal</a>
   <a href="{LOGIN}">Member Login</a>
   <a href="{SCHED}">Schedule a Consultation</a>
   <a href="{YOUTUBE}" target="_blank" rel="noopener">Dr. Owens on YouTube</a>
   <a href="{LINKEDIN}" target="_blank" rel="noopener">Dr. Owens on LinkedIn</a>
  </nav>
 </div>
 <div class="wrap copy">© National Spine Management Group<span class="legal"><a href="{root}privacy-policy/">Privacy Policy</a><a href="{root}terms-of-service/">Terms of Service</a><a href="https://nsmg.my.site.com/nsmg/s/text-alerts">Text Alerts</a></span></div>
</footer>
<script>
// Close the Certifications menu when clicking elsewhere or pressing Escape (the menu works without this).
document.addEventListener('click',function(e){{document.querySelectorAll('details.menu[open]').forEach(function(d){{if(!d.contains(e.target))d.removeAttribute('open');}});}});
document.addEventListener('keydown',function(e){{if(e.key==='Escape')document.querySelectorAll('details.menu[open]').forEach(function(d){{d.removeAttribute('open');}});}});
// Small screens: the Menu button shows and hides the nav links. The links are always in the HTML;
// without JavaScript they are simply shown, and on wide screens the button is hidden.
(function(){{
  var nav=document.querySelector('.main-nav'), btn=nav&&nav.querySelector('.nav-toggle');
  if(!btn)return;
  function setOpen(open){{nav.classList.toggle('is-open',open);btn.setAttribute('aria-expanded',open?'true':'false');}}
  btn.addEventListener('click',function(){{setOpen(btn.getAttribute('aria-expanded')!=='true');}});
  document.addEventListener('keydown',function(e){{if(e.key==='Escape'&&nav.classList.contains('is-open')){{setOpen(false);btn.focus();}}}});
  document.addEventListener('click',function(e){{if(nav.classList.contains('is-open')&&!nav.contains(e.target))setOpen(false);}});
}})();
// Videos: each thumbnail is a link to YouTube. On click (or Enter) it is replaced by the youtube-nocookie player,
// so nothing loads from YouTube until a visitor asks. The referrer policy matters: without a referrer
// YouTube refuses to play (Error 153). Without JavaScript the link simply opens the video on YouTube.
document.addEventListener('click',function(e){{
  var a=e.target.closest&&e.target.closest('a.vid-play');
  if(!a||e.ctrlKey||e.metaKey||e.shiftKey||e.altKey||e.button)return;
  e.preventDefault();
  var f=document.createElement('iframe');
  f.src='https://www.youtube-nocookie.com/embed/'+encodeURIComponent(a.getAttribute('data-video'))+'?autoplay=1&rel=0&playsinline=1';
  f.title=a.getAttribute('data-title')||'YouTube video';
  f.setAttribute('referrerpolicy','strict-origin-when-cross-origin');
  f.setAttribute('allow','accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share');
  f.setAttribute('allowfullscreen','');
  f.className='vid-frame';
  a.replaceWith(f); f.focus();
}});
</script>
</body>
</html>
'''


ORG_LD = {'@context': 'https://schema.org', '@type': 'EducationalOrganization', '@id': SITE + '/#organization',
          'name': ORG, 'alternateName': 'NSMG', 'slogan': 'Leaders in Academic Spinal Care', 'url': SITE + '/',
          'logo': SITE + '/images/nsmg-logo.png', 'image': SITE + '/images/nsmg-share.png',
          'description': 'Clinical training, documentation that holds up to scrutiny, and referral relationships with attorneys and physicians — taught as one system by National Spine Management Group.',
          'email': EMAIL, 'telephone': PHONE_TEL,
          'address': {'@type': 'PostalAddress', 'streetAddress': ADDR['street'], 'addressLocality': ADDR['city'], 'addressRegion': ADDR['region'], 'postalCode': ADDR['zip'], 'addressCountry': 'US'},
          'founder': {'@type': 'Person', 'name': 'William J. Owens Jr., DC, FSBT'}}
PROVIDER = {'@type': 'EducationalOrganization', '@id': SITE + '/#organization', 'name': ORG, 'url': SITE + '/'}

# ---------------------------------------------------------------- HOME
PILLARS = [('Educate', 'Train at the academic level', 'Graduate-level spine education, from on-demand courses to a structured fellowship.'),
           ('Document', 'Build records that stand up', 'Diagnosis, imaging and impairment documentation aligned to the standards reviewers use.'),
           ('Connect', 'Earn the referrals', 'Speak the language of attorneys and physicians, and become their first call.'),
           ('Grow', 'Run a practice that scales', 'Practice development for doctors and their teams, with systems your staff can run.')]
# 2027 National Conference flyer + registration card (same block as the Member Portal homepage).
# The flyer loads from the portal's public static resource (1600x909).
CONF_FLYER = 'https://nsmg.my.site.com/nsmg/resource/1795282959000/NSMG_Conference_2027'
CONF_FLYER_ALT = 'Save the Date: NSMG Conference, Fort Lauderdale, Florida, March 5–7, 2027. Friday meet and greet happy hour 4–6 PM, Saturday full-day session 8:30 AM–5 PM, Sunday morning session 9 AM–12 PM. Open to members and non-member doctors.'


def conf_card_html(root=''):
    return f'''<section class="band confband" id="national-conference" aria-labelledby="conf-card-title">
 <div class="wrap">
  <a class="conf-flyer" href="{E(CONF_REGISTER)}"><img src="{E(CONF_FLYER)}" alt="{E(CONF_FLYER_ALT)}" width="1600" height="909" loading="lazy"></a>
  <div class="conf-card">
   <div class="conf-date" aria-hidden="true"><span>March</span><b>5–7</b><small>2027</small></div>
   <div class="conf-body">
    <p class="conf-kicker">Registration open</p>
    <h2 id="conf-card-title">2027 NSMG National Conference — Fort Lauderdale, FL</h2>
    <p>Friday meet-and-greet happy hour · Saturday full-day session · Sunday morning session · Open to members and non-member doctors</p>
   </div>
   <div class="conf-actions">
    <div class="conf-btns">
     <a class="btn gold" href="{E(CONF_REGISTER)}">Register Now</a>
     <a class="btn navy" href="{E(CONF_HOTEL)}" target="_blank" rel="noopener">Book Discounted Hotel Room<span class="sr-only"> (opens in a new tab)</span></a>
    </div>
    <a class="conf-agenda" href="{E(root)}national-conference/">See the agenda</a>
   </div>
  </div>
 </div>
</section>'''


home_body = f'''
<section class="hero band">
 <div class="wrap herohome">
  <div>
   <p class="kicker">Leaders in Academic Spinal Care</p>
   <h1>National Spine Management Group</h1>
   <p class="lede big">The complete system for spine-focused chiropractic practice.</p>
   <p class="lede">Clinical training, documentation that holds up to scrutiny, and referral relationships with attorneys and physicians — taught as one system by National Spine Management Group.</p>
   <div class="btns">
    <a class="btn gold" href="{LOGIN}">Member Login</a>
    <a class="btn ghost" href="live-ce/">Live sessions &amp; CE</a>
    <a class="btn ghost" href="{SCHED}">Schedule a Consultation</a>
   </div>
  </div>
  <div class="logocard"><img src="images/nsmg-logo.png" alt="National Spine Management Group logo" width="160" height="190"><p>National Spine Management Group</p><small>Leaders in Academic Spinal Care</small></div>
 </div>
</section>
{live_html(tint=True)}
{conf_card_html('')}
<section class="band" id="live">
 <div class="wrap">
  <p class="eyebrow">Live sessions &amp; CE</p>
  <h2>Learn live with NSMG</h2>
  <p class="sub">Clinical Grand Rounds is free and open to all clinicians. Members also join the NSMG Weekly Webinar.</p>
  <div class="how">
   <div><b>Free</b><h3><a href="live-ce/#grand-rounds">Clinical Grand Rounds</a></h3><p>{GR_WHEN} · 7:00–8:00 PM ET on Zoom · 1 CE hour</p></div>
   <div><b>Members</b><h3><a href="live-ce/#weekly-webinar">NSMG Weekly Webinar</a></h3><p>Tuesdays · 12:30–1:00 PM ET</p></div>
   <div><b>March 5–7</b><h3><a href="national-conference/">2027 National Conference</a></h3><p>Fort Lauderdale, FL</p></div>
  </div>
  <div class="btns"><a class="btn navy" href="live-ce/">See live sessions &amp; CE</a></div>
 </div>
</section>
{on_demand_html('', tint=True)}
{videos_html('')}

<section class="band">
 <div class="wrap">
  <p class="eyebrow">The NSMG system</p>
  <h2>Four parts. One way of practicing.</h2>
  <p class="sub">Each program stands on its own, and they are built to work together.</p>
  <div class="pillars">
   {''.join(f'<div><span class="tag">{E(a)}</span><h3>{E(b)}</h3><p>{E(c)}</p></div>' for a, b, c in PILLARS)}
  </div>
 </div>
</section>

<section class="band tintband">
 <div class="wrap">
  <p class="eyebrow">Certifications</p>
  <h2>Post-doctoral training for doctors of chiropractic</h2>
  <div class="certs">
   <article class="cert">
    <div class="pace">{STAR} Approved through the FCLB PACE program</div>
    <h3><a href="advanced-imaging-certification/">Advanced Imaging Certification</a></h3>
    <p>The Spine Management Pathway: an 18-module MRI curriculum for doctors of chiropractic, built on case-based DICOM review and developed by the National Spine Management Group in collaboration with Medality™.</p>
    <ul class="facts"><li><b>18</b> modules</li><li><b>3</b> six-module courses</li><li><b>{TOTAL_H}</b> CE hours</li><li><b>90</b> MRI cases submitted</li></ul>
    <a class="btn navy" href="advanced-imaging-certification/">About the Advanced Imaging Certification</a>
   </article>
   <article class="cert">
    <div class="pace">{STAR} Two-year post-doctoral fellowship for doctors of chiropractic</div>
    <h3><a href="fellowship-in-spine-management/">Fellowship in Spine Management</a></h3>
    <p>Imaging mastery in Year One, then a year of clinical rotations. Interprofessional rotations, coordinated within your own community with the help of NSMG, train chiropractors to work as spine-care navigators alongside radiology, orthopedics, neurosurgery and pain management.</p>
    <ul class="facts"><li><b>2</b> years, post-doctoral</li><li><b>18</b> imaging modules in Year One</li><li><b>6</b> clinical rotations in Year Two</li><li><b>30+</b> peer-reviewed articles per rotation</li></ul>
    <a class="btn navy" href="fellowship-in-spine-management/">About the Fellowship in Spine Management</a>
   </article>
  </div>
 </div>
</section>

<section class="band cta">
 <div class="wrap">
  <h2>Ready to build your system?</h2>
  <p>Book a call with our team, or sign in to the NSMG Member Portal.</p>
  <div class="btns center">
   <a class="btn gold" href="{SCHED}">Schedule a Consultation</a>
   <a class="btn navy" href="{LOGIN}">Member Login</a>
  </div>
 </div>
</section>'''

home = page('index.html', 'National Spine Management Group | Leaders in Academic Spinal Care',
            'National Spine Management Group: spine-focused chiropractic training with free monthly Clinical Grand Rounds, live and on-demand CE, the Advanced Imaging Certification and the Fellowship.',
            home_body, [ORG_LD, {'@context': 'https://schema.org', '@type': 'WebSite', 'name': ORG, 'url': SITE + '/', 'publisher': {'@id': SITE + '/#organization'}}, *sessions_ld(), *courses_ld(), *videos_ld(VIDEOS[:VIDEO_TEASER]),
                        crumbs_ld([('Home', SITE + '/')])], 'home')

# ---------------------------------------------------------------- IMAGING
def linkify(ref):
    parts = re.split(r'(https?://[^\s]+[^\s.,;)])', ref)
    return ''.join(f'<a href="{E(p)}" rel="noopener">{E(p)}</a>' if p.startswith('http') else E(p) for p in parts)

tiles = ''
for ci in range(3):
    row = ''.join(f'<a class="tile" href="#m{i + 1}" title="Module {i + 1}: {E(MODS[i]["t"])}"><img src="../images/modules/AIC_Module_{i + 1:02d}.jpg" alt="Module {i + 1}: {E(MODS[i]["t"])}" width="320" height="180" loading="lazy"></a>' for i in range(ci * 6, ci * 6 + 6))
    row_label = COURSES[ci]['range'].replace('Modules ', 'Mod. ')
    tiles += f'<div class="row"><em><b>Course {ROMAN[ci]}</b>{row_label}</em>{row}</div>'

paths = ''.join(f'''<div class="path"><div class="tag">Course {ROMAN[i]} · {E(c["range"])}</div><h3>{E(c["name"])}</h3><p>{E(c["blurb"])}</p><div class="hrs">6 modules · {C_H[i]} CE hours</div><a class="btn navy" href="{AIC_PORTAL}">Buy Course {ROMAN[i]}</a></div>''' for i, c in enumerate(COURSES))

syllabus = ''
for ci, c in enumerate(COURSES):
    mods = ''
    for i in range(ci * 6, ci * 6 + 6):
        m = MODS[i]
        chips = ('<ul class="chips">' + ''.join(f'<li>{E(t)}</li>' for t in m['topics']) + '</ul>') if m.get('topics') else ''
        mods += f'''<article class="mod" id="m{i + 1}"><div class="top"><span class="mn">Module {i + 1}</span><span class="mh">{m["h"]} hours</span></div><h4>{E(m["t"])}</h4><p class="meta">{E(m["i"])} · {E(m["len"])}</p><p>{E(m["d"])}</p>{chips}<div class="req"><span>Research review + 350-word summary</span><span>5 MRI case submissions</span></div></article>'''
    syllabus += f'''<div class="course"><div class="chead"><span class="num">Course {ROMAN[ci]}</span><h3>{E(c["name"])}</h3><span class="tot">{E(c["range"])} · {C_H[ci]} hours</span></div><p class="cblurb">{E(c["blurb"])}</p><div class="mods">{mods}</div></div>'''

bib = ''
for i, refs in enumerate(BIB):
    title = 'Module ' + str(i + 1) + ' · ' + re.sub(r'^(MRI|Imaging) Mastery Series: ', '', MODS[i]['t'])
    cnt = f'{len(refs)} reference' + ('' if len(refs) == 1 else 's')
    bib += f'<details class="bib"><summary><b>{E(title)}</b><span>{cnt}</span></summary><ol>' + ''.join(f'<li>{linkify(r)}</li>' for r in refs) + '</ol></details>'
NREF = sum(len(r) for r in BIB)

AIC_FAQ = [
    ('Who is the Advanced Imaging Certification for?',
     'Doctors of chiropractic. It is an 18-module MRI curriculum built on case-based DICOM review, developed by the National Spine Management Group in collaboration with Medality™.'),
    ('Can I take the imaging certification in parts?',
     'Yes. You can complete all 18 modules in one enrollment, or work toward certification one six-module course at a time. Finishing Courses I, II and III completes the Advanced Imaging Certification.'),
    ('How many CE hours is the certification?',
     f'{TOTAL_H} CE hours across 18 modules: Course I is {C_H[0]} hours, Course II is {C_H[1]} hours and Course III is {C_H[2]} hours.'),
    ('Is it approved for continuing education?',
     "Yes. The Advanced Imaging Certification is approved for continuing education through the Federation of Chiropractic Licensing Boards' PACE program, and National Spine Management Group is an FCLB PACE provider. Check with your state board for how PACE hours apply to your license renewal."),
    ('What does each module involve?',
     "Each module has three parts: expert-led video lectures and case vignettes reviewed alongside the actual DICOM images; a research review of the module's assigned literature with a 350-word summary (about 5 hours); and 5 MRI case submissions related to the module's subject (about 5 hours). Lectures are broken into short 5–7 minute clips that fit around a clinic schedule."),
    ('How do I enroll?',
     'Enrollment and purchases are completed through the NSMG learning portal, on the Advanced Imaging Certification page.'),
]

aic_body = f'''
<section class="hero band">
 <div class="wrap herogrid">
  <div class="herotext"><div>
   <nav class="crumb" aria-label="Breadcrumb"><a href="../">Home</a> › Certifications › Advanced Imaging Certification</nav>
   <div class="pace">{STAR} Approved through the FCLB PACE program</div>
   <h1>Advanced Imaging Certification</h1>
   <p class="lede">The Spine Management Pathway: an 18-module MRI curriculum for doctors of chiropractic, built on case-based DICOM review and developed by the National Spine Management Group in collaboration with Medality™.</p>
   <div class="btns"><a class="btn gold" href="{AIC_PORTAL}">Enroll in the full certification</a><a class="btn ghost" href="#paths">Take it in three courses</a></div>
  </div>
  <div class="stats"><div><b>18</b><span>modules</span></div><div><b>3</b><span>six-module courses</span></div><div><b>{TOTAL_H}</b><span>CE hours</span></div><div><b>90</b><span>MRI cases submitted</span></div></div>
  </div>
  <div class="viewer" aria-label="The 18 modules arranged as three courses"><div class="vbar"><span>Spine Management Pathway</span><span>18 series · 3 courses</span></div>{tiles}</div>
 </div>
</section>

<section class="band tintband">
 <div class="wrap">
  <p class="eyebrow">How every module works</p>
  <h2>Lecture, literature, then your own cases</h2>
  <p class="sub">Each module starts at the fundamentals and builds in difficulty. Lectures and case vignettes are paired with DICOM images and broken into short 5–7 minute clips that fit around a clinic schedule.</p>
  <div class="how">
   <div><b>1</b><h3>Didactic lecture</h3><p>Expert-led video lectures and case vignettes reviewed alongside the actual DICOM images.</p></div>
   <div><b>2</b><h3>Research review</h3><p>Review the module's assigned literature and submit a 350-word summary. About 5 hours per module.</p></div>
   <div><b>3</b><h3>Case submission</h3><p>Analyze and submit 5 MRI studies related to the module's subject. About 5 hours per module.</p></div>
  </div>
  <ul class="obj">
   <li>Apply appropriate search patterns to ensure high-quality case assessment</li>
   <li>Identify key anatomical landmarks, variations and abnormalities on imaging</li>
   <li>Accurately interpret advanced imaging cases</li>
   <li>Formulate definitive diagnoses and limited differentials</li>
  </ul>
  <p class="note">Course content is peer-reviewed for content validity by reviewers without conflicts of interest, to verify the material is evidence-based, fair, balanced and free from commercial bias.</p>
 </div>
</section>

<section class="band" id="paths">
 <div class="wrap">
  <p class="eyebrow">Choose your path</p>
  <h2>One certification, or three courses at your own pace</h2>
  <p class="sub">Complete all 18 modules at once, or work toward certification one six-module course at a time. Finishing Courses I, II and III completes the Advanced Imaging Certification.</p>
  <div class="paths">
   <div class="path full"><div class="tag">Complete certification</div><h3>Advanced Imaging Certification</h3><p>All 18 modules and three courses in one enrollment. The most direct route to certification.</p><div class="hrs">18 modules · {TOTAL_H} CE hours</div><a class="btn gold" href="{AIC_PORTAL}">Enroll in the full certification</a></div>
   {paths}
  </div>
  <p class="note">Purchases are completed through the NSMG learning portal.</p>
 </div>
</section>

<section class="band tintband">
 <div class="wrap">
  <p class="eyebrow">Curriculum</p>
  <h2>The 18-module syllabus</h2>
  {syllabus}
 </div>
</section>

<section class="paceband band">
 <div class="wrap pacegrid">
  <svg class="seal" viewBox="0 0 132 132" aria-hidden="true"><defs><linearGradient id="seal" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#f1cd5a"/><stop offset=".55" stop-color="#D4A017"/><stop offset="1" stop-color="#a87d0e"/></linearGradient></defs><circle cx="66" cy="66" r="62" fill="url(#seal)"/><circle cx="66" cy="66" r="52" fill="none" stroke="#0C2340" stroke-width="2" stroke-dasharray="3 4"/><text x="66" y="62" text-anchor="middle" font-family="Cambria,Georgia,serif" font-weight="700" font-size="28" fill="#0C2340">PACE</text><text x="66" y="84" text-anchor="middle" font-family="Calibri,sans-serif" font-weight="700" font-size="13" fill="#0C2340">APPROVED CE</text></svg>
  <div>
   <h2>Accredited through the FCLB PACE program</h2>
   <p>The Advanced Imaging Certification is approved for continuing education through the Federation of Chiropractic Licensing Boards' PACE program (Providers of Approved Continuing Education). National Spine Management Group is an FCLB PACE provider. Check with your state board for how PACE hours apply to your license renewal.</p>
  </div>
  <a class="btn gold" href="{AIC_PORTAL}">Enroll now</a>
 </div>
</section>

<section class="band" id="bibliography">
 <div class="wrap">
  <p class="eyebrow">Curriculum bibliography</p>
  <h2>Research reading, by module</h2>
  <p class="sub">The literature that supports each module's research review and 350-word summary. {NREF} references across 18 modules.</p>
  <div class="biblist">{bib}</div>
 </div>
</section>
{faq_html(AIC_FAQ, 'Advanced Imaging Certification: frequently asked questions')}
<section class="band tintband cta">
 <div class="wrap">
  <h2>Start reading MRI with confidence</h2>
  <p>Enroll in the full Advanced Imaging Certification, or begin with Course I and continue when you're ready.</p>
  <div class="btns center"><a class="btn gold" href="{AIC_PORTAL}">Enroll in the full certification</a><a class="btn navy" href="{AIC_PORTAL}">Start with Course I</a></div>
 </div>
</section>'''

AIC_URL = SITE + '/advanced-imaging-certification/'
aic_ld = {'@context': 'https://schema.org', '@type': 'Course', '@id': AIC_URL + '#course', 'name': 'Advanced Imaging Certification',
          'alternateName': 'Spine Management Pathway', 'url': AIC_URL,
          'description': 'An 18-module MRI curriculum for doctors of chiropractic, built on case-based DICOM review and developed by the National Spine Management Group in collaboration with Medality™. Approved for continuing education through the FCLB PACE program.',
          'provider': PROVIDER, 'audience': {'@type': 'EducationalAudience', 'educationalRole': 'Doctors of chiropractic'},
          'educationalLevel': 'Post-doctoral', 'inLanguage': 'en', 'numberOfCredits': TOTAL_H,
          'educationalCredentialAwarded': {'@type': 'EducationalOccupationalCredential', 'name': 'Advanced Imaging Certification', 'credentialCategory': 'Certificate',
                                           'recognizedBy': {'@type': 'Organization', 'name': 'Federation of Chiropractic Licensing Boards (FCLB) PACE program — Providers of Approved Continuing Education'}},
          'teaches': ['Apply appropriate search patterns to ensure high-quality case assessment', 'Identify key anatomical landmarks, variations and abnormalities on imaging', 'Accurately interpret advanced imaging cases', 'Formulate definitive diagnoses and limited differentials'],
          'hasCourseInstance': {'@type': 'CourseInstance', 'courseMode': 'Online', 'courseWorkload': f'{TOTAL_H} CE hours across 18 modules'},
          'hasPart': [{'@type': 'Course', 'name': f'Course {ROMAN[i]}: {c["name"]} ({c["range"]})', 'description': c['blurb'], 'numberOfCredits': C_H[i], 'provider': PROVIDER} for i, c in enumerate(COURSES)]}
aic = page('advanced-imaging-certification/index.html', 'Advanced Imaging Certification for Chiropractors | MRI Spine Management Pathway | NSMG',
           'An 18-module, FCLB PACE-approved MRI certification for doctors of chiropractic. Spine, neuro and MSK imaging with DICOM case review. Take it all at once or as three 6-module courses.',
           aic_body, [aic_ld, faq_ld(AIC_FAQ), crumbs_ld([('Home', SITE + '/'), ('Advanced Imaging Certification', AIC_URL)])], 'aic')

# ---------------------------------------------------------------- FELLOWSHIP
def icon(name):
    return '<svg viewBox="0 0 24 24" aria-hidden="true">' + ''.join(f'<path d="{E(d)}"/>' for d in ICONS[name]) + '</svg>'

thumbs = ''.join(f'<a class="tile" href="../advanced-imaging-certification/#m{i + 1}" title="Module {i + 1}: {E(n)}"><img src="../images/modules/AIC_Module_{i + 1:02d}.jpg" alt="Module {i + 1}: {E(n)}" width="320" height="180" loading="lazy"></a>' for i, n in enumerate(D['MODULE_NAMES']))
rtiles = ''.join(f'<a class="rtile" href="#r{i + 1}">{icon(r["ic"])}<strong>{E(r["short"])}</strong><small>Rotation {i + 1} · 6 wks</small></a>' for i, r in enumerate(ROTS))
weeks = ''.join(f'<div class="wk"><b>Week {w}</b><div class="days" aria-hidden="true"><i class="on"></i><i></i><i></i><i></i><i></i></div><span>1 on-site day</span></div>' for w in range(1, 7))
rotlist = ''.join(f'''<article class="rot{' cap' if r.get('cap') else ''}" id="r{i + 1}"><div class="ic">{icon(r["ic"])}</div><div><div class="top"><span class="mn">Rotation {i + 1}{' · Capstone' if r.get('cap') else ''}</span><span class="mh">6 weeks · 1 day/week</span></div><h4>{E(r["title"])}</h4><p>{E(r["desc"])}</p><ul class="chips">{''.join(f'<li>{E(c)}</li>' for c in r["chips"])}</ul><div class="req"><span>On-site observation</span><span>30+ peer-reviewed articles</span><span>Evidence summaries</span></div></div></article>''' for i, r in enumerate(ROTS))

FS_FAQ = [
    ('How long is the Fellowship in Spine Management?',
     'Two years, post-doctoral. Year One is the Advanced Imaging Certification (18 imaging modules). Year Two is six interprofessional clinical rotations.'),
    ('Who is the fellowship for?',
     'Doctors of chiropractic: established community-based practitioners who want advanced imaging credentials, medicolegal standing and working relationships with health systems; recent graduates who want structured post-doctoral training; and chiropractors pursuing teaching roles, expert-witness work, or spine-care leadership in health systems and academic institutions.'),
    ('How do the clinical rotations work?',
     'There are six rotations. Each runs one day a week for six weeks with a clinical host in your own community, coordinated with the help of NSMG. Fellows observe live procedures, consults and clinical decision-making on site, work through 30+ peer-reviewed articles per rotation with evidence summaries, and apply what they learn to their own patients the same week.'),
    ('Can I keep my practice running during the fellowship?',
     'Yes. Fellows keep their own practice going between on-site days, which is the point: what they see on clinical rotations goes straight into how they manage their patients.'),
    ('Where do the rotations take place?',
     'Rotations are coordinated within your own community with the help of NSMG. NSMG works with you to arrange host sites near your practice, so rotation order and host sites depend on the clinical services available in your area.'),
    ('What credentials do fellows earn?',
     'A Fellowship Completion Certificate from NSMG; the Advanced Imaging Certification, with its continuing-education hours; documented completion of six interprofessional clinical rotations; CV entry documentation for every completed module and rotation; and a qualification pathway toward FSBT Fellowship designation.'),
]

fs_body = f'''
<section class="hero band">
 <div class="wrap">
  <div class="herotext">
   <div>
    <nav class="crumb" aria-label="Breadcrumb"><a href="../">Home</a> › Certifications › Fellowship in Spine Management</nav>
    <div class="pace">{STAR} Two-year post-doctoral fellowship for doctors of chiropractic</div>
    <h1>Fellowship in Spine Management</h1>
    <p class="lede">Imaging mastery in Year One, then a year of clinical rotations. Interprofessional rotations, coordinated within your own community with the help of NSMG, train chiropractors to work as spine-care navigators alongside radiology, orthopedics, neurosurgery and pain management.</p>
    <div class="btns"><a class="btn gold" href="{SCHED}">Schedule a consultation</a><a class="btn ghost" href="#rotations">See the clinical rotations</a></div>
   </div>
   <div class="stats"><div><b>2</b><span>years, post-doctoral</span></div><div><b>18</b><span>imaging modules in Year One</span></div><div><b>6</b><span>clinical rotations in Year Two</span></div><div><b>30+</b><span>peer-reviewed articles per rotation</span></div></div>
  </div>
  <div class="viewer" aria-label="The two-year program: 18 imaging modules, then six clinical rotations">
   <div class="vbar"><span>Fellowship schedule</span><span>18 series · 6 rotations</span></div>
   <div class="yr"><em><b>Year One</b>Advanced Imaging Certification</em><div class="thumbs">{thumbs}</div></div>
   <div class="yr"><em><b>Year Two</b>Clinical rotations</em><div class="rots">{rtiles}</div></div>
  </div>
 </div>
</section>

<section class="band">
 <div class="wrap">
  <p class="eyebrow">Curriculum structure</p>
  <h2>Read the images first, then begin clinical rotations</h2>
  <p class="sub">The program is sequenced on purpose. Fellows finish the imaging year before rotations begin, so they arrive with the diagnostic vocabulary and imaging literacy that radiology, orthopedic, neurosurgical and pain management teams expect from a colleague.</p>
  <div class="phases">
   <div class="phasecard y1"><div class="tag">Year One · Phase I</div><h3>Advanced Imaging Certification</h3><p>The complete 18-module Spine Management Pathway, developed with Medality™ and delivered on MRI Online.</p>
    <ul><li>Spine, neurologic and musculoskeletal MRI, taught by fellowship-trained radiologists</li><li>Didactic lecture and DICOM case review in every module</li><li>A research review and 350-word evidence summary per module</li><li>5 MRI case submissions per module, building a 90-case portfolio</li></ul>
    <a class="arrowlink" href="../advanced-imaging-certification/">View the full imaging curriculum →</a></div>
   <div class="phasecard"><div class="tag">Year Two · Phase II</div><h3>Interprofessional Clinical Rotations</h3><p>Six rotations coordinated within your own community with the help of NSMG, in the settings where spine patients are actually managed.</p>
    <ul><li>One on-site day per week for six weeks per rotation</li><li>Live procedures observed, then applied to your own patients that same week</li><li>30+ peer-reviewed articles per rotation, with evidence summaries</li><li>Ends with the fellow working as a spine-care navigator on the team</li></ul>
    <a class="arrowlink dark" href="#rotations">See the six rotations →</a></div>
  </div>
 </div>
</section>

<section class="band tintband" id="rotations">
 <div class="wrap">
  <p class="eyebrow">Year Two · Clinical rotations</p>
  <h2>How every rotation works</h2>
  <p class="sub">Each rotation runs one day a week for six weeks with a clinical host in your own community, coordinated with the help of NSMG. Fellows keep their own practice going between on-site days, which is the point: what they see on clinical rotations goes straight into how they manage their patients.</p>
  <div class="how">
   <div><b>1</b><h3>Observe on site</h3><p>One day a week with the host service, observing live procedures, consults and clinical decision-making.</p></div>
   <div><b>2</b><h3>Read the evidence</h3><p>Work through the rotation's 30+ peer-reviewed articles and write evidence summaries that tie the literature to what you saw.</p></div>
   <div><b>3</b><h3>Apply it that week</h3><p>Bring the observations into active patient management in your own practice, the same week.</p></div>
  </div>
  <div class="weeks" aria-label="Six-week rotation cadence: one on-site day each week">{weeks}</div>
  <div class="rotlist">{rotlist}</div>
  <p class="note">Rotation order and host sites depend on the clinical services available in the fellow's community.</p>
 </div>
</section>

<section class="band quote">
 <div class="wrap">
  <blockquote>“Innovation in medical training occurs not in medical school — it occurs in residencies and fellowships. Chiropractic deserved the same.”</blockquote>
  <cite>William J. Owens Jr., DC, FSBT · President &amp; CEO, National Spine Management Group</cite>
 </div>
</section>

<section class="band">
 <div class="wrap">
  <p class="eyebrow">Clinical training sites</p>
  <h2>Training in your own community</h2>
  <p class="sub">Rotations are coordinated within your own community with the help of NSMG, so fellows train with local clinical teams, build working relationships close to their own practice and contribute real clinical value while they build their credentialing portfolio.</p>
  <div class="sites">
   <div class="site"><b>Pain management practices</b><span>Interventional spine procedures</span></div>
   <div class="site"><b>Imaging centers</b><span>MRI and radiology services</span></div>
   <div class="site"><b>Orthopedic &amp; neurosurgery offices</b><span>Spine and extremity surgical care</span></div>
   <div class="site"><b>Primary care practices</b><span>Family and internal medicine</span></div>
  </div>
  <p class="note">Host sites vary by community; NSMG helps each fellow identify and arrange them.</p>
  <div class="agree">
   <div><h3>The educational institution</h3>Sets the curriculum, tracks fellow milestones and assesses competency.</div>
   <div><h3>The clinical host</h3>Provides the on-site setting, supervision and access to the clinical team.</div>
   <div><h3>The fellow</h3>Meets attendance, reading, evidence-summary and case requirements for every rotation.</div>
  </div>
  <p class="note">Each host site's arrangement, coordinated with NSMG, defines these responsibilities, mirroring the structure of formal medical training agreements.</p>
 </div>
</section>

<section class="band tintband">
 <div class="wrap">
  <p class="eyebrow">Ideal candidates</p>
  <h2>Who should apply</h2>
  <div class="aud">
   <div><b>01</b><h3>Community-based practitioners</h3><p>Established chiropractors who want advanced imaging credentials, medicolegal standing and working relationships with health systems.</p></div>
   <div><b>02</b><h3>New graduates</h3><p>Recent graduates who want structured post-doctoral training and integrated health-system experience from the start of their careers.</p></div>
   <div><b>03</b><h3>Academic &amp; clinical leaders</h3><p>Chiropractors pursuing teaching roles, expert-witness work, or spine-care leadership in health systems and academic institutions.</p></div>
  </div>
 </div>
</section>

<section class="band">
 <div class="wrap">
  <p class="eyebrow">Program outcomes</p>
  <h2>What fellows earn and can do</h2>
  <div class="two">
   <div><h3>Clinical competencies</h3><ul class="obj"><li>Systematic MRI interpretation across spine, neurologic and MSK pathology</li><li>Evidence-based diagnostic communication with radiologists and surgeons</li><li>Interprofessional navigation developed through clinical rotations</li><li>Fluency in the ABCDE structured imaging method</li><li>A documented portfolio of 90+ submitted MRI cases</li><li>spineCAMP analytics integrated into clinical workflow</li></ul></div>
   <div><h3>Credentials</h3><ul class="obj"><li>Fellowship Completion Certificate, NSMG</li><li>Advanced Imaging Certification, with its continuing-education hours</li><li>Documented completion of six interprofessional clinical rotations</li><li>CV entry documentation for every completed module and rotation</li><li>A qualification pathway toward FSBT Fellowship designation</li></ul></div>
  </div>
 </div>
</section>
{faq_html(FS_FAQ, 'Fellowship in Spine Management: frequently asked questions')}
<section class="band tintband cta">
 <div class="wrap">
  <h2>Train where spine patients are managed</h2>
  <p>Enrollment starts with a conversation about your goals, your practice and the clinical hosts in your community.</p>
  <div class="btns center"><a class="btn gold" href="{SCHED}">Schedule a consultation</a><a class="btn navy" href="{AIC_PORTAL}">Start with the imaging year</a><a class="btn navy" href="{FS_PORTAL}">View in the Member Portal</a></div>
  <p class="contact">Questions? <a href="mailto:{EMAIL}">{EMAIL}</a> · <a href="tel:{PHONE_TEL}">{PHONE}</a></p>
 </div>
</section>'''

FS_URL = SITE + '/fellowship-in-spine-management/'
fs_ld = {'@context': 'https://schema.org', '@type': 'EducationalOccupationalProgram', '@id': FS_URL + '#program', 'name': 'Fellowship in Spine Management', 'url': FS_URL,
         'description': 'A two-year post-doctoral fellowship for doctors of chiropractic: the Advanced Imaging Certification in Year One, then six interprofessional clinical rotations in Year Two, coordinated within the fellow\'s own community with the help of NSMG.',
         'provider': PROVIDER, 'timeToComplete': 'P2Y', 'educationalProgramMode': 'Blended', 'programPrerequisites': 'Doctor of chiropractic',
         'occupationalCategory': 'Chiropractor',
         'educationalCredentialAwarded': {'@type': 'EducationalOccupationalCredential', 'name': 'Fellowship Completion Certificate, NSMG', 'credentialCategory': 'Certificate'},
         'hasCourse': [{'@type': 'Course', '@id': AIC_URL + '#course', 'name': 'Advanced Imaging Certification', 'url': AIC_URL, 'description': 'Year One: the complete 18-module Spine Management Pathway.', 'provider': PROVIDER}]
                      + [{'@type': 'Course', 'name': f'Rotation {i + 1}: {r["title"]}', 'description': r['desc'], 'provider': PROVIDER} for i, r in enumerate(ROTS)]}
fs = page('fellowship-in-spine-management/index.html', 'Fellowship in Spine Management | National Spine Management Group',
          'A two-year post-doctoral fellowship for chiropractors: the Advanced Imaging Certification, then clinical rotations coordinated in your own community with NSMG.',
          fs_body, [fs_ld, faq_ld(FS_FAQ), crumbs_ld([('Home', SITE + '/'), ('Fellowship in Spine Management', FS_URL)])], 'fs')

# ---------------------------------------------------------------- NATIONAL CONFERENCE
CONF_URL = SITE + '/national-conference/'
CONF_DAYS = [('Friday', 'March 5', 'Meet-and-greet happy hour', '4–6 PM', '2027-03-05T16:00:00-05:00', '2027-03-05T18:00:00-05:00'),
             ('Saturday', 'March 6', 'Full-day session', '8:30 AM–5 PM', '2027-03-06T08:30:00-05:00', '2027-03-06T17:00:00-05:00'),
             ('Sunday', 'March 7', 'Morning session', '9 AM–12 PM', '2027-03-07T09:00:00-05:00', '2027-03-07T12:00:00-05:00')]
CONF_PLACE = {'@type': 'Place', 'name': 'Fort Lauderdale, FL', 'address': {'@type': 'PostalAddress', 'addressLocality': 'Fort Lauderdale', 'addressRegion': 'FL', 'addressCountry': 'US'}}
conf_days_html = ''.join(f'<div><b>{E(d)}</b><h3>{E(what)}</h3><p>{E(date)}, 2027 · {E(t)}</p></div>' for d, date, what, t, _, _ in CONF_DAYS)
conf_body = f'''
<section class="hero band">
 <div class="wrap">
  <nav class="crumb" aria-label="Breadcrumb"><a href="../">Home</a> › 2027 National Conference</nav>
  <div class="pace">{STAR} Registration open</div>
  <h1>2027 NSMG National Conference</h1>
  <p class="lede big">March 5–7, 2027 · Fort Lauderdale, FL</p>
  <p class="lede">Friday meet-and-greet happy hour, a Saturday full-day session and a Sunday morning session. Open to members and non-member doctors.</p>
  <div class="btns"><a class="btn gold" href="{E(CONF_REGISTER)}">Register</a><a class="btn ghost" href="{E(CONF_HOTEL)}">Book Discounted Hotel Room</a></div>
 </div>
</section>

<section class="band tintband">
 <div class="wrap">
  <p class="eyebrow">Schedule</p>
  <h2>Three days in Fort Lauderdale</h2>
  <p class="sub">All times are local (Eastern).</p>
  <div class="how">{conf_days_html}</div>
 </div>
</section>

<section class="band cta">
 <div class="wrap">
  <h2>Save your seat</h2>
  <p>Open to members and non-member doctors. Register through the NSMG Member Portal, then book your room at the discounted conference rate.</p>
  <div class="btns center"><a class="btn gold" href="{E(CONF_REGISTER)}">Register</a><a class="btn navy" href="{E(CONF_HOTEL)}">Book Discounted Hotel Room</a></div>
 </div>
</section>'''
conf_ld = {'@context': 'https://schema.org', '@type': 'Event', '@id': CONF_URL + '#event', 'name': '2027 NSMG National Conference', 'url': CONF_URL,
           'description': 'The 2027 National Spine Management Group National Conference in Fort Lauderdale, FL: a Friday meet-and-greet happy hour, a Saturday full-day session and a Sunday morning session. Open to members and non-member doctors.',
           'startDate': CONF_DAYS[0][4], 'endDate': CONF_DAYS[-1][5], 'eventStatus': 'https://schema.org/EventScheduled',
           'eventAttendanceMode': 'https://schema.org/OfflineEventAttendanceMode', 'location': CONF_PLACE, 'image': SITE + '/images/nsmg-share.png',
           'organizer': PROVIDER, 'audience': {'@type': 'Audience', 'audienceType': 'Doctors of chiropractic, members and non-members'},
           'offers': {'@type': 'Offer', 'url': CONF_REGISTER, 'availability': 'https://schema.org/InStock'},
           'subEvent': [{'@type': 'Event', 'name': f'{d}: {what}', 'startDate': s, 'endDate': e, 'location': CONF_PLACE,
                         'eventStatus': 'https://schema.org/EventScheduled', 'eventAttendanceMode': 'https://schema.org/OfflineEventAttendanceMode'} for d, _, what, _, s, e in CONF_DAYS]}
conf = page('national-conference/index.html', '2027 NSMG National Conference | March 5–7, 2027 · Fort Lauderdale, FL',
            'The 2027 National Spine Management Group National Conference, March 5–7, 2027 in Fort Lauderdale, FL. Open to members and non-member doctors. Register and book the discounted hotel room.',
            conf_body, [conf_ld, crumbs_ld([('Home', SITE + '/'), ('2027 National Conference', CONF_URL)])], 'conf')

# ---------------------------------------------------------------- LIVE & CE
LIVE_URL = SITE + '/live-ce/'
live_body = f'''
<section class="hero band">
 <div class="wrap">
  <nav class="crumb" aria-label="Breadcrumb"><a href="../">Home</a> › Live &amp; CE</nav>
  <p class="kicker">Live &amp; CE</p>
  <h1>Live sessions and continuing education</h1>
  <p class="lede big">Clinical Grand Rounds, the NSMG Weekly Webinar, live CE programs and the 2027 National Conference.</p>
  <p class="lede">Clinical Grand Rounds is free and open to all clinicians. Upcoming sessions and registration are on the NSMG Member Portal calendar.</p>
  <div class="btns"><a class="btn gold" href="{LIVE_CAL}">See upcoming sessions &amp; register</a><a class="btn ghost" href="{E(MEMBERSHIP)}">Become a member</a></div>
 </div>
</section>
{live_html(tint=True)}

<section class="band">
 <div class="wrap">
  <p class="eyebrow">Sessions</p>
  <h2>Ways to learn live</h2>
  <p class="sub">Grand Rounds and live CE programs are on the Member Portal calendar. Times are Eastern.</p>
  <div class="certs">
   <article class="cert" id="grand-rounds">
    <div class="pace">{STAR} Free · Open to all clinicians</div>
    <h3>Clinical Grand Rounds</h3>
    <p>{GR_WHEN} of the month, 7:00–8:00 PM ET on Zoom.</p>
    <ul class="facts"><li><b>Monthly</b> usually the 4th Tuesday</li><li><b>7–8</b> PM ET on Zoom</li><li><b>1</b> CE hour</li><li><b>Free</b> for all clinicians</li></ul>
    <p>Earn the 1 CE hour by completing the survey and quiz after the session.</p>
    <a class="btn" href="{LIVE_CAL}">See upcoming sessions &amp; register</a>
   </article>
   <article class="cert" id="weekly-webinar">
    <div class="pace">{STAR} For NSMG members</div>
    <h3>NSMG Weekly Webinar</h3>
    <p>Tuesdays, 12:30–1:00 PM ET, for NSMG members.</p>
    <ul class="facts"><li><b>Weekly</b> on Tuesdays</li><li><b>30</b> min · 12:30–1:00 PM ET</li></ul>
    <a class="btn" href="{E(MEMBERSHIP)}">Become a member</a>
   </article>
   <article class="cert" id="live-ce-programs">
    <div class="pace">{STAR} Continuing education</div>
    <h3>Live CE programs</h3>
    <p>Live CE programs are listed on the same calendar as Clinical Grand Rounds, with dates, times and CE hours for each program.</p>
    <a class="btn" href="{LIVE_CAL}">See the live calendar</a>
   </article>
   <article class="cert" id="conference">
    <div class="pace">{STAR} March 5–7, 2027</div>
    <h3><a href="../national-conference/">2027 National Conference</a></h3>
    <p>March 5–7, 2027 · Fort Lauderdale, FL. Open to members and non-member doctors.</p>
    <a class="btn" href="../national-conference/">About the 2027 National Conference</a>
   </article>
  </div>
 </div>
</section>
{on_demand_html('../', tint=True)}
{videos_html('../')}
<section class="band cta">
 <div class="wrap">
  <h2>Join the next session</h2>
  <p>Register for Clinical Grand Rounds on the Member Portal calendar, or become a member to join the Weekly Webinar.</p>
  <div class="btns center"><a class="btn gold" href="{LIVE_CAL}">See upcoming sessions &amp; register</a><a class="btn navy" href="{E(MEMBERSHIP)}">Become a member</a></div>
 </div>
</section>'''
live_ld = {'@context': 'https://schema.org', '@type': 'EventSeries', '@id': LIVE_URL + '#grand-rounds', 'name': 'NSMG Clinical Grand Rounds', 'url': LIVE_URL + '#grand-rounds',
           'description': 'Free Clinical Grand Rounds for clinicians, held monthly, usually on the 4th Tuesday, 7:00–8:00 PM Eastern on Zoom. 1 CE hour, earned by completing the survey and quiz after the session.',
           'isAccessibleForFree': True, 'eventAttendanceMode': 'https://schema.org/OnlineEventAttendanceMode',
           'location': {'@type': 'VirtualLocation', 'url': LIVE_CAL}, 'organizer': PROVIDER,
           'eventSchedule': {'@type': 'Schedule', 'repeatFrequency': 'P1M', 'byDay': 'https://schema.org/Tuesday',
                             'startTime': '19:00', 'endTime': '20:00', 'scheduleTimezone': 'America/New_York'},
           'offers': {'@type': 'Offer', 'url': LIVE_CAL, 'price': '0', 'priceCurrency': 'USD'}}
live = page('live-ce/index.html', 'Live Sessions & CE | Clinical Grand Rounds and Weekly Webinar | NSMG',
            'Upcoming NSMG live sessions: free monthly Clinical Grand Rounds on Zoom (1 CE hour), live CE programs, the members-only Weekly Webinar and on-demand CE courses.',
            live_body, [live_ld, *sessions_ld(), *courses_ld(), *videos_ld(VIDEOS[:VIDEO_TEASER]), crumbs_ld([('Home', SITE + '/'), ('Live & CE', LIVE_URL)])], 'live')

# ---------------------------------------------------------------- ABOUT
ABOUT_URL = SITE + '/about/'
about_body = f'''
<section class="hero band">
 <div class="wrap">
  <nav class="crumb" aria-label="Breadcrumb"><a href="../">Home</a> › About</nav>
  <p class="kicker">About NSMG</p>
  <h1>William J. Owens Jr., DC, FSBT</h1>
  <p class="lede big">President &amp; CEO, National Spine Management Group (since 2020)</p>
  <p class="lede">A practicing clinician and educator: 28 years treating spine injury in Buffalo, and the director of NSMG's post-doctoral spine programs.</p>
  <div class="btns"><a class="btn gold" href="{SCHED}">Book a Call</a><a class="btn ghost" href="{LINKEDIN}">LinkedIn profile</a></div>
 </div>
</section>

<section class="band tintband">
 <div class="wrap">
  <div class="pillars">
   <div><span class="tag">Practice</span><h3>Clinical care</h3><p>28 years treating spine injury in Buffalo, and still practicing at Greater Buffalo Accident and Injury Chiropractic.</p></div>
   <div><span class="tag">Educate</span><h3>Program director</h3><p>Directs the <a href="../fellowship-in-spine-management/">Fellowship in Spine Management</a>, the Spine Management Residency Program and the <a href="../advanced-imaging-certification/">Advanced Imaging Certification</a>.</p></div>
   <div><span class="tag">Teach</span><h3>Faculty and physician educator</h3><p>Adjunct faculty in Parker University's MS in Interprofessional Spine Management, and the only chiropractor to complete the Royal College of Physicians Certified Physician Educator Program.</p></div>
   <div><span class="tag">Research</span><h3>Published work</h3><p>Author of a 2026 peer-reviewed study in the North American Spine Society Journal and of IEEE engineering-in-medicine papers.</p></div>
  </div>
 </div>
</section>

<section class="band">
 <div class="wrap">
  <p class="eyebrow">Medico-legal</p>
  <h2>Consulting and court testimony</h2>
  <p class="sub">Dr. Owens provides medico-legal consulting and testifies in court on spine injury.</p>
 </div>
</section>
{videos_html('../')}

<section class="band tintband cta">
 <div class="wrap">
  <h2>Talk with Dr. Owens and the NSMG team</h2>
  <p>Book a call about the Fellowship, the Advanced Imaging Certification or NSMG membership.</p>
  <div class="btns center"><a class="btn gold" href="{SCHED}">Book a Call</a><a class="btn navy" href="../contact/">Contact NSMG</a></div>
 </div>
</section>'''
person_ld = {'@context': 'https://schema.org', '@type': 'Person', '@id': ABOUT_URL + '#person', 'name': 'William J. Owens Jr.', 'honorificSuffix': 'DC, FSBT',
             'url': ABOUT_URL, 'sameAs': [LINKEDIN, YOUTUBE], 'jobTitle': 'President & CEO',
             'worksFor': {'@type': 'EducationalOrganization', '@id': SITE + '/#organization', 'name': ORG, 'url': SITE + '/'},
             'description': 'President & CEO of National Spine Management Group since 2020; 28 years treating spine injury in Buffalo; directs the Fellowship in Spine Management, the Spine Management Residency Program and the Advanced Imaging Certification.',
             'affiliation': [{'@type': 'CollegeOrUniversity', 'name': 'Parker University'}],
             'workLocation': {'@type': 'Place', 'address': {'@type': 'PostalAddress', 'addressLocality': 'Buffalo', 'addressRegion': 'NY', 'addressCountry': 'US'}},
             'knowsAbout': ['Spine injury', 'Spine imaging', 'Medico-legal consulting', 'Interprofessional spine management']}
about = page('about/index.html', 'William J. Owens Jr., DC, FSBT | About National Spine Management Group',
             'About Dr. William J. Owens Jr., DC, FSBT: President & CEO of National Spine Management Group, 28 years treating spine injury in Buffalo, and director of the Fellowship in Spine Management and the Advanced Imaging Certification.',
             about_body, [person_ld, *videos_ld(VIDEOS[:VIDEO_TEASER]), crumbs_ld([('Home', SITE + '/'), ('About', ABOUT_URL)])], 'about')

# ---------------------------------------------------------------- CONTACT
CONTACT_URL = SITE + '/contact/'
contact_body = f'''
<section class="hero band">
 <div class="wrap">
  <nav class="crumb" aria-label="Breadcrumb"><a href="../">Home</a> › Contact</nav>
  <h1>Contact National Spine Management Group</h1>
  <p class="lede">Questions about the Fellowship, the Advanced Imaging Certification, the National Conference or membership? Book a call or reach us directly.</p>
  <div class="btns"><a class="btn gold" href="{SCHED}">Book a Call</a></div>
 </div>
</section>

<section class="band tintband">
 <div class="wrap">
  <div class="how">
   <div><b>Phone</b><h3><a href="tel:{PHONE_TEL}">{PHONE}</a></h3><p>Call our team.</p></div>
   <div><b>Email</b><h3><a href="mailto:{EMAIL}">{EMAIL}</a></h3><p>We reply by email.</p></div>
   <div><b>Office</b><h3>{ADDR['street']}</h3><p>{ADDR['city']}, {ADDR['region']} {ADDR['zip']}</p></div>
  </div>
  <p class="note">Locations: Buffalo, NY and Lehi, UT.</p>
 </div>
</section>

<section class="band cta">
 <div class="wrap">
  <h2>Prefer to talk it through?</h2>
  <p>Book a call with our team at a time that suits you.</p>
  <div class="btns center"><a class="btn gold" href="{SCHED}">Book a Call</a><a class="btn navy" href="{LOGIN}">Member Login</a></div>
 </div>
</section>'''
contact_ld = {'@context': 'https://schema.org', '@type': 'ContactPage', 'url': CONTACT_URL, 'name': 'Contact National Spine Management Group',
              'mainEntity': {'@type': 'EducationalOrganization', '@id': SITE + '/#organization', 'name': ORG, 'url': SITE + '/', 'telephone': PHONE_TEL, 'email': EMAIL,
                             'address': {'@type': 'PostalAddress', 'streetAddress': ADDR['street'], 'addressLocality': ADDR['city'], 'addressRegion': ADDR['region'], 'postalCode': ADDR['zip'], 'addressCountry': 'US'},
                             'contactPoint': {'@type': 'ContactPoint', 'telephone': PHONE_TEL, 'email': EMAIL, 'contactType': 'customer service', 'areaServed': 'US'}}}
contact = page('contact/index.html', 'Contact | National Spine Management Group',
               'Contact National Spine Management Group: 1275 Main Street, Suite 110, Buffalo, NY 14209 · 716-228-3847. Offices in Buffalo, NY and Lehi, UT. Book a call with our team.',
               contact_body, [contact_ld, crumbs_ld([('Home', SITE + '/'), ('Contact', CONTACT_URL)])], 'contact')

# ---------------------------------------------------------------- VIDEOS PAGE
VIDEOS_URL = SITE + '/videos/'
videos_body = f'''
<section class="hero band">
 <div class="wrap">
  <nav class="crumb" aria-label="Breadcrumb"><a href="../">Home</a> › Videos</nav>
  <p class="kicker">Videos</p>
  <h1>Videos from Dr. Owens</h1>
  <p class="lede">Talks, interviews and Grand Rounds clips from Dr. William J. Owens Jr., DC, FSBT, President &amp; CEO of National Spine Management Group.</p>
  <div class="btns"><a class="btn gold" href="{YOUTUBE}" target="_blank" rel="noopener">Visit the YouTube channel<span class="sr-only"> (opens in a new tab)</span></a><a class="btn ghost" href="../live-ce/">Live sessions &amp; CE</a></div>
 </div>
</section>

<section class="band tintband" aria-label="All videos">
 <div class="wrap">
  {video_tiles('../', VIDEOS) if VIDEOS else '<p class="sub">New videos are on the way. In the meantime, visit the YouTube channel.</p>'}
  <p class="vid-note">{VIDEO_NOTE}</p>
  <p class="vid-more"><a href="{YOUTUBE}" target="_blank" rel="noopener">See every video on YouTube<span class="sr-only"> (opens in a new tab)</span> <span aria-hidden="true">→</span></a></p>
 </div>
</section>

<section class="band cta">
 <div class="wrap">
  <h2>Learn live with NSMG</h2>
  <p>Clinical Grand Rounds is free and open to all clinicians, with 1 CE hour.</p>
  <div class="btns center"><a class="btn gold" href="{LIVE_CAL}">See upcoming sessions &amp; register</a><a class="btn navy" href="{SCHED}">Schedule a Consultation</a></div>
 </div>
</section>'''
videos_page = page('videos/index.html', 'Videos from Dr. Owens | National Spine Management Group',
                   'Videos from Dr. William J. Owens Jr., DC, FSBT, of National Spine Management Group: talks, interviews and Clinical Grand Rounds clips on spine care.',
                   videos_body, [{'@context': 'https://schema.org', '@type': 'CollectionPage', 'name': 'Videos from Dr. Owens', 'url': VIDEOS_URL,
                                  'publisher': {'@id': SITE + '/#organization'}}, *videos_ld(VIDEOS),
                                 crumbs_ld([('Home', SITE + '/'), ('Videos', VIDEOS_URL)])], 'videos')

# ---------------------------------------------------------------- PRIVACY POLICY, TERMS OF SERVICE
# The legal text lives in _build/legal/<slug>.html (the page body only); the build adds the shared header and footer.
LEGAL = [('privacy-policy', 'Privacy Policy', 'How National Spine Management Group collects, uses and protects information, including mobile numbers and text message (SMS) consent.'),
         ('terms-of-service', 'Terms of Service', 'Terms of Service for National Spine Management Group, including the SMS Messaging Terms for NSMG text messages.')]
LEGAL_LASTMOD = '2026-12-23'
legal_pages = [(f'{slug}/index.html', page(f'{slug}/index.html', f'{name} | {ORG}', desc, open(os.path.join(HERE, 'legal', f'{slug}.html')).read().rstrip('\n'),
                                           [crumbs_ld([('Home', SITE + '/'), (name, f'{SITE}/{slug}/')])]))
               for slug, name, desc in LEGAL]

# ---------------------------------------------------------------- 404
nf_body = f'''
<section class="hero band">
 <div class="wrap">
  <p class="kicker">Page not found</p>
  <h1>We couldn't find that page</h1>
  <p class="lede">The page may have moved. These are the most-visited places on the NSMG site.</p>
  <div class="btns"><a class="btn gold" href="./">Go to the home page</a><a class="btn ghost" href="{PORTAL}">Visit the Member Portal</a><a class="btn ghost" href="{LOGIN}">Member Login</a></div>
 </div>
</section>

<section class="band tintband">
 <div class="wrap">
  <div class="pillars">
   <div><span class="tag">Certification</span><h3><a href="advanced-imaging-certification/">Advanced Imaging Certification</a></h3><p>An 18-module MRI curriculum for doctors of chiropractic.</p></div>
   <div><span class="tag">Fellowship</span><h3><a href="fellowship-in-spine-management/">Fellowship in Spine Management</a></h3><p>A two-year post-doctoral fellowship.</p></div>
   <div><span class="tag">Event</span><h3><a href="national-conference/">2027 National Conference</a></h3><p>March 5–7, 2027 · Fort Lauderdale, FL</p></div>
   <div><span class="tag">Contact</span><h3><a href="contact/">Contact NSMG</a></h3><p>{PHONE} · Book a call with our team.</p></div>
  </div>
 </div>
</section>'''
not_found = page('404.html', 'Page not found | National Spine Management Group',
                 'The page you were looking for could not be found on the National Spine Management Group site.', nf_body, [], '', not_found=True)

# ---------------------------------------------------------------- write
for p, s in [('index.html', home), ('advanced-imaging-certification/index.html', aic), ('fellowship-in-spine-management/index.html', fs),
             ('live-ce/index.html', live), ('national-conference/index.html', conf), ('about/index.html', about), ('contact/index.html', contact), ('videos/index.html', videos_page), ('404.html', not_found), *legal_pages]:
    os.makedirs(os.path.dirname(os.path.join(OUT, p)) or OUT, exist_ok=True)
    open(os.path.join(OUT, p), 'w').write(s)

VIDEO_LASTMOD = VIDEOS[0]['published'][:10] if VIDEOS else '2026-12-29'
LASTMOD = {'/': LIVE_DATA['generated'][:10], '/live-ce/': LIVE_DATA['generated'][:10], '/videos/': VIDEO_LASTMOD,
           '/privacy-policy/': LEGAL_LASTMOD, '/terms-of-service/': LEGAL_LASTMOD}
open(os.path.join(OUT, 'sitemap.xml'), 'w').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(
    f'  <url><loc>{SITE}{u}</loc><lastmod>{LASTMOD.get(u, "2026-11-27")}</lastmod></url>\n'
    for u in ['/', '/advanced-imaging-certification/', '/fellowship-in-spine-management/', '/live-ce/', '/videos/', '/national-conference/', '/about/', '/contact/',
              '/privacy-policy/', '/terms-of-service/']) + '</urlset>\n')

# Public video list for the NSMG Member Portal's "Videos from Dr. Owens" component (read in the browser;
# GitHub Pages serves it with Access-Control-Allow-Origin: *). Absolute URLs, newest first.
json.dump({'channel': YOUTUBE, 'page': SITE + '/videos/', 'note': VIDEO_NOTE,
           'videos': [{'id': v['id'], 'title': _vtitle(v), 'published': v['published'], 'date': _vdate(v),
                       'image': (SITE + '/' + v['image']) if v.get('image') else f'https://i.ytimg.com/vi/{v["id"]}/hqdefault.jpg'}
                      for v in VIDEOS]},
          open(os.path.join(OUT, 'videos.json'), 'w'), ensure_ascii=False, indent=1)

bots = ['GPTBot', 'OAI-SearchBot', 'ChatGPT-User', 'PerplexityBot', 'ClaudeBot', 'Claude-SearchBot', 'Google-Extended', 'Bingbot', 'Googlebot']
open(os.path.join(OUT, 'robots.txt'), 'w').write('# National Spine Management Group public site\n# All crawlers, including AI search and assistant crawlers, are welcome.\n\nUser-agent: *\nAllow: /\n\n' + ''.join(f'User-agent: {b}\nAllow: /\n\n' for b in bots) + f'Sitemap: {SITE}/sitemap.xml\n')

VIDEO_LLMS = ''.join(f'  - [{_vtitle(v)}](https://www.youtube.com/watch?v=' + v['id'] + f') ({_vdate(v)})\n' for v in VIDEOS)
open(os.path.join(OUT, 'llms.txt'), 'w').write(f'''# National Spine Management Group (NSMG)

> Leaders in Academic Spinal Care. The complete system for spine-focused chiropractic practice: clinical training, documentation that holds up to scrutiny, and referral relationships with attorneys and physicians, taught as one system by National Spine Management Group.

NSMG offers two post-doctoral programs for doctors of chiropractic. Members sign in to the NSMG Member Portal for courses, enrollment and purchases.

## Programs

- [Advanced Imaging Certification]({AIC_URL}): The Spine Management Pathway, an 18-module MRI curriculum for doctors of chiropractic built on case-based DICOM review, developed by NSMG in collaboration with Medality™. {TOTAL_H} CE hours across three six-module courses (Course I: Spine & Spinal Lesions, {C_H[0]} hours; Course II: Emergency & Brain Neuroimaging, {C_H[1]} hours; Course III: Neurovascular & Musculoskeletal, {C_H[2]} hours). Each module combines didactic lecture with DICOM review, a research review with a 350-word summary, and 5 MRI case submissions (90 cases in total). Approved for continuing education through the FCLB PACE program; NSMG is an FCLB PACE provider. Take all 18 modules at once or one course at a time.
- [Fellowship in Spine Management]({FS_URL}): A two-year post-doctoral fellowship. Year One is the Advanced Imaging Certification; Year Two is six interprofessional clinical rotations (Interventional Pain Management; MRI Physics & Neuroradiology; Orthopedic Extremity & Spine Surgery; Neurosurgery & Emergency Medicine; Family & Internal Medicine; Spine-Care Team Integration capstone), each one on-site day per week for six weeks, coordinated within the fellow's own community with the help of NSMG, with 30+ peer-reviewed articles per rotation. Credentials include a Fellowship Completion Certificate from NSMG and a qualification pathway toward FSBT Fellowship designation.

## Events

- [Live sessions & CE]({LIVE_URL}): Clinical Grand Rounds is free and open to all clinicians, held monthly (usually the 4th Tuesday), 7:00–8:00 PM Eastern on Zoom; 1 CE hour, earned by completing the survey and quiz after the session. The NSMG Weekly Webinar is on Tuesdays, 12:30–1:00 PM Eastern, for NSMG members. Live CE programs are listed on the same calendar. [See upcoming sessions and register]({LIVE_CAL}).
- [2027 NSMG National Conference]({CONF_URL}): March 5–7, 2027, Fort Lauderdale, FL. Friday meet-and-greet happy hour 4–6 PM, Saturday full-day session 8:30 AM–5 PM, Sunday morning session 9 AM–12 PM (Eastern). Open to members and non-member doctors. [Register]({CONF_REGISTER}).

## Videos

- [Videos from Dr. Owens]({VIDEOS_URL}): talks, interviews and Clinical Grand Rounds clips from Dr. William J. Owens Jr. on YouTube ({YOUTUBE}). For education only; not medical or legal advice.
{VIDEO_LLMS}
## About

- [William J. Owens Jr., DC, FSBT]({ABOUT_URL}): President & CEO of National Spine Management Group since 2020. 28 years treating spine injury in Buffalo; still practicing at Greater Buffalo Accident and Injury Chiropractic. Directs the Fellowship in Spine Management, the Spine Management Residency Program and the Advanced Imaging Certification. Adjunct faculty, Parker University MS in Interprofessional Spine Management; the only chiropractor to complete the Royal College of Physicians Certified Physician Educator Program. Medico-legal consulting and court testimony. Author of a 2026 peer-reviewed North American Spine Society Journal study and IEEE engineering-in-medicine papers. [LinkedIn]({LINKEDIN}).

## Links

- [Home]({SITE}/)
- [Contact]({CONTACT_URL})
- [Member Portal]({PORTAL})
- [Member Login]({LOGIN})
- [Schedule a consultation]({SCHED})

## Contact

National Spine Management Group, {ADDR['street']}, {ADDR['city']}, {ADDR['region']} {ADDR['zip']}. Phone {PHONE}. Email {EMAIL}. Locations: Buffalo, NY and Lehi, UT.
''')
print('written to', OUT, '| contact email', 'SET' if EMAIL != 'EMAIL-NOT-SET' else 'NOT SET (placeholder)')
