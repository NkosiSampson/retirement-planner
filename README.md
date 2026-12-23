# When should I retire?

[![Open the app](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://when-to-retire.streamlit.app)

**Live app:** https://when-to-retire.streamlit.app

A Streamlit planner for the 62 / 65 / 67 / 70 question: Social Security claiming age,
403(b) withdrawals, federal and California taxes, the Social Security earnings test,
health insurance before Medicare, required withdrawals, and how long savings last.

All amounts are in today's dollars, using 2026 rules for a single filer in California.
It's a planning sketch, not tax or financial advice.

## Files

| File | What it is |
|---|---|
| `retirement_core.py` | The rules and the year-by-year simulation (no UI) |
| `streamlit_app.py` | The Streamlit app |
| `tests/test_core.py` | Checks of the rules against hand-worked numbers |

## Run it in PyCharm

1. **File > Open** and pick this folder.
2. When PyCharm offers to create a virtual environment from `requirements.txt`, accept.
   (Or: Settings > Project > Python Interpreter > Add Interpreter > Virtualenv,
   then run `pip install -r requirements-dev.txt` in PyCharm's terminal.)
3. Run the tests: right-click `tests` > **Run 'pytest in tests'**.
4. Run the app in PyCharm's terminal:

   ```
   streamlit run streamlit_app.py
   ```

## Key 2026 numbers used

- Full retirement age 67 (born 1960+). Claiming at 62 = 70% of the full benefit; at 70 = 124%.
- Earnings test: $24,480/yr; $1 withheld per $2 over, credited back at 67.
- Federal standard deduction $16,100 (single), +$2,050 at 65+, plus the $6,000 senior deduction through 2028.
- ACA subsidies end above 400% of the poverty line (~$62,600 for one person).
- Required minimum distributions start at 75 for people born 1960 or later.
