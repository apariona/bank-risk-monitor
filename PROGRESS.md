# Progress

**Status: complete.** The app runs, the tests pass and all work is committed. Not pushed or deployed.

| Step | State |
|---|---|
| 1. API definitions and field checks | Done (`docs/data_dictionary.md`) |
| 2. Working version end to end | Done |
| 3. Full history, Q1 2004 to Q3 2026 | Done. Raw files are in `data/raw/`, outside git |
| 4. Development backtest, freeze, holdout | Done. Method frozen in `docs/method_freeze.json`; holdout run once |
| 5. App, tests, docs | Done |

## If you pick this up again

- Start with `README.md`, then `docs/DECISIONS.md`.
- **Do not edit** the `method:` section of `config.yaml`, anything in `sql/`, or `backtest.py`, `challenger.py`, `signals.py` and `holdout.py` in `src/bankrisk/`. The holdout stops running if they change, by design. For a genuine bug, log it and report both results.
- Edit `docs/templates/`, not `README.md`, `docs/FINAL_REPORT.md` or `docs/INTERVIEW_GUIDE.md`. Then run `python run.py report`.
- This is its own git repository. The folder above it is a different project.

## Left for the owner

- Review the five decisions listed in `docs/FINAL_REPORT.md`.
- Publish with `docs/DEPLOY.md`. The GitHub Actions workflow has not run on GitHub yet.
- Choose a licence, if wanted (D-028).
