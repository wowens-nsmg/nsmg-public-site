"""Refresh _build/videos.json (Dr. Owens's public YouTube videos) from the channel's public RSS feed.

    python3 _build/sync_videos.py          # then: python3 _build/build.py

- Reads https://www.youtube.com/feeds/videos.xml?channel_id=CHANNEL_ID (public; no API key or login).
  The feed lists public videos only, at most the 15 newest.
- Saves id, title and publish date, newest first. Videos already saved that have dropped off the
  feed (because it only holds 15) are kept, but each is checked with YouTube's public oEmbed endpoint
  and dropped once it is private or deleted. (Unlisted videos still answer oEmbed, so a video made
  unlisted stays listed until you add it to the hide list.)
- Thumbnails go to images/videos/<id>.jpg (YouTube's 480x360 "hqdefault"); thumbnails of videos
  no longer listed are deleted.
- Hide list: _build/videos_hide.json, a JSON list of video ids that never appear on the site.
- The feed often fails. Each request is retried; if the feed still fails, or returns nothing, the
  last good videos.json and thumbnails are kept untouched and the script exits with status 75.

Exit status: 0 = list unchanged, 10 = list changed (rebuild and commit), 75 = feed unavailable (nothing changed).
Standard library only, so it runs in GitHub Actions without installing anything.
"""
import json, os, ssl, sys, time, urllib.error, urllib.parse, urllib.request
import xml.etree.ElementTree as ET

CHANNEL_ID = 'UCJUTi5LYmDShF7mAEGtS8dw'
FEED = f'https://www.youtube.com/feeds/videos.xml?channel_id={CHANNEL_ID}'
HERE = os.path.dirname(os.path.abspath(__file__))
SITE_ROOT = os.environ.get('NSMG_SITE_OUT') or os.path.dirname(HERE)
OUT_FILE = os.path.join(HERE, 'videos.json')
HIDE_FILE = os.path.join(HERE, 'videos_hide.json')
IMG_DIR = os.path.join(SITE_ROOT, 'images', 'videos')
NS = {'a': 'http://www.w3.org/2005/Atom', 'yt': 'http://www.youtube.com/xml/schemas/2015'}
UA = {'User-Agent': 'nsmg-public-site-video-sync/1.0'}
TRIES, WAIT = 5, 10   # seconds between tries grow: 10, 20, 30, 40
# Certificates are always verified. Some macOS Python installs ship with an empty certificate store;
# then the system bundle (/etc/ssl/cert.pem) is used instead.
CTX = ssl.create_default_context()
if not CTX.cert_store_stats().get('x509_ca') and os.path.exists('/etc/ssl/cert.pem'):
    CTX.load_verify_locations('/etc/ssl/cert.pem')


def fetch(url, tries=TRIES):
    """Body of url, or None after all tries. A 401/403/404 is an answer, returned as (status, None)."""
    for n in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30, context=CTX) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            if e.code in (401, 403, 404):
                return e.code, None
        except (urllib.error.URLError, TimeoutError, OSError):
            pass
        if n < tries - 1:
            time.sleep(WAIT * (n + 1))
    return None, None


def parse_feed(body):
    root = ET.fromstring(body)
    out = []
    for e in root.findall('a:entry', NS):
        vid = (e.findtext('yt:videoId', '', NS) or '').strip()
        title = (e.findtext('a:title', '', NS) or '').strip()
        published = (e.findtext('a:published', '', NS) or '').strip()
        if vid and title and published:
            out.append({'id': vid, 'title': title, 'published': published})
    return out


def still_public(vid):
    """True if the video still plays for the public (oEmbed 200); None if YouTube could not be reached."""
    url = 'https://www.youtube.com/oembed?format=json&url=' + urllib.parse.quote(f'https://www.youtube.com/watch?v={vid}', safe='')
    status, _ = fetch(url, tries=3)
    if status is None:
        return None
    return status == 200


def main():
    old = json.load(open(OUT_FILE)) if os.path.exists(OUT_FILE) else {'videos': []}
    hide = set(json.load(open(HIDE_FILE))) if os.path.exists(HIDE_FILE) else set()

    status, body = fetch(FEED)
    feed = []
    if body:
        try:
            feed = parse_feed(body)
        except ET.ParseError:
            feed = []
    if not feed:
        print(f'Feed unavailable (status {status}); keeping the last good list of {len(old["videos"])} videos. Site not changed.')
        return 75

    by_id = {v['id']: v for v in feed}
    for v in old['videos']:                       # older videos that fell off the 15-item feed
        if v['id'] in by_id:
            continue
        ok = still_public(v['id'])
        if ok is False:
            print('dropped (no longer public):', v['id'], v['title'])
            continue
        by_id[v['id']] = v                        # public, or YouTube unreachable: keep it for now
    videos = sorted((v for v in by_id.values() if v['id'] not in hide), key=lambda v: v['published'], reverse=True)
    videos = [{'id': v['id'], 'title': v['title'], 'published': v['published'], 'image': f'images/videos/{v["id"]}.jpg'} for v in videos]

    os.makedirs(IMG_DIR, exist_ok=True)
    keep = set()
    for v in videos:
        path = os.path.join(SITE_ROOT, v['image'])
        keep.add(os.path.basename(path))
        if os.path.exists(path):
            continue
        st, img = fetch(f'https://i.ytimg.com/vi/{v["id"]}/hqdefault.jpg', tries=3)
        if img:
            open(path, 'wb').write(img)
        else:
            print('no thumbnail yet for', v['id'], '- the page shows a placeholder')
            v['image'] = ''
    for f in os.listdir(IMG_DIR):
        if f.endswith('.jpg') and f not in keep:
            os.remove(os.path.join(IMG_DIR, f))

    changed = [(v['id'], v['title'], v['published'], v['image']) for v in videos] != \
              [(v['id'], v['title'], v['published'], v.get('image', '')) for v in old['videos']]
    if changed:
        json.dump({'channel': f'https://www.youtube.com/channel/{CHANNEL_ID}', 'videos': videos},
                  open(OUT_FILE, 'w'), ensure_ascii=False, indent=1)
        open(OUT_FILE, 'a').write('\n')
    print(f'{len(videos)} videos ({len(hide)} hidden):', 'list changed' if changed else 'no change')
    return 10 if changed else 0


if __name__ == '__main__':
    sys.exit(main())
