# Daily GEX workbook refresh

Open `.research/gex-daily/Daily GEX.xlsx` in Excel. The report is rebuilt from
the professor's closing data, so no date inputs or macro runs are required.
Open the file again to see a replacement if it was already open at refresh time.
The separate `GEX_NN_Mac_Repair.xlsm` and its charts remain unchanged.

The first tab shows the source session, reported source time, refresh timestamp,
source age, key Gamma, and daily net GEX. **By Strike** starts with the nearest
strikes and has Excel filters. It includes call and put contract counts, open
interest, volume, OI-weighted gamma, and signed exposure. The two listed source
spreadsheets provide the individual contracts and expirations. Source CSVs and
the generated report stay in the ignored `.research` directory.

The daily GEX summary reproduces the professor's call-positive/put-negative
proxy (`gamma × open interest × 100 × underlying price`, divided by 1,000).
It excludes same-day expirations and zero IV or OI. Key Gamma uses the professor's
10-point bins and 6600–8940 profile range. The detail uses exact strikes and all
expirations in the supplied snapshot, so its unscaled totals use a different
universe. Neither view is live or an observation of dealer inventory. Nothing
here feeds the scanner, order system, or managed exits.

To refresh, find the latest completed session with both `L3_SPX_YYYYMMDD` and
`L3_SPXW_YYYYMMDD` in the professor's 2026 Level 3 SPX Drive folder. Use the
connected Drive account and list the folder directly. Export just that matched
pair as CSV to `.research/gex-daily/source/`; retain the original filenames.
Do not use guessed source links or combine sessions. If a newer session has
only one file, keep the newest complete pair. If the folder rolls into a new
year, identify the matching year subfolder under **Options - Level 3 SPX**.

Run `python3 scripts/build_daily_gex.py --source-date YYYY-MM-DD --spx-url
<SPX source URL> --spxw-url <SPXW source URL>` from the repository root. The
builder requires the bundled Codex workspace runtime (`load_workspace_dependencies`).
It rejects missing files, invalid numbers, mismatched dates or source times, and
duplicate contracts before replacing the report. No failed or older input should
replace the last usable workbook. The source date of the last successful build
is recorded in `.research/gex-daily/latest-date.txt`.

Run `python3 -m unittest discover -s scripts -p test_daily_gex.py` for checks.
The report was compared with the October 8 and November 9 reference calculations.
