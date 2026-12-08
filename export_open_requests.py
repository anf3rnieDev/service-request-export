"""Export open service requests from a paginated mock API to CSV.

Usage:
    python3 export_open_requests.py [--output PATH] [--simulate-503]
"""

import argparse
import csv
import sys

START_PATH = "/requests"

# Mock GET responses: path -> (HTTP status, JSON body).
MOCK_PAGES = {
    "/requests": (
        200,
        {
            "items": [
                {"id": "R1", "title": "Check meter", "status": "open"},
                {"id": "R2", "title": "Close ticket", "status": "closed"},
            ],
            "next": "/requests?page=2",
        },
    ),
    "/requests?page=2": (
        200,
        {
            "items": [
                {"id": "R1", "title": "Updated title", "status": "open"},
                {"id": "R3", "title": "Review pump, then log", "status": "open"},
            ],
            "next": None,
        },
    ),
}


class ApiError(Exception):
    """Raised when a page returns a non-200 status."""

    def __init__(self, path, status):
        super().__init__(f"GET {path} returned HTTP {status}")
        self.path = path
        self.status = status


def mock_get(path):
    """Return (status, body) for a path; unknown paths return 404."""
    return MOCK_PAGES.get(path, (404, None))


def failing_get(path):
    """Same as mock_get, but page 2 returns HTTP 503."""
    if path == "/requests?page=2":
        return 503, None
    return mock_get(path)


def fetch_all_items(get):
    """Follow `next` from START_PATH until null; raise ApiError on non-200."""
    items = []
    path = START_PATH
    while path:
        status, body = get(path)
        if status != 200:
            raise ApiError(path, status)
        items.extend(body["items"])
        path = body["next"]
    return items


def filter_open_unique(items):
    """Keep records with status exactly 'open', first occurrence per id, in order."""
    seen = set()
    result = []
    for item in items:
        if item["status"] != "open" or item["id"] in seen:
            continue
        seen.add(item["id"])
        result.append(item)
    return result


def write_csv(rows, path):
    """Write the id,title CSV. Called only after every page was fetched."""
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["id", "title"])
        for row in rows:
            writer.writerow([row["id"], row["title"]])


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Export open service requests from a paginated mock API to CSV."
    )
    parser.add_argument("--output", default="open_requests.csv", help="CSV output path")
    parser.add_argument(
        "--simulate-503", action="store_true", help="make page 2 return HTTP 503"
    )
    args = parser.parse_args(argv)

    get = failing_get if args.simulate_503 else mock_get
    try:
        items = fetch_all_items(get)
    except ApiError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    rows = filter_open_unique(items)
    write_csv(rows, args.output)
    print(f"Wrote {len(rows)} open requests to {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
