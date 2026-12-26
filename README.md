# upcoming_cycling_races

Makes the race feed for the TRMNL cycling viewer.

- `races.json`: the races to show. Edit this file.
- `scripts/build_viewer.py`: reads `races.json` and writes `docs/race.json`.
- `docs/race.json`: the feed TRMNL reads. Rebuilt by GitHub Actions every night.

## How races are listed

Each race has a name, a series, and a start and end date. One-day races use the
same date for both. Stage races get one stage per calendar day automatically.

```json
{"name": "Tour de France", "series": "world_tour", "start": "2027-07-02", "end": "2027-07-25"}
```

Use `series` `world_tour` for World Tour races, or `cyclocross` for cyclo-cross
rounds. The series only decides which race wins when two start on the same day.

## Filling in details

The script warns about any stage with empty details. Each warning appears in the
GitHub Actions log, and the feed lists the missing fields for the stage shown.

Add details for a day in the race's `stages` list, matched by date:

```json
{
  "name": "Tour de France",
  "series": "world_tour",
  "start": "2027-07-02",
  "end": "2027-07-25",
  "stages": [
    {"date": "2027-07-02", "start": "Edinburgh", "finish": "Edinburgh", "type": "Flat", "km": 184.9, "gain": 1984}
  ]
}
```

- `type`: as the template shows it, such as Flat, Hilly, Mountain, Time trial or Classic.
- `km` is a number. `gain` is metres of climbing, and can be left out.

Remove rest days with `rest_days`, a list of dates with no stage:

```json
"rest_days": ["2027-07-05", "2027-07-12"]
```

Stages are numbered in date order after rest days are removed.

## How the viewer picks what to show

1. During a stage race, it shows today's stage, with the stages still to come as the
   countdown. On a rest day, it shows REST DAY and the next stage.
2. Otherwise, it shows the next upcoming race by start date. If two races start on
   the same day, the World Tour race is shown.
3. If nothing is upcoming, it shows "more racing to come".

## Running it locally

```
python scripts/build_viewer.py
python scripts/build_viewer.py --today 2027-07-10   # test a specific date
```

## Setup

1. In the repo settings, open Pages and set the source to `main`, folder `/docs`.
2. The feed is at `https://kriskup.github.io/upcoming_cycling_races/race.json`.
3. Point the TRMNL plugin at that URL.

Results and standings are not in the feed yet. The viewer shows the race and
stage details only.
