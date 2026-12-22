#!/usr/bin/env python3
"""Check ADS-B sources for a real, timestamped aircraft position."""
from datetime import datetime, timezone
import json
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

OUTPUT = Path("docs/public/family-flight/data.json")
DATE = "2026-12-22"
CALLSIGN = "WMT6312"
SOURCES = [
    ("adsb.fi", "https://opendata.adsb.fi/api/v2/callsign/WMT6312"),
    ("adsb.lol", "https://api.adsb.lol/v2/callsign/WMT6312"),
]

def fetch(url):
    req=Request(url,headers={"User-Agent":"FamilyFlightTracker/1.0", "Accept":"application/json"})
    with urlopen(req, timeout=16) as r:
        return json.load(r)

def extract(data, now):
    planes=data.get("ac",[]) if isinstance(data,dict) else []
    for plane in planes:
        if str(plane.get("flight","")).strip().upper()!=CALLSIGN:
            continue
        lat,lon=plane.get("lat"),plane.get("lon")
        seen=plane.get("seen_pos")
        if not (isinstance(lat,(int,float)) and isinstance(lon,(int,float)) and 34<lat<56 and -11<lon<18 and isinstance(seen,(int,float)) and 0<=seen<=120):
            continue
        alt=plane.get("alt_baro")
        gs=plane.get("gs")
        track=plane.get("track")
        return {
            "lat":round(lat,6),"lon":round(lon,6),
            "altitude_ft":alt if isinstance(alt,(int,float)) else None,
            "on_ground":alt=="ground",
            "ground_speed_kt":round(gs,1) if isinstance(gs,(int,float)) else None,
            "track":round(track,1) if isinstance(track,(int,float)) else None,
            "position_time":datetime.fromtimestamp(now.timestamp()-seen,timezone.utc).isoformat().replace("+00:00","Z")
        }
    return None

def main():
    now=datetime.now(timezone.utc)
    if now.strftime("%Y-%m-%d") != DATE or not (6<=now.hour<=17):
        return
    try:
        old=json.loads(OUTPUT.read_text())
    except (OSError,ValueError):
        old={}
    prior=old.get("aircraft") if old.get("flight_date")==DATE else None
    current=None
    checked=False
    source=None
    for name,url in SOURCES:
        try:
            data=fetch(url)
            checked=True
            source=name
            current=extract(data,now)
            if current: break
        except (HTTPError,URLError,ValueError,TimeoutError,OSError) as exc:
            print(name, type(exc).__name__)
    payload={
        "flight_number":"W46312","flight_date":DATE,"callsign":CALLSIGN,
        "origin":"MAD","destination":"MXP",
        "checked_at":now.isoformat().replace("+00:00","Z"),
        "source":source,
        "data_status":"live" if current else ("no_signal" if checked else "source_error"),
        "aircraft":current or prior
    }
    OUTPUT.parent.mkdir(parents=True,exist_ok=True)
    OUTPUT.write_text(json.dumps(payload,indent=2)+"\n")
    print(payload["data_status"],payload["checked_at"])

if __name__=="__main__":
    main()
