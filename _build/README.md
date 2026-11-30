# Build notes

The site is plain static HTML/CSS; GitHub Pages serves the files as they are, with no build step.
`build.py` regenerates the three pages, `sitemap.xml`, `robots.txt` and `llms.txt` from `data.json`,
which holds the course data copied from the NSMG Member Portal components (certData.js, fellowshipData.js).

    NSMG_CONTACT_EMAIL='address shown on the site' python3 _build/build.py

The contact email is read from the environment so it is never stored in the script.

## Upcoming live sessions (monthly refresh)

The "Upcoming live sessions" section on the home page and the Live & CE page is built from
`live_sessions.json`. Refresh it from the NSMG org once a month, after next month's Grand Rounds
class is created and published in the portal:

    NSMG_CONTACT_EMAIL='address shown on the site' python3 _build/sync_live_sessions.py
    git add -A && git commit -m "Refresh live sessions" && git push

The script reads upcoming sessions (redwing__ILT_Session__c) for ILT Events whose `NSMG_Series__c`
is Grand Rounds, CE Live or Weekly Webinar (skipping cancelled, hidden or unpublished classes),
takes CE hours from `NSMG_CE_Hours__c`, rewrites `live_sessions.json` and rebuilds the pages.
It warns if there is no upcoming Grand Rounds or a Grand Rounds/CE event has no CE hours.
Options: `--org <alias>` (default nsmgprod), `--no-build` (data file only).
You can also edit `live_sessions.json` by hand and run `build.py`.
