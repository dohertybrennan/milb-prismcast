# Baseball IPTV Service

A lightweight Python service that automatically generates **IPTV channels and EPG data for all MLB and MiLB teams** and dynamically redirects viewers to the correct stream when a game is live.

This project combines:

* **Flask API**
* **Automatic M3U playlist generation**
* **XMLTV EPG generation**
* **Live game detection**
* **Docker deployment**

The service queries the public baseball stats API to determine if a team currently has a **live game in progress** and then redirects the viewer to the correct stream. If no game is live, the viewer is redirected to an **off-air channel**.

---

# Features

* Automatically loads **all MLB and MiLB teams**
* Generates IPTV **M3U playlist (~150 channels)**
* Generates **XMLTV EPG data**
* Detects **live games**
* Redirects channels to **live stream or off-air slate**
* Built-in **API caching**
* Runs as a **single Python service**
* Easy **Docker deployment**

---

# Channel Flow

```
IPTV Player
     |
     v
http://server:5000/team/<team-slug>
     |
     v
Flask API checks schedule
     |
     +---- Live Game ----> Redirect to Live Stream
     |
     +---- No Game ------> Redirect to Off-Air Feed
```

Example channel URL:

```
http://server:5000/team/new-york-yankees
```

---

# Generated Channels

The service creates channels for every affiliated team:

| League   | Approx Teams |
| -------- | ------------ |
| MLB      | 30           |
| AAA      | 30           |
| AA       | 30           |
| High-A   | 30           |
| Single-A | 30           |
| Rookie   | ~15          |

Total channels generated:

```
~150 baseball teams
```

---

# Project Structure

```
baseball-tv/
│
├── baseball_tv_service.py
├── Dockerfile
├── requirements.txt
│
└── output/
    ├── baseball.m3u
    └── baseball.xml
```

---

# Configuration

Inside `baseball_tv_service.py`:

```python
OFF_AIR_STREAM = "http://streams/offair"

TEAM_STREAMS = {
    147: "http://streams/yes",
    111: "http://streams/nesn"
}
```

If a team is not listed in `TEAM_STREAMS`, the service falls back to:

```
http://streams/team/<team_id>
```

---

# Running Locally

Install dependencies:

```
pip install flask requests
```

Run the service:

```
python baseball_tv_service.py
```

Server will start on:

```
http://localhost:5000
```

---

# API Endpoints

## Status

```
GET /
```

Returns service status and team count.

---

## Playlist

```
GET /playlist.m3u
```

Returns the generated IPTV playlist.

Example:

```
#EXTINF:-1 tvg-id="new-york-yankees",New York Yankees
http://server:5000/team/new-york-yankees
```

---

## EPG

```
GET /epg.xml
```

Returns XMLTV guide data.

---

## Channel Redirect

```
GET /team/<team-slug>
```

Example:

```
/team/new-york-yankees
```

Returns a **302 redirect** to either:

```
Live stream
```

or

```
Off-air channel
```

---

# Docker Deployment

## Build Image

```
docker build -t baseball-tv .
```

## Run Container

```
docker run -d \
-p 5000:5000 \
--name baseball-tv \
baseball-tv
```

Server will be available at:

```
http://localhost:5000
```

---

# Docker Compose (Recommended)

Create `docker-compose.yml`:

```
version: "3"

services:
  baseball-tv:
    build: .
    container_name: baseball-tv
    ports:
      - "5000:5000"
    volumes:
      - ./output:/app/output
    restart: unless-stopped
```

Run:

```
docker compose up -d
```

---

# IPTV Client Setup

Playlist URL:

```
http://YOUR_SERVER:5000/playlist.m3u
```

EPG URL:

```
http://YOUR_SERVER:5000/epg.xml
```

Compatible with:

* TiviMate
* Jellyfin
* Emby
* Plex (via xTeVe)
* Kodi IPTV Simple

---

# Performance

The service uses **API caching** to reduce requests to the baseball stats API.

Default cache TTL:

```
60 seconds
```

This prevents excessive API calls when many clients tune the same channel.

---

# Future Enhancements

Possible improvements:

* Redis caching
* Pregame detection (start streams before first pitch)
* Automatic broadcast network detection
* Multiple sports support
* Scheduled EPG regeneration
* Inning-by-inning game status in XMLTV

---

# License

MIT License

---

# Contributing

Pull requests and improvements are welcome. Suggestions for additional sports integrations or IPTV enhancements are encouraged.
