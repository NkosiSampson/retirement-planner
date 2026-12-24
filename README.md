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

## Sources

Every rule in `retirement_core.py` has a comment with its source link and a short quote.
Links marked ✨ open the page with the quote highlighted (Chrome, Edge, Safari).
For the rest, open the link and press Ctrl+F (Cmd+F on Mac) to find the quote.

| Rule | Find this on the page |
|---|---|
| [Full retirement age is 67 if born 1960 or later](https://ssa.gov/OACT/quickcalc/earlyretire.html) | "1960 and later" |
| [Early claiming: -5/9% a month for the first 36 months](https://www.ssa.gov/OACT/quickcalc/early_late.html#:~:text=reduced%205%2F9%20of%20one%20percent%20for%20each%20month%20before%20normal%20retirement%20age) ✨ | "reduced 5/9 of one percent for each month before normal retirement age" |
| [Early claiming: -5/12% a month after 36 months](https://www.ssa.gov/OACT/quickcalc/early_late.html#:~:text=further%20reduced%205%2F12%20of%20one%20percent%20per%20month) ✨ | "further reduced 5/12 of one percent per month" |
| [Waiting past 67: +2/3% a month (8% a year)](https://www.ssa.gov/benefits/retirement/planner/delayret.html) | "2/3 of 1%" |
| [Delay credits stop at 70](https://www.ssa.gov/benefits/retirement/planner/delayret.html#:~:text=The%20benefit%20increase%20stops%20when%20you%20reach%20age%2070.) ✨ | "The benefit increase stops when you reach age 70." |
| [Earnings test limit $24,480 (2026)](https://www.ssa.gov/faqs/en/questions/KA-01921.html#:~:text=For%202026%20that%20limit%20is%20%2424%2C480.) ✨ | "For 2026 that limit is $24,480." |
| [$1 withheld for every $2 over the limit](https://www.ssa.gov/faqs/en/questions/KA-01921.html#:~:text=for%20every%20%242%20you%20earn%20above%20the%20annual%20limit) ✨ | "for every $2 you earn above the annual limit" |
| [Withheld benefits credited back at full retirement age](https://www.ssa.gov/benefits/retirement/planner/whileworking.html#:~:text=We%20will%20recalculate%20your%20benefit%20amount%20to%20give%20you%20credit%20for%20the%20months) ✨ | "We will recalculate your benefit amount to give you credit for the months" |
| [Social Security tax wage cap $184,500 (2026)](https://www.ssa.gov/news/en/cola/factsheets/2026.html) | "$184,500" |
| [Payroll tax 6.2% Social Security](https://www.ssa.gov/news/en/cola/factsheets/2026.html#:~:text=The%20Social%20Security%20portion%20%28OASDI%29%20is%206.2%20percent) ✨ | "The Social Security portion (OASDI) is 6.2 percent" |
| [Payroll tax 1.45% Medicare](https://www.ssa.gov/news/en/cola/factsheets/2026.html#:~:text=The%20Medicare%20portion%20%28HI%29%20is%201.45%20percent%20on%20all%20earnings.) ✨ | "The Medicare portion (HI) is 1.45 percent on all earnings." |
| [Federal brackets 2026 (top rate 37%)](https://www.irs.gov/newsroom/irs-releases-tax-inflation-adjustments-for-tax-year-2026-including-amendments-from-the-one-big-beautiful-bill#:~:text=the%20top%20tax%20rate%20remains%2037%25%20for%20individual%20single%20taxpayers) ✨ | "the top tax rate remains 37% for individual single taxpayers" |
| [Federal bracket example: 24% over $105,700](https://www.irs.gov/newsroom/irs-releases-tax-inflation-adjustments-for-tax-year-2026-including-amendments-from-the-one-big-beautiful-bill#:~:text=24%25%20for%20incomes%20over%20%24105%2C700) ✨ | "24% for incomes over $105,700" |
| [Federal standard deduction $16,100](https://www.irs.gov/newsroom/irs-releases-tax-inflation-adjustments-for-tax-year-2026-including-amendments-from-the-one-big-beautiful-bill#:~:text=the%20standard%20deduction%20rises%20to%20%2416%2C100%20for%20tax%20year%202026) ✨ | "the standard deduction rises to $16,100 for tax year 2026" |
| [Extra deduction at 65+: $2,050 (single)](https://www.irs.gov/node/168696#:~:text=%242%2C050%20for%20unmarried%20taxpayers) ✨ | "$2,050 for unmarried taxpayers" |
| [$6,000 senior deduction, 2025-2028](https://www.irs.gov/node/156821#:~:text=individuals%20age%2065%20and%20older%20may%20claim%20an%20additional%20%246%2C000%20deduction) ✨ | "individuals age 65 and older may claim an additional $6,000 deduction" |
| [Senior deduction phases out over $75,000](https://www.irs.gov/node/156821#:~:text=Phases%20out%20for%20taxpayers%20with%20modified%20adjusted%20gross%20income%20over%20%2475%2C000) ✨ | "Phases out for taxpayers with modified adjusted gross income over $75,000" |
| [Combined income = half of benefits + other income (SSA)](https://www.ssa.gov/benefits/retirement/planner/taxes.html#:~:text=combined%20income%20%2850%25%20of%20your%20benefit%20amount%20plus%20any%20other%20earned%20income%29) ✨ | "combined income (50% of your benefit amount plus any other earned income)" |
| [Same rule, IRS wording: all other income counts](https://www.irs.gov/publications/p915#:~:text=the%20total%20of%20one%2Dhalf%20of%20your%20benefits%20plus%20your%20other%20income) ✨ | "the total of one-half of your benefits plus your other income" |
| [Up to 50% of Social Security taxed at $25k-$34k](https://www.irs.gov/newsroom/irs-reminds-taxpayers-their-social-security-benefits-may-be-taxable#:~:text=with%20%2425%2C000%20to%20%2434%2C000%20income) ✨ | "with $25,000 to $34,000 income" |
| [Up to 85% of Social Security taxed over $34k](https://www.irs.gov/newsroom/irs-reminds-taxpayers-their-social-security-benefits-may-be-taxable#:~:text=with%20more%20than%20%2434%2C000%20income) ✨ | "with more than $34,000 income" |
| [California tax brackets (2025)](https://www.ftb.ca.gov/about-ftb/newsroom/tax-news/2025/10.html) | "$11,079" |
| [California standard deduction $5,706](https://www.ftb.ca.gov/about-ftb/newsroom/tax-news/2025/10.html) | "Standard deduction for single or married filing separate taxpayers" |
| [California personal exemption credit $153](https://www.ftb.ca.gov/forms/2025/2025-540-2ez-taxtable-single.pdf) | "$153 for your personal exemption credit" |
| [California doesn't tax Social Security](https://ota.ca.gov/wp-content/uploads/sites/54/2020/10/19054823_Swain_Opinion_100220Swm.pdf) | "social security benefits are excluded from California taxable income" |
| [Poverty line $15,650 (2025, 1 person)](https://aspe.hhs.gov/poverty/figures-fed-reg.shtml) | "$15,650" |
| [ACA subsidy schedule 2026 (pay up to 9.96% of income)](https://www.irs.gov/pub/irs-drop/rp-25-25.pdf) | "At least 300% but not more than 400%" |
| [No ACA subsidy above 400% of the poverty line](https://tax.thomsonreuters.com/news/premium-tax-credit-changes-ahead/#:~:text=Eligibility%20will%20be%20limited%20to%20taxpayers%20with%20incomes%20up%20to%20400%25%20FPL.) ✨ | "Eligibility will be limited to taxpayers with incomes up to 400% FPL." |
| [RMD = prior Dec 31 balance / life expectancy factor](https://www.irs.gov/retirement-plans/retirement-plan-and-ira-required-minimum-distributions-faqs#:~:text=dividing%20the%20prior%20December%2031%20balance) ✨ | "dividing the prior December 31 balance" |
| [RMD divisors: Pub 590-B, Appendix B, Table III](https://www.irs.gov/publications/p590b#:~:text=Appendix%20B.%20Uniform%20Lifetime%20Table) ✨ | "Appendix B. Uniform Lifetime Table" |
| [RMD starting age 75 (age only, not the divisors)](https://www.everycrsreport.com/files/2024-08-29_IF12750_c9f2f3ecf17271c511572ec3adcbd0bb8653fbe2.pdf) | "to 75 for individuals who turn age 73 after" |
| [Medicare surcharge (IRMAA) above $109,000](https://www.ssa.gov/benefits/medicare/medicare-premiums.html) | "$109,000" |
| [IRMAA uses income from two years earlier](https://www.ssa.gov/benefits/medicare/medicare-premiums.html#:~:text=this%20information%20is%20from%20a%20tax%20return%20filed%20in%202025%20for%20tax%20year%202024) ✨ | "this information is from a tax return filed in 2025 for tax year 2024" |
