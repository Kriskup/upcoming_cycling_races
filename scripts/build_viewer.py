#!/usr/bin/env python3
"""Build docs/race.json for the TRMNL race viewer from races.json.

Rules (America/New_York dates):
- A stage race under way shows TODAY's stage, with the stages still to come as the
  countdown. On a rest day it shows REST DAY and the next stage.
- Otherwise the next upcoming race is shown: the earliest start date. If two races
  start on the same day, the World Tour race is shown.
- If nothing is upcoming, the "MORE RACING TO COME" screen is shown.

Each race becomes one stage per calendar day from start to end, with empty
details. Days listed in "rest_days" are left out. Details entered in "stages"
override a day by its date. Any empty detail is reported as a warning.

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
DETAIL_FIELDS = ("start", "finish", "type", "km")


def expand_stages(r):
    start = date.fromisoformat(r["start"])
    end = date.fromisoformat(r.get("end", r["start"]))
    if end < start:
        raise ValueError(f"{r['name']}: end date is before start date")
    overrides = {date.fromisoformat(s["date"]): s for s in r.get("stages", [])}
    rest = {date.fromisoformat(d) for d in r.get("rest_days", [])}
    stages = []
    for i in range((end - start).days + 1):
        day = start + timedelta(days=i)
        if day in rest and day not in overrides:
            continue
        s = overrides.get(day, {})
        stages.append({
            "date": day,
            "start": s.get("start", ""),
            "finish": s.get("finish", ""),
            "type": s.get("type", ""),
            "km": s.get("km"),
            "gain": s.get("gain", 0),
        })
    for n, s in enumerate(stages, 1):
        s["stage"] = n
    return start, end, stages


def parse_races(data):
    races = []
    for r in data.get("races", []):
        start, end, stages = expand_stages(r)
        if not stages:
            raise ValueError(f"{r['name']} has no stages left after rest days")
        races.append({
            "name": r["name"],
            "series": r.get("series", "other"),
            "series_name": r.get("series_name"),
            "start": start,
            "end": end,
            "stages": stages,
        })
    return races


def banner(race):
    """Footer banner: the series name if given, otherwise year and race name."""
    return race["series_name"] or f"{race['start'].year} {race['name']}"


def missing(stage):
    return [f for f in DETAIL_FIELDS if stage[f] in ("", None)]


def fmt_range(start, end):
    if start == end:
        return f"{start.day} {start:%b}"
    if start.month == end.month:
        return f"{start.day}–{end.day} {start:%b}"
    return f"{start.day} {start:%b}–{end.day} {end:%b}"


def stage_fields(stage):
    """Template fields for one stage, using the names the TRMNL template reads."""
    km = stage["km"]
    return {
        "next_stage_no": stage["stage"],
        "next_start": stage["start"],
        "next_finish": stage["finish"],
        "next_date": f"{stage['date'].day} {stage['date']:%B}",
        "next_type": stage["type"],
        "next_km": f"{km} km" if km not in ("", None) else "",
        "next_gain": stage["gain"],
        "missing_details": missing(stage),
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
        "one_day": False,
        "gc": [],
    }


def pre_race_output(race, today):
    out = base_output(today)
    days = (race["start"] - today).days
    total_km = sum(s["km"] or 0 for s in race["stages"] if s["km"] not in ("", None))
    out.update({
        "pre_race": True,
        "race_title": f"{race['start'].year} {race['name']}",
        "race_year": str(race["start"].year),
        "days_to_start": days,
        "race_day_waiting": days == 0,
        "ov_date": fmt_range(race["start"], race["end"]),
        "ov_stages": len(race["stages"]),
        "ov_distance": f"{total_km:,.0f}",
        "feed_title": banner(race),
    })
    out["one_day"] = len(race["stages"]) == 1
    out["pre_headline"] = f"{race['name']} is coming".upper()
    out.update(stage_fields(race["stages"][0]))
    return out


def racing_output(race, stage, today, rest=False):
    """Racing view: today's stage, with the stages still to come as the countdown."""
    out = base_output(today)
    later = [st for st in race["stages"] if st["date"] > stage["date"]]
    to_go = len(later)
    out.update({
        "race_title": f"{race['start'].year} {race['name']}",
        "race_year": str(race["start"].year),
        "feed_title": banner(race),
        "ov_date": fmt_range(race["start"], race["end"]),
        "ov_stages": len(race["stages"]),
        "stage_tag": "TODAY'S STAGE",
        "winner_tag": "YESTERDAY'S STAGE WINNER",
        "stages_to_go": to_go,
        "countdown_label": "STAGE TO GO" if to_go == 1 else "STAGES TO GO",
    })
    if rest:
        out["rest_day"] = True
        out["rest_when"] = "TODAY"
        out["stage_tag"] = "NEXT STAGE"
        out["pre_headline"] = "REST DAY"
    else:
        out["pre_headline"] = f"STAGE {stage['stage']} TODAY"
    out.update(stage_fields(stage))
    return out


def build(races, today):
    tomorrow = today + timedelta(days=1)

    # 1. A stage race under way: today's stage. On a rest day, the next stage.
    for race in races:
        if len(race["stages"]) < 2 or not (race["start"] <= today <= race["end"]):
            continue
        today_stages = [st for st in race["stages"] if st["date"] == today]
        if today_stages:
            return racing_output(race, today_stages[0], today)
        later = [st for st in race["stages"] if st["date"] > today]
        if later:
            return racing_output(race, later[0], today, rest=True)

    # 2. Next upcoming race, World Tour first, then earliest start.
    upcoming = [r for r in races if r["start"] >= today]
    if upcoming:
        upcoming.sort(key=lambda r: (r["start"], 0 if r["series"] == "world_tour" else 1))
        return pre_race_output(upcoming[0], today)

    # 3. Nothing left to show.
    out = base_output(today)
    out["calendar_pending"] = True
    return out


def warnings(races):
    lines = []
    for r in races:
        gaps = [s for s in r["stages"] if missing(s)]
        if gaps:
            lines.append(
                f"{r['name']} ({r['start']}): {len(gaps)} of {len(r['stages'])} stages need details"
            )
    return lines


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--races", default=ROOT / "races.json", type=Path)
    parser.add_argument("--out", default=ROOT / "docs" / "race.json", type=Path)
    parser.add_argument("--today", type=date.fromisoformat)
    args = parser.parse_args()

    today = args.today or datetime.now(TZ).date()
    races = parse_races(json.loads(args.races.read_text(encoding="utf-8")))
    output = build(races, today)

    for line in warnings(races):
        print(f"::warning::{line}")

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(output, indent=2, ensure_ascii=False, default=str) + "\n", encoding="utf-8")
    print(f"Wrote {args.out} for {today}: {'pending' if output['calendar_pending'] else output['race_title']}")


if __name__ == "__main__":
    main()
