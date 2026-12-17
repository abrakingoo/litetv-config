#!/usr/bin/env python3
"""Writes top10.json: this week's ten films and ten series for LiteTV's Top 10 rows.

The source is TMDB's weekly trending, keeping only titles already released and with a poster.
overrides.json edits it by hand:
  "pin":   TMDB ids placed first, in the order given (e.g. a title you want at no. 1)
  "block": TMDB ids never shown (e.g. a title with no working stream)

Each entry is written in TMDB's list-result shape, so the app shows the row without further
requests. The app ignores the file once it is more than 10 days old and asks TMDB itself.

Needs TMDB_KEY in the environment: a v3 API key or a v4 read-access token.
Usage: scripts/top10.py [output path, default top10.json]
"""
import datetime
import json
import os
import sys
import urllib.parse
import urllib.request

SIZE = 10
API = "https://api.themoviedb.org/3"
KEY = os.environ.get("TMDB_KEY", "").strip()
FIELDS = {
    "movie": ["id", "title", "original_title", "poster_path", "backdrop_path", "vote_average",
              "release_date", "overview", "genre_ids", "original_language"],
    "tv": ["id", "name", "original_name", "poster_path", "backdrop_path", "vote_average",
           "first_air_date", "overview", "genre_ids", "original_language"],
}


def get(path, **params):
    params["language"] = "en-US"
    headers = {"Accept": "application/json"}
    if KEY.startswith("eyJ"):  # v4 read-access token
        headers["Authorization"] = "Bearer " + KEY
    else:
        params["api_key"] = KEY
    url = API + path + "?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
        return json.load(r)


def trim(o, kind):
    if "genre_ids" not in o and "genres" in o:  # a details reply, from a pin
        o = dict(o, genre_ids=[g["id"] for g in o.get("genres", [])])
    return {k: o[k] for k in FIELDS[kind] if k in o}


def usable(o, kind, today):
    date = o.get("release_date" if kind == "movie" else "first_air_date") or ""
    return bool(o.get("poster_path")) and date != "" and date <= today


def top(kind, rules, today):
    block = set(rules.get("block", []))
    picked, seen = [], set()
    for tid in rules.get("pin", []):
        if tid in block or tid in seen:
            continue
        try:
            o = get(f"/{kind}/{tid}")
        except Exception as e:  # a bad id shouldn't sink the week's list
            print(f"pin {kind}/{tid} skipped: {e}", file=sys.stderr)
            continue
        if usable(o, kind, today):
            picked.append(trim(o, kind))
            seen.add(tid)
    page = 1
    while len(picked) < SIZE and page <= 5:
        for o in get(f"/trending/{kind}/week", page=page).get("results", []):
            if len(picked) >= SIZE:
                break
            if o["id"] in block or o["id"] in seen or not usable(o, kind, today):
                continue
            picked.append(trim(o, kind))
            seen.add(o["id"])
        page += 1
    return picked


def main():
    if not KEY:
        sys.exit("TMDB_KEY is not set")
    out = sys.argv[1] if len(sys.argv) > 1 else "top10.json"
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "..", "overrides.json")) as f:
        overrides = json.load(f)
    today = datetime.date.today().isoformat()
    doc = {
        "generated": today,
        "movies": top("movie", overrides.get("movies", {}), today),
        "series": top("tv", overrides.get("series", {}), today),
    }
    if len(doc["movies"]) < 5 or len(doc["series"]) < 5:
        sys.exit(f"too few titles ({len(doc['movies'])} films, {len(doc['series'])} series); not written")
    with open(out, "w") as f:
        json.dump(doc, f, indent=1, ensure_ascii=False)
        f.write("\n")
    for kind in ("movies", "series"):
        names = [o.get("title") or o.get("name") for o in doc[kind]]
        print(f"{kind}: " + ", ".join(names))


if __name__ == "__main__":
    main()
