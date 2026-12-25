# upcoming_cycling_races

Makes the race feed for the TRMNL cycling viewer.

- `races.json`: the list of races you want shown. Edit this file.
- `scripts/build_viewer.py`: reads `races.json` and writes `docs/race.json`.
- `docs/race.json`: the feed TRMNL reads. Rebuilt by GitHub Actions every night.

## Adding a race

Add an entry to `races.json`. Stage races list one entry per stage. One-day races
list a single stage.

```json
{
  "races": [
    {
      "name": "Tour de France",
      "series": "world_tour",
      "start": "2027-07-05",
      "end": "2027-07-27",
      "stages": [
        {"stage": 1, "date": "2027-07-05", "start": "Lille", "finish": "Lille", "type": "Flat", "km": 184.9, "gain": 1984}
      ]
    }
  ]
}
```

- `series`: `world_tour` takes priority over every other series. Use something
  like `cyclocross` for other series.
- `type`: stage type as the template shows it, such as Flat, Hilly, Mountain,
  Time trial or Classic.
- `km` and `gain` (metres of climbing) are numbers. Leave `gain` out if unknown.

The script shows, in this order:

1. A stage race under way: tomorrow's stage, or the next stage after a rest day.
2. Otherwise, the next upcoming race. World Tour first, then the earliest start.
3. Otherwise, a "more racing to come" screen.

## Running it locally

```
python scripts/build_viewer.py
python scripts/build_viewer.py --today 2027-07-10   # test a specific date
```

## Setup

1. In the repo settings, open Pages and set the source to `main`, folder `/docs`.
2. The feed is then at `https://kriskup.github.io/upcoming_cycling_races/race.json`.
3. Point the TRMNL plugin at that URL.

Results and standings are not in the feed yet. The viewer shows the race and
stage details only.
