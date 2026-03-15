import requests
import json
import time
from datetime import datetime, date, timedelta
from flask import Flask, redirect, abort
from xml.etree.ElementTree import Element, SubElement, ElementTree

# ----------------------------
# CONFIG
# ----------------------------

SPORT_IDS = [1, 11, 12, 13, 14, 16]

OUTPUT_M3U = "baseball.m3u"
OUTPUT_XML = "baseball.xml"

OFF_AIR_STREAM = "http://streams/offair"

TEAM_STREAMS = {
    147: "http://streams/yes",
    111: "http://streams/nesn"
}

API_CACHE_TTL = 60

app = Flask(__name__)

# ----------------------------
# CACHE
# ----------------------------

api_cache = {}

def cached_get(url, params=None):

    key = f"{url}:{json.dumps(params, sort_keys=True)}"

    now = time.time()

    if key in api_cache:
        ts, data = api_cache[key]
        if now - ts < API_CACHE_TTL:
            return data

    r = requests.get(url, params=params)
    data = r.json()

    api_cache[key] = (now, data)

    return data

# ----------------------------
# TEAM LOADER
# ----------------------------

def load_all_teams():

    teams = []

    for sport in SPORT_IDS:

        url = "https://statsapi.mlb.com/api/v1/teams"

        data = cached_get(url, {"sportId": sport})

        for t in data["teams"]:

            slug = t["name"].lower().replace(" ", "-")

            teams.append({
                "id": t["id"],
                "name": t["name"],
                "slug": slug,
                "league": t["sport"]["name"],
                "sport_id": t["sport"]["id"]
            })

    return teams


TEAMS = load_all_teams()

TEAM_MAP = {t["slug"]: t for t in TEAMS}

# ----------------------------
# LIVE GAME DETECTION
# ----------------------------

def get_live_game(team_id, sport_id):

    today = datetime.utcnow().strftime("%Y-%m-%d")

    url = "https://statsapi.mlb.com/api/v1/schedule"

    data = cached_get(url, {
        "sportId": sport_id,
        "teamId": team_id,
        "date": today
    })

    if not data.get("dates"):
        return None

    games = data["dates"][0]["games"]

    for g in games:

        state = g["status"]["detailedState"]

        if state in [
            "Live",
            "In Progress",
            "Manager Challenge",
            "Delayed"
        ]:
            return g

    return None

# ----------------------------
# M3U GENERATOR
# ----------------------------

def build_m3u():

    lines = ["#EXTM3U"]

    for t in TEAMS:

        lines.append(
            f'#EXTINF:-1 tvg-id="{t["slug"]}" '
            f'tvg-name="{t["name"]}" '
            f'group-title="{t["league"]}",{t["name"]}'
        )

        lines.append(f"http://localhost:5000/team/{t['slug']}")

    with open(OUTPUT_M3U, "w") as f:
        f.write("\n".join(lines))

    print(f"M3U written: {OUTPUT_M3U}")

# ----------------------------
# XMLTV GENERATOR
# ----------------------------

def build_epg():

    tv = Element("tv")

    for t in TEAMS:

        ch = SubElement(tv, "channel", id=t["slug"])
        name = SubElement(ch, "display-name")
        name.text = t["name"]

    today = date.today()
    end = today + timedelta(days=7)

    for sport in SPORT_IDS:

        data = cached_get(
            "https://statsapi.mlb.com/api/v1/schedule",
            {
                "sportId": sport,
                "startDate": today.isoformat(),
                "endDate": end.isoformat()
            }
        )

        for d in data.get("dates", []):

            for game in d["games"]:

                start = game["gameDate"]

                home = game["teams"]["home"]["team"]["name"]
                away = game["teams"]["away"]["team"]["name"]

                channel = home.lower().replace(" ", "-")

                prog = SubElement(
                    tv,
                    "programme",
                    start=start.replace("-", "").replace(":", "").replace("Z", " +0000"),
                    stop=start.replace("-", "").replace(":", "").replace("Z", " +0000"),
                    channel=channel
                )

                title = SubElement(prog, "title")
                title.text = f"{away} vs {home}"

                cat = SubElement(prog, "category")
                cat.text = "Baseball"

    ElementTree(tv).write(OUTPUT_XML, encoding="utf-8")

    print(f"XMLTV written: {OUTPUT_XML}")

# ----------------------------
# FLASK ROUTES
# ----------------------------

@app.route("/team/<slug>")
def team_redirect(slug):

    team = TEAM_MAP.get(slug)

    if not team:
        abort(404)

    team_id = team["id"]
    sport_id = team["sport_id"]

    game = get_live_game(team_id, sport_id)

    if game:

        # stream = TEAM_STREAMS.get(
        #     team_id,
        #     f"http://streams/team/{team_id}"
        # )

        if sport_id == 1:
            stream = f"https://www.mlb.com/tv/g{game["gamePk"]}"
        else:
            stream = f"https://www.milb.com/live-stream-games/g{game["gamePk"]}"

        print(f"{team['name']} live → {stream}")

        return redirect(stream)

    print(f"{team['name']} off-air")

    return redirect(OFF_AIR_STREAM)


@app.route("/playlist.m3u")
def playlist():

    build_m3u()

    with open(OUTPUT_M3U) as f:
        return f.read(), 200, {"Content-Type": "audio/x-mpegurl"}


@app.route("/epg.xml")
def epg():

    build_epg()

    with open(OUTPUT_XML) as f:
        return f.read(), 200, {"Content-Type": "application/xml"}


@app.route("/")
def status():

    return {
        "status": "running",
        "teams_loaded": len(TEAMS),
        "cache_entries": len(api_cache)
    }

# ----------------------------
# START
# ----------------------------

if __name__ == "__main__":

    print("Loaded teams:", len(TEAMS))

    build_m3u()
    build_epg()

    app.run(host="0.0.0.0", port=5000)