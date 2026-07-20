# HTML Validation Bot

Validates every URL in `mea180526_latest.xlsx` against the W3C Nu HTML Checker
(same engine as validator.w3.org) and writes a STATUS column back to the file.

## Why you run this locally

The sandbox I was running in is firewalled — it can't reach
`meaaws.php-staging.com` or `validator.nu`. Your machine can. So you run the
script.

## Install (one time)

```
pip install requests openpyxl
```

Python 3.9+.

## Run

Put `validate_html.py` next to your Excel file, then:

```
python validate_html.py mea180526_latest.xlsx
```

Save a backup of the xlsx first — the script writes the STATUS column directly
into the same file.

### Test on a few rows first

```
python validate_html.py mea180526_latest.xlsx --start 1 --limit 5
```

### Resume after a crash

Just rerun the same command. Progress is saved to
`mea180526_latest_progress.jsonl` and already-validated rows are skipped.

To force a full re-run, delete that progress file (or pass `--no-resume`).

## What the STATUS column means

| Status                | Meaning                                                                 |
|-----------------------|-------------------------------------------------------------------------|
| `no errors`           | Validator returned zero errors of any kind                              |
| `only ignored errors` | Only the 3 bhashini script-tag attribute errors                         |
| `error found`         | At least one error other than the 3 ignored ones                        |
| `fetch failed`        | URL didn't respond, or validator.nu didn't respond                      |

Cells are color-coded: green / yellow / red / gray.

## Rules honored

- Sequential, one URL at a time.
- Only `error` level messages counted — warnings and info are ignored.
- The 3 ignored errors:
  - `initial_preferred_language` not allowed on element `script`
  - `translation-language-list` not allowed on element `script`
  - `language_order` not allowed on element `script`
  - These are ignored only when they're on a script tag whose `src` contains
    `translation-plugin.bhashini.co.in` (or when no `extract` is available,
    since the user confirmed these attribute names only appear on that tag).
- All rows processed regardless of `Remarks` value.

## Files written next to the xlsx

- `mea180526_latest.xlsx` — STATUS column added/updated
- `mea180526_latest_progress.jsonl` — append-only progress log with per-row
  status, error counts, fetch errors, and timing. Useful for debugging and
  resuming.

## Notes

- 843 URLs takes roughly 1–3 hours depending on the staging server and the
  W3C validator queue. You can leave it running.
- The script POSTs the *raw* HTML the server sent (same as `view-source:`).
  HTML validators check markup structure, which lives in the raw HTML — JS-
  rendered DOM is not what `view source` shows or what the validator
  validates.
- If you do need post-JS DOM validation later, swap `fetch_html` to use
  Playwright; everything else stays the same.
