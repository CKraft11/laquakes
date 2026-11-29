# LA Peak Shaking History

A static website showing, for any spot in the Los Angeles area, the strongest
estimated earthquake shaking on record since 1800:

- **Peak g**: peak ground acceleration (Boore et al. 2014, NGA-West2)
- **Impulse**: cumulative absolute velocity, CAV, in g·s (Campbell & Bozorgnia 2019),
  plus significant duration (Afshari & Stewart 2016)

Type an address, ZIP code, neighbourhood or city to jump to a spot, and see whether it has
ever been shaken harder than in the past 24 hours, 7 days or 30 days.

No build step and no server code: it's `index.html` plus two JSON files in `data/`.
When it's served from a normal domain, the page also fetches the latest earthquakes (M2.5+,
up to the minute) straight from USGS on load, and street addresses are looked up with
OpenStreetMap's Nominatim service (one request per search; their usage policy allows this for
light traffic). ZIP codes and place names are searched locally from `data/places.json`.

## Host it at laquakes.cadenkraft.com (GitHub Pages)

1. Create a new GitHub repository (for example `laquakes`) and push this folder to its `main` branch.
2. In the repository, go to **Settings → Pages** and set **Source** to **GitHub Actions**.
   The included workflow (`.github/workflows/deploy.yml`) deploys on every push and refreshes
   the earthquake catalog every Monday.
3. At your DNS provider for `cadenkraft.com`, add a record:

   | Type  | Name       | Value                     |
   |-------|------------|---------------------------|
   | CNAME | `laquakes` | `<your-github-username>.github.io` |

4. Back in **Settings → Pages**, enter `laquakes.cadenkraft.com` as the custom domain.
   When the DNS check passes, tick **Enforce HTTPS**. The `CNAME` file in this folder already
   names the domain.

DNS usually takes a few minutes, sometimes up to an hour.

### Other hosts

Any static host works. Upload the folder as is:

- **Cloudflare Pages**: create a project from the repo (no build command, output directory `/`),
  then add `laquakes.cadenkraft.com` under Custom domains.
- **Netlify**: drag the folder onto app.netlify.com/drop, then add the custom domain and a
  CNAME record `laquakes → <site-name>.netlify.app`.

These hosts won't run the weekly refresh workflow. Run `python3 scripts/update_data.py`
and redeploy when you want fresh data (the page tops up recent quakes live in the meantime).

## Run locally

```sh
python3 -m http.server 8000
# open http://localhost:8000
```

(Opening `index.html` directly from disk won't work: browsers block `fetch()` on `file://`.)

## Caveats

Values are median model estimates, not recordings; real shaking at one site is often half to
double. Deep-basin amplification and hanging-wall effects are not modelled. Pre-1932 events
come from damage reports and are approximate.
