# Verona in original language

A small static site listing every cinema screening in Verona that is **not** an Italian dub:
English audio, English subtitles, or Spanish original audio, with the other original-version
showings kept in a separate group.

**The page:** `index.html` — self-contained, data inlined, no build step to view it.
Films can be hidden with their **Hide** button; the choice is kept in the visitor's own browser
(`localStorage`) and undone from **Hidden films**.

## What it covers

Seven cinemas, read from their own listings only (never an aggregator — aggregators show
today only and miss UCI's English screenings entirely):

| Cinema | Source |
|---|---|
| UCI Cinemas Verona | JSON API — see [uci-api-notes.md](uci-api-notes.md) |
| Cinema Kappadue | cinemafiume.it programme page |
| Cinema Diamante | cinemafiume.it programme page |
| Cinema Fiume | cinemafiume.it programme page |
| Cinema Pindemonte | cinemafiume.it programme page |
| Multisala Rivoli | multisalarivoli.it home page + one page per film (18tickets) |
| The Space Cinema Verona (Sona) | thespacecinema.it JSON API, one call for every date |

Rivoli and The Space are *soft* sources: if one cannot be read, its last known showtimes
are carried forward and the rest of the update still publishes. UCI and the Fiume group
are hard sources: if one fails, nothing is published.

## What counts as a screening worth listing

A showtime is kept only when the cinema's own listing marks it, per showtime:

- **English audio**, any subtitles → *English audio*
- **any audio with English subtitles** → *English subtitles*
- **Spanish original audio** → *Spanish*
- any other original version → *Other original version*

No marker means an Italian dub and is dropped. A film's country of origin is never
treated as evidence on its own — only the marker on that specific showtime counts.

### The sources say different amounts

UCI labels each showtime with both audio and subtitle language, so those entries are
exact (`lang_source: "badge"`).

The Cinema Fiume group marks original-version slots with an asterisk (`21:00*`) and states
that subtitles are Italian, but **never names the audio language**. For those the audio is
inferred from the film's production country and director, and every screening records how
it was decided in its `lang_source` field, e.g.
`"inferred: production USA/G.B. 2026, director Martin McDonagh"`.

Multisala Rivoli lists each original-version screening as a film page of its own, labelled
`ORIG. VERSION` and stating `Lingua: INGLESE`, so those are exact too (`badge`).

The Space tags sessions `LINGUA ORIGINALE` without naming the language. Its audio is taken
from a source that states it for the same film (UCI or Rivoli), recorded as e.g.
`"same film listed with EN audio at UCI Cinemas Verona"`; with no such source it shows `?`.
The Space sits behind Cloudflare, which answers bursts of requests with HTTP 401, so the
builder makes a single call (it returns every date) and retries it with long pauses.
**Cloudflare refuses GitHub's runners outright (HTTP 403)**, so the scheduled workflow
cannot refresh The Space: its showtimes update only when `build/update.py` runs from a
home connection, and the workflow carries the last ones forward in between.

That home run is `build/mac-update.sh`, started daily at 09:30 by launchd
(`~/Library/LaunchAgents/local.veronavo.update.plist`; log in
`~/Library/Logs/veronavo-update.log`). It runs from its own clone,
`~/Library/Application Support/veronavo-runner`, not from this one: macOS won't let a
background job into ~/Downloads, and a clone outside it needs no permission. That clone
pulls before every run, so changes pushed from here reach it on its own. It does what the workflow does: rebuild, commit
and push if anything changed, and publish a release when showtimes changed. It skips
the run if the clone has uncommitted changes. To stop it:
`launchctl bootout gui/$(id -u)/local.veronavo.update`.

## Files

```
.github/workflows/         scheduled auto-update (daily)
index.html                 the site (generated; data inlined)
verona-vo-schedule.json    the data + source coverage
verona-vo-schedule.md      the same schedule as readable Markdown
posters/                   poster images, one per film
build/update.py            fetch → parse → diff → write everything
build/mac-update.sh        daily run from the Mac (launchd), for The Space
gen_site.py                verona-vo-schedule.json → index.html
gen_md.py                  verona-vo-schedule.json → verona-vo-schedule.md
uci-api-notes.md           how UCI's showtimes are actually obtained
```

## Updating

It updates itself. `.github/workflows/update-schedule.yml` runs daily at 05:20 UTC
(06:20/07:20 in Verona), rebuilds everything and commits only when the listings
actually changed. There is also a **Run workflow** button on the Actions tab for an
update on demand. Both sources are plain HTTP, so no browser is involved.

If a source cannot be read the run fails loudly and publishes nothing, rather than
quietly committing an emptied schedule.

When showtimes do appear or disappear, the run also publishes a **GitHub release**
whose notes spell out the change film by film — each new showtime with its date,
time, cinema, screen, price and buy link, and each showtime that is gone. Watch the
repository (**Watch → Custom → Releases**) to get that as an email; it only fires on
real changes, not on the quiet days.

To run it yourself:

```
python3 build/update.py
```

That refetches both sources, rebuilds the JSON, Markdown and `index.html`, downloads any
new posters and drops posters no longer referenced. It compares against the previous
`verona-vo-schedule.json`, so each screening keeps a `first_seen` date, newly appeared
showtimes are flagged `is_new`, and future showtimes that have disappeared are listed under
`removed_since_last_run`.

`python3 build/update.py --no-fetch` rebuilds from the cached scrape in `build/raw/`
(not committed) without touching the network.

## Trailers, and why there are no synopses

Each film links to a **YouTube search** for its exact title and year, not to a
specific video. Resolving a real trailer id means matching our film against a
third-party database, and that matching is what goes wrong: an attempt at it paired
*Scrooge: Gli spiriti del Natale* (2026, Ti West) with *Ebenezer* (1998, a Jack
Palance TV film) — same title family, wrong film. A search for the right title can't
be wrong about which film it means and never goes stale.

Synopses were dropped for the same reason. The only synopsis either source provides
is UCI's, in Italian, and pulling English ones meant the same fragile matching. The
poster, title, runtime, director and trailer carry the card without it.

## Caveats

- UCI's printed time is the **admission** time; the film starts about 25 minutes later
  (about 15 for alternative-content events). The site shows the printed time and says so.
- UCI, The Space and Rivoli sell tickets online. The Fiume houses are box office only.
- The Fiume programme runs several weeks further ahead than UCI's, so the far end of the
  schedule is Fiume-only. Coverage per source is printed at the bottom of the page.
- Always confirm on the cinema's own site before travelling.
