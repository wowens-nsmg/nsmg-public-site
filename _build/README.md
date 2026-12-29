# Build notes

The site is plain static HTML/CSS; GitHub Pages serves the files as they are, with no build step.
`build.py` regenerates the three pages, `sitemap.xml`, `robots.txt` and `llms.txt` from `data.json`,
which holds the course data copied from the NSMG Member Portal components (certData.js, fellowshipData.js).

    NSMG_CONTACT_EMAIL='address shown on the site' python3 _build/build.py

The contact email is read from the environment so it is never stored in the script.

## Monthly routine: live sessions and on demand

After creating the month's events in Appinium, run the refresh script, review, publish:

    NSMG_CONTACT_EMAIL='address shown on the site' _build/refresh-live.sh
    # review: python3 -m http.server, then http://localhost:8000/ and http://localhost:8000/live-ce/
    git add -A && git commit -m "Refresh live sessions and on demand" && git push

What the script does (it never commits or pushes, and only reads Salesforce):

- Reads nsmgprod with the sf CLI (SOQL SELECTs only): upcoming ILT sessions for ILT Events whose
  Series (`NSMG_Series__c`) is Grand Rounds, CE Live or Weekly Webinar, skipping cancelled, hidden or
  unpublished classes, with CE hours from `NSMG_CE_Hours__c`; and the 6 most recent active vILT learning
  plans (title, CE hours, description, thumbnail). `--org <alias>` reads another org.
- Rewrites `live.json` (past sessions dropped) and the thumbnails in `images/on-demand/`
  (resized copies, so no Salesforce links or Ids appear on the site), rebuilds the pages and shows the diff.
- Warns when there is no upcoming Grand Rounds, when an event has no CE hours, or when a course has
  no description.

On the site:

- "Up next — live" (home and Live & CE) shows each event's next session, up to 4 rows. Grand Rounds and
  CE Live have a Register button to the portal calendar; the Weekly Webinar shows "Members only · Join now"
  to General Membership. Sessions that end after the build are hidden in the browser, and the whole section
  is left out (or hidden) when nothing is upcoming, so re-run the script each month.
- "New on demand" shows the courses as members-only tiles with a "Join to watch" link to General Membership.
- JSON-LD: an EducationEvent for each Grand Rounds and CE Live session, and a Course for each on-demand
  course that has a description.

Course descriptions missing in Salesforce (or titles you want to reword) go in `on_demand_text.json`,
keyed by the course title the script prints; the script never overwrites that file:

    {"AI Enhancements to your EHR": {"description": "One sentence about the course."}}

You can also edit `live.json` by hand and run `python3 _build/build.py`. The Grand Rounds schedule wording
used across the site is `GR_WHEN` in `build.py`.

## Videos from Dr. Owens (daily, automatic)

The /videos/ page and the "Videos from Dr. Owens" rows on the home, Live & CE and About pages come from
`_build/videos.json`, which `_build/sync_videos.py` refreshes from the channel's public YouTube feed
(https://www.youtube.com/@DrWilliamOwens). The GitHub Action `.github/workflows/sync-videos.yml` runs it
every day and on demand (Actions tab > Sync YouTube videos > Run workflow); when the list changed it
rebuilds and commits to main, then asks GitHub Pages to publish. No secrets are used.

    python3 _build/sync_videos.py      # exit 0 = no change, 10 = changed, 75 = feed down (nothing changed)
    NSMG_CONTACT_EMAIL='address shown on the site' python3 _build/build.py

- Public videos only. The feed holds the 15 newest; older videos already saved are kept while YouTube
  still shows them publicly, and dropped once they are private or deleted.
- To keep a video off the site, add its id (the part after `watch?v=`) to `_build/videos_hide.json`,
  e.g. `["oUlR39yttcU"]`, then run the sync and build (or the Action).
- Thumbnails are saved to `images/videos/`. The player loads only when a visitor clicks, from
  youtube-nocookie.com, with referrerpolicy="strict-origin-when-cross-origin" (YouTube refuses to play
  without a referrer: Error 153). Without JavaScript each thumbnail is a plain link to YouTube.

## Privacy Policy and Terms of Service

Their text lives in `_build/legal/privacy-policy.html` and `_build/legal/terms-of-service.html` (page body only).
Edit those files, not the pages; the build adds the shared header and footer and lists both in sitemap.xml.
