# Framefinder

A local web app for finding films and series by title through TVMaze. It shows
the results in a responsive, cinema-inspired dark interface and stores searches
in `history.json`.

## Start the app

From the repository root, start the local server:

```powershell
python "tvmaze\app.py"
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000) in a browser. Enter any
title; the search checks TVMaze's catalogue without requiring a film or series
selection. Results include any available poster, TVMaze category, year, genres,
summary, and a link to the TVMaze page.

Each successful search is appended to `history.json` with a UTC timestamp,
title, and matching results. Existing history entries are preserved. Recent
searches appear in the app and can be clicked to search again.

## Test

Run the offline unit tests from the project directory:

```powershell
python -m unittest -v
```

The server uses only the Python standard library. Searching requires an
internet connection.
