#!/usr/bin/env python3
"""Build docs/race.json for the TRMNL race viewer from races.json.

Rules (America/New_York dates):
- A stage race that is under way shows TOMORROW's stage. If tomorrow is a rest day
  (no stage, but more stages later), it shows the rest-day view with the next stage.
- Otherwise the next upcoming race is shown. World Tour races come before other
  series; within a series the earliest start wins.
- If nothing is upcoming, the "MORE RACING TO COME" screen is shown.

Usage:
  python scripts/build_viewer.py                 # uses today's date in New York
  python scripts/build_viewer.py --today 2027-07-10
"""
import argparse
import json
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
TZ = ZoneInfo("America/New_York")
PRIORITY = {"world_tour": 0}  # any other series sorts after World Tour


def parse_races(data):
    races = []
    for r in data.get("races", []):
        start = date.fromisoformat(r["start"])
        end = date.fromisoformat(r.get("end", r["start"]))
        stages = sorted(r.get("stages", []), key=lambda s: s["date"])
        if not stages:
            raise ValueError(f"{r['name']} has no stages")
        races.append({
            "name": r["name"],
            "series": r.get("series", "other"),
            "start": start,
            "end": end,
            "stages": [
                {**s, "date": date.fromisoformat(s["date"])} for s in stages
            ],
        })
    return races


def fmt_range(start, end):
    if start == end:
        return f"{start.day} {start:%b}"
    if start.month == end.month:
        return f"{start.day}–{end.day} {start:%b}"
    return f"{start.day} {start:%b}–{end.day} {end:%b}"


def stage_fields(stage):
    """Template fields for one stage, using the names the TRMNL template reads."""
    return {
        "next_stage_no": stage["stage"],
        "next_start": stage["start"],
        "next_finish": stage["finish"],
        "next_date": f"{stage['date'].day} {stage['date']:%B}",
        "next_type": stage.get("type", ""),
        "next_km": f"{stage['km']} km" if stage.get("km") is not None else "",
        "next_gain": stage.get("gain", 0),
    }


def base_output(today):
    return {
        "calendar_pending": False,
        "pre_race": False,
        "race_over": False,
        "rest_day": False,
        "race_day_waiting": False,
        "race_title": "",
        "race_year": "",
        "pre_headline": "THE NEXT RACE IS COMING",
        "feed_title": "Cycling Race Tracker",
        "generated_for": today.isoformat(),
        "gc": [],
    }


def pre_race_output(race, today):
    out = base_output(today)
    days = (race["start"] - today).days
    total_km = sum(s.get("km") or 0 for s in race["stages"])
    first = race["stages"][0]
    out.update({
        "pre_race": True,
        "race_title": f"{race['start'].year} {race['name']}",
        "race_year": str(race["start"].year),
        "days_to_start": days,
        "race_day_waiting": days == 0,
        "ov_date": fmt_range(race["start"], race["end"]),
        "ov_stages": len(race["stages"]),
        "ov_distance": f"{total_km:,.0f}",
        "feed_title": race["name"],
    })
    out.update(stage_fields(first))
    return out


def racing_output(race, stage, today, rest=False):
    out = base_output(today)
    out.update({
        "race_title": f"{race['start'].year} {race['name']}",
        "race_year": str(race["start"].year),
        "feed_title": race["name"],
        "ov_date": fmt_range(race["start"], race["end"]),
        "ov_stages": len(race["stages"]),
        "stage_tag": "TOMORROW'S STAGE",
        "winner_tag": "YESTERDAY'S STAGE WINNER",
    })
    if rest:
        out["rest_day"] = True
        out["rest_when"] = "TOMORROW"
    out.update(stage_fields(stage))
    return out


def build(races, today):
    tomorrow = today + timedelta(days=1)

    # 1. A stage race under way: show tomorrow's stage, or the next stage after a rest day.
    for race in races:
        if len(race["stages"]) < 2 or not (race["start"] <= today <= race["end"]):
            continue
        tomorrow_stages = [s for s in race["stages"] if s["date"] == tomorrow]
        if tomorrow_stages:
            return racing_output(race, tomorrow_stages[0], today)
        later = [s for s in race["stages"] if s["date"] > tomorrow]
        if later:
            return racing_output(race, later[0], today, rest=True)

    # 2. Next upcoming race, World Tour first, then earliest start.
    upcoming = [r for r in races if r["start"] >= today]
    if upcoming:
        upcoming.sort(key=lambda r: (PRIORITY.get(r["series"], 1), r["start"]))
        return pre_race_output(upcoming[0], today)

    # 3. Nothing left to show.
    out = base_output(today)
    out["calendar_pending"] = True
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--races", default=ROOT / "races.json", type=Path)
    parser.add_argument("--out", default=ROOT / "docs" / "race.json", type=Path)
    parser.add_argument("--today", type=date.fromisoformat)
    args = parser.parse_args()

    today = args.today or datetime.now(TZ).date()
    races = parse_races(json.loads(args.races.read_text(encoding="utf-8")))
    output = build(races, today)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(output, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {args.out} for {today}: {'pending' if output['calendar_pending'] else output['race_title']}")


if __name__ == "__main__":
    main()
