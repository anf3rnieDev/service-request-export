# Open Service Requests Export

A small command-line script for the operations team's daily list of open service requests. It reads a paginated mock `GET /requests` API: it starts at `/requests` and follows `next` until that is `null`. It keeps only records whose status is exactly `open`, removes duplicate ids, and writes `open_requests.csv` with the columns `id,title`.

## Requirements

- Python 3.8 or newer
- Standard library only, so there is nothing to install

## Run

```sh
python3 export_open_requests.py
cat open_requests.csv
```

Expected output:

```
id,title
R1,Check meter
R3,"Review pump, then log"
```

Options:

- `--output PATH`: write the CSV somewhere else (default: `open_requests.csv`)
- `--simulate-503`: make the mock API return HTTP 503 for `/requests?page=2`

## Checks

### Automated

```sh
python3 -m unittest -v
```

| Test | What it checks |
|---|---|
| `test_exports_expected_csv` | The output file matches the expected CSV exactly. |
| `test_page2_503_fails_and_keeps_existing_csv` | When page 2 returns 503, the exit code is `1` and the error names `/requests?page=2` and `503`. A CSV that already existed is unchanged. |
| `test_filter_open_unique` | `"Open"` and `" open"` are excluded. The first open occurrence of an id wins, even if the same id appeared earlier as closed. |

The tests write to a temporary directory and never touch `open_requests.csv`.

### Manual: page 2 returns HTTP 503

```sh
python3 export_open_requests.py                       # 1. create a good CSV
python3 export_open_requests.py --simulate-503; echo "exit=$?"   # 2. simulate failure
cat open_requests.csv                                 # 3. still the CSV from step 1
```

Expected results:

- Step 2 prints `Error: GET /requests?page=2 returned HTTP 503` to stderr, followed by `exit=1`.
- Step 3 shows the same three lines as step 1.

## Design notes

- **Exact status match.** Only `status == "open"` counts, so `"Open"` and `" open"` are excluded.
- **First open occurrence wins.** The status filter runs before duplicates are removed, so later duplicates are ignored (R1 keeps "Check meter"). Records stay in the order they were first seen.
- **Fetch everything, then write.** All pages are fetched before the output file is opened, so a failure on any page leaves an existing CSV untouched.
- **Correct quoting.** Python's `csv` module quotes titles that contain commas.

## AI usage
I used Claude Code for requirements analysis, implementation, and code review. One prompt I used was: "Review the implementation against the original assessment requirements. Identify any bugs, missing requirements, or unnecessary complexity. Do not modify anything yet." I decided to replace the temporary-file appraoch with the direct CSV writing to reduce unnecessary complexity and address the file permission issue. I verified the change by running the automated tests, simulating an HTTP 503 response on page 2, and comparing the SHA-256 checksums before and after the failure to confirm that the CSV remained unchanged.

