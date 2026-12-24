"""
Retirement rules and year-by-year simulation (no Streamlit code here, so it
can be imported and tested on its own).

Everything is in TODAY'S DOLLARS: the return you enter is a *real* return
(after inflation), and Social Security COLAs and tax brackets are assumed to
keep pace with inflation. Figures are 2026 rules for a single filer in
California. It is a planning sketch, not tax or financial advice.

How the pieces fit together:
    ss_factor()               -> how much Social Security you get at each claiming age
    bracket_tax()             -> runs income through a set of tax brackets
    taxable_social_security() -> how much of your Social Security the IRS taxes
    federal_tax()             -> federal income tax for one year
    california_tax()          -> California income tax for one year
    payroll_tax()             -> Social Security + Medicare tax taken from wages
    aca_net_premium()         -> Covered California premium after the subsidy
    simulate()                -> walks year by year from now to the end of the plan
    sustainable_spend()       -> the most you could spend each year without running out
"""

import math
import pandas as pd

# ---------------------------------------------------------------- constants
# Every number below has its source: a link, then a short quote you can find on
# that page. Links marked "(link highlights it)" jump to and highlight the quote
# in Chrome, Edge or Safari. For the others, press Ctrl+F (Cmd+F on a Mac) and
# paste the quote.

# Social Security
FRA = 67                      # full retirement age, born 1960 or later
#   https://ssa.gov/OACT/quickcalc/earlyretire.html
#   "1960 and later"  (Ctrl+F)
EARNINGS_TEST_LIMIT = 24_480  # 2026, under FRA all year: $1 withheld per $2 over
#   https://www.ssa.gov/faqs/en/questions/KA-01921.html#:~:text=For%202026%20that%20limit%20is%20%2424%2C480.
#   "For 2026 that limit is $24,480."  (link highlights it)
#   https://www.ssa.gov/faqs/en/questions/KA-01921.html#:~:text=for%20every%20%242%20you%20earn%20above%20the%20annual%20limit
#   "for every $2 you earn above the annual limit"  (link highlights it)
SS_WAGE_BASE = 184_500        # 2026 Social Security payroll-tax cap
#   https://www.ssa.gov/news/en/cola/factsheets/2026.html
#   "$184,500"  (Ctrl+F)

# Federal income tax, 2026, single filer: (top of bracket, rate)
# (Ctrl+F "for incomes over" on the page to see every bracket line)
#   https://www.irs.gov/newsroom/irs-releases-tax-inflation-adjustments-for-tax-year-2026-including-amendments-from-the-one-big-beautiful-bill#:~:text=the%20top%20tax%20rate%20remains%2037%25%20for%20individual%20single%20taxpayers
#   "the top tax rate remains 37% for individual single taxpayers"  (link highlights it)
#   https://www.irs.gov/newsroom/irs-releases-tax-inflation-adjustments-for-tax-year-2026-including-amendments-from-the-one-big-beautiful-bill#:~:text=24%25%20for%20incomes%20over%20%24105%2C700
#   "24% for incomes over $105,700"  (link highlights it)
FED_BRACKETS = [(12_400, .10), (50_400, .12), (105_700, .22), (201_775, .24),
                (256_225, .32), (640_600, .35), (math.inf, .37)]
FED_STD = 16_100              # standard deduction
#   https://www.irs.gov/newsroom/irs-releases-tax-inflation-adjustments-for-tax-year-2026-including-amendments-from-the-one-big-beautiful-bill#:~:text=the%20standard%20deduction%20rises%20to%20%2416%2C100%20for%20tax%20year%202026
#   "the standard deduction rises to $16,100 for tax year 2026"  (link highlights it)
FED_65_EXTRA = 2_050          # extra standard deduction at 65+
#   https://www.irs.gov/node/168696#:~:text=%242%2C050%20for%20unmarried%20taxpayers
#   "$2,050 for unmarried taxpayers"  (link highlights it)
# Temporary $6,000 senior deduction (2025-2028), shrinks by 6% of income over $75,000
#   https://www.irs.gov/node/156821#:~:text=individuals%20age%2065%20and%20older%20may%20claim%20an%20additional%20%246%2C000%20deduction
#   "individuals age 65 and older may claim an additional $6,000 deduction"  (link highlights it)
#   https://www.irs.gov/node/156821#:~:text=Phases%20out%20for%20taxpayers%20with%20modified%20adjusted%20gross%20income%20over%20%2475%2C000
#   "Phases out for taxpayers with modified adjusted gross income over $75,000"  (link highlights it)
SENIOR_BONUS, SENIOR_BONUS_PHASEOUT, SENIOR_BONUS_LAST_YEAR = 6_000, 75_000, 2028

# California income tax, single filer (2025 schedule): (top of bracket, rate)
#   https://www.ftb.ca.gov/about-ftb/newsroom/tax-news/2025/10.html
#   "$11,079"  (Ctrl+F)
CA_BRACKETS = [(11_079, .01), (26_264, .02), (41_452, .04), (57_542, .06),
               (72_724, .08), (371_479, .093), (445_771, .103), (742_953, .113),
               (math.inf, .123)]
CA_STD, CA_EXEMPT_CREDIT = 5_706, 153   # standard deduction, personal exemption credit
#   https://www.ftb.ca.gov/about-ftb/newsroom/tax-news/2025/10.html
#   "Standard deduction for single or married filing separate taxpayers"  (Ctrl+F)
#   https://www.ftb.ca.gov/forms/2025/2025-540-2ez-taxtable-single.pdf
#   "$153 for your personal exemption credit"  (Ctrl+F)

# Health insurance before 65
FPL_SINGLE = 15_650           # poverty line used for 2026 marketplace coverage (2025 guideline, 1 person)
#   https://aspe.hhs.gov/poverty/figures-fed-reg.shtml
#   "$15,650"  (Ctrl+F)
# 2026 ACA "applicable percentage" schedule: (top of income band as a multiple of
# the poverty line, % of income you pay at the bottom of the band, % at the top).
#   https://www.irs.gov/pub/irs-drop/rp-25-25.pdf
#   "At least 300% but not more than 400%"  (Ctrl+F)
# Above 4x the poverty line (400%) there is no subsidy: the "cliff" is back.
#   https://tax.thomsonreuters.com/news/premium-tax-credit-changes-ahead/#:~:text=Eligibility%20will%20be%20limited%20to%20taxpayers%20with%20incomes%20up%20to%20400%25%20FPL.
#   "Eligibility will be limited to taxpayers with incomes up to 400% FPL."  (link highlights it)
ACA_SCHEDULE = [(1.33, .0210, .0210), (1.50, .0314, .0419), (2.00, .0419, .0660),
                (2.50, .0660, .0844), (3.00, .0844, .0996), (4.00, .0996, .0996)]

# Required minimum distributions (RMDs)
# Each year's required withdrawal = last Dec 31 balance / the divisor for your age.
#   https://www.irs.gov/retirement-plans/retirement-plan-and-ira-required-minimum-distributions-faqs#:~:text=dividing%20the%20prior%20December%2031%20balance
#   "dividing the prior December 31 balance"  (link highlights it)
#
# Divisors: IRS Publication 590-B, Appendix B, Table III (Uniform Lifetime).
# The link jumps to the table; every age/divisor pair below is in it.
#   https://www.irs.gov/publications/p590b#:~:text=Appendix%20B.%20Uniform%20Lifetime%20Table
#   "Appendix B. Uniform Lifetime Table"  (link highlights it)
RMD_DIVISOR = {72: 27.4, 73: 26.5, 74: 25.5, 75: 24.6, 76: 23.7, 77: 22.9, 78: 22.0,
               79: 21.1, 80: 20.2, 81: 19.4, 82: 18.5, 83: 17.7, 84: 16.8, 85: 16.0,
               86: 15.2, 87: 14.4, 88: 13.7, 89: 12.9, 90: 12.2, 91: 11.5, 92: 10.8,
               93: 10.1, 94: 9.5, 95: 8.9, 96: 8.4, 97: 7.8, 98: 7.3, 99: 6.8, 100: 6.4,
               101: 6.0, 102: 5.6, 103: 5.2, 104: 4.9, 105: 4.6, 106: 4.3, 107: 4.1,
               108: 3.9, 109: 3.7, 110: 3.5, 111: 3.4, 112: 3.3, 113: 3.1, 114: 3.0,
               115: 2.9, 116: 2.8, 117: 2.7, 118: 2.5, 119: 2.3}
RMD_DIVISOR_120_PLUS = 2.0    # "120 and over" row of the same table
#
# Starting AGE (not the divisors): 75 if born in 1960 or later, because those
# people turn 73 after 2032. Source is a Congressional Research Service report:
#   https://www.everycrsreport.com/files/2024-08-29_IF12750_c9f2f3ecf17271c511572ec3adcbd0bb8653fbe2.pdf
#   "to 75 for individuals who turn age 73 after"  (Ctrl+F)

# Medicare surcharge (IRMAA) starts above this income, looked at 2 years back
#   https://www.ssa.gov/benefits/medicare/medicare-premiums.html
#   "$109,000"  (Ctrl+F)
#   https://www.ssa.gov/benefits/medicare/medicare-premiums.html#:~:text=this%20information%20is%20from%20a%20tax%20return%20filed%20in%202025%20for%20tax%20year%202024
#   "this information is from a tax return filed in 2025 for tax year 2024"  (link highlights it)
IRMAA_THRESHOLD = 109_000


# ---------------------------------------------------------------- rules
def ss_factor(claim_age: float) -> float:
    """Share of the full-retirement-age benefit you get when claiming at this age."""
    # How many months before (negative) or after (positive) 67 you claim
    months = round((claim_age - FRA) * 12)
    if months < 0:
        early = -months
        # Claiming early: -5/9% a month for the first 36 months,
        # then -5/12% a month after that. At 62 (60 months early) that's -30%.
        #   https://www.ssa.gov/OACT/quickcalc/early_late.html#:~:text=reduced%205%2F9%20of%20one%20percent%20for%20each%20month%20before%20normal%20retirement%20age
        #   "reduced 5/9 of one percent for each month before normal retirement age"  (link highlights it)
        #   https://www.ssa.gov/OACT/quickcalc/early_late.html#:~:text=further%20reduced%205%2F12%20of%20one%20percent%20per%20month
        #   "further reduced 5/12 of one percent per month"  (link highlights it)
        return 1 - (min(early, 36) * 5 / 900 + max(early - 36, 0) * 5 / 1200)
    return 1 + months * (2 / 300)   # +8% a year up to 70
    # Source for the +2/3% a month (8% a year), which stops at 70:
    #   https://www.ssa.gov/benefits/retirement/planner/delayret.html
    #   "2/3 of 1%"  (Ctrl+F)
    #   https://www.ssa.gov/benefits/retirement/planner/delayret.html#:~:text=The%20benefit%20increase%20stops%20when%20you%20reach%20age%2070.
    #   "The benefit increase stops when you reach age 70."  (link highlights it)


def bracket_tax(income: float, brackets) -> float:
    """Tax owed on `income` using progressive brackets [(top of bracket, rate), ...]."""
    # Each slice of income is taxed only at its own bracket's rate:
    # e.g. the first $12,400 at 10%, the next slice at 12%, and so on.
    tax, lower = 0.0, 0.0
    for upper, rate in brackets:
        if income <= lower:          # no income left to tax in higher brackets
            break
        tax += (min(income, upper) - lower) * rate
        lower = upper
    return tax


def taxable_social_security(other_income: float, ss: float) -> float:
    """How many dollars of Social Security the IRS counts as taxable income."""
    # "Provisional income" (SSA calls it "combined income") = your other income
    # + half your Social Security. SSA's page says "earned income", but the IRS
    # rule counts ALL other income, including 403(b) withdrawals, so this uses that.
    # (Also counts tax-exempt interest, which this app doesn't ask for.)
    #   https://www.ssa.gov/benefits/retirement/planner/taxes.html#:~:text=combined%20income%20%2850%25%20of%20your%20benefit%20amount%20plus%20any%20other%20earned%20income%29
    #   "combined income (50% of your benefit amount plus any other earned income)"  (link highlights it)
    #   https://www.irs.gov/publications/p915#:~:text=the%20total%20of%20one%2Dhalf%20of%20your%20benefits%20plus%20your%20other%20income
    #   "the total of one-half of your benefits plus your other income"  (link highlights it)
    prov = other_income + 0.5 * ss
    if prov <= 25_000:               # under $25k: none of it is taxed
        return 0.0
    if prov <= 34_000:               # $25k-$34k: up to 50% is taxed
        #   https://www.irs.gov/newsroom/irs-reminds-taxpayers-their-social-security-benefits-may-be-taxable#:~:text=with%20%2425%2C000%20to%20%2434%2C000%20income
        #   "with $25,000 to $34,000 income"  (link highlights it)
        return min(0.5 * ss, 0.5 * (prov - 25_000))
    # Over $34k: up to 85% is taxed (never more than 85%)
    #   https://www.irs.gov/newsroom/irs-reminds-taxpayers-their-social-security-benefits-may-be-taxable#:~:text=with%20more%20than%20%2434%2C000%20income
    #   "with more than $34,000 income"  (link highlights it)
    return min(0.85 * ss, 0.85 * (prov - 34_000) + min(0.5 * ss, 4_500))


def federal_tax(ordinary: float, ss: float, age: int, year: int):
    """Federal income tax for one year. Returns (tax, taxable Social Security).

    ordinary = wages + 403(b) withdrawals - 403(b) contributions
    ss       = Social Security actually received that year
    """
    taxable_ss = taxable_social_security(ordinary, ss)
    agi = ordinary + taxable_ss                  # adjusted gross income
    ded = FED_STD
    if age >= 65:
        ded += FED_65_EXTRA                      # extra deduction for 65+
        if year <= SENIOR_BONUS_LAST_YEAR:       # temporary senior deduction, 2025-2028
            ded += max(0.0, SENIOR_BONUS - 0.06 * max(0.0, agi - SENIOR_BONUS_PHASEOUT))
    return bracket_tax(max(0.0, agi - ded), FED_BRACKETS), taxable_ss


def california_tax(ordinary: float) -> float:
    """California income tax for one year (ordinary income only)."""
    # California does not tax Social Security, so it's left out entirely.
    #   https://ota.ca.gov/wp-content/uploads/sites/54/2020/10/19054823_Swain_Opinion_100220Swm.pdf
    #   "social security benefits are excluded from California taxable income"  (Ctrl+F)
    return max(0.0, bracket_tax(max(0.0, ordinary - CA_STD), CA_BRACKETS) - CA_EXEMPT_CREDIT)


def payroll_tax(wages: float, pays_ss: bool) -> float:
    """Payroll (FICA) tax on wages: 6.2% Social Security (up to the cap) + 1.45% Medicare."""
    # 403(b) contributions do NOT reduce payroll tax, so this uses full wages.
    # pays_ss=False is for jobs covered by a pension (e.g. CalSTRS) instead of Social Security.
    #   https://www.ssa.gov/news/en/cola/factsheets/2026.html#:~:text=The%20Social%20Security%20portion%20%28OASDI%29%20is%206.2%20percent
    #   "The Social Security portion (OASDI) is 6.2 percent"  (link highlights it)
    #   https://www.ssa.gov/news/en/cola/factsheets/2026.html#:~:text=The%20Medicare%20portion%20%28HI%29%20is%201.45%20percent%20on%20all%20earnings.
    #   "The Medicare portion (HI) is 1.45 percent on all earnings."  (link highlights it)
    return (0.062 * min(wages, SS_WAGE_BASE) if pays_ss else 0.0) + 0.0145 * wages


def aca_net_premium(full_premium: float, magi: float) -> float:
    """What you'd pay per year for Covered California after the premium subsidy.

    full_premium = full-price yearly premium for the benchmark silver plan
    magi         = that year's income, counting ALL Social Security
    """
    ratio = magi / FPL_SINGLE                    # income as a multiple of the poverty line
    if ratio > 4.0:                              # over 400%: the cliff, no subsidy at all
        return full_premium
    # Find your income band and the share of income you're expected to pay,
    # sliding smoothly from the bottom of the band to the top.
    lo = 0.0
    pct = ACA_SCHEDULE[-1][2]
    for hi, p_lo, p_hi in ACA_SCHEDULE:
        if ratio <= hi:
            pct = p_lo + (p_hi - p_lo) * max(0.0, ratio - lo) / (hi - lo)
            break
        lo = hi
    # You pay that share of income, or the full price if that's cheaper.
    return min(full_premium, pct * magi)


# ---------------------------------------------------------------- simulation
def simulate(p: dict, retire_age: int, claim_age: int, ret_spend: float | None = None):
    """Walk through the plan one year at a time, from your current age to plan_age.

    p          = all the inputs from the sidebar (salary, balances, spending, ...)
    retire_age = age you stop full-time work
    claim_age  = age you start Social Security
    ret_spend  = optional yearly retirement spending; overrides spend_now x ret_pct
                 (used by sustainable_spend to test different spending levels)

    Returns (table of every year, age savings run out or None, final monthly Social Security).
    """
    # --- starting point
    pia = p["ss62"] / ss_factor(62)            # benefit at full retirement age, worked back from the age-62 amount
    bal403, sav = float(p["b403"]), float(p["savings"])
    r = p["real_return"]
    ss_monthly, withheld_months, recomputed = 0.0, 0.0, False
    base_ret_spend = ret_spend if ret_spend is not None else p["spend_now"] * p["ret_pct"]
    rows, broke_age = [], None

    for i in range(p["plan_age"] - p["age"] + 1):
        age, year = p["age"] + i, p["start_year"] + i

        # --- work and wages this year
        working = age < retire_age
        if working:
            wages = p["salary"]
        elif age < p["pt_until"]:
            wages = p["pt_wages"]                # part-time after retiring (often 0)
        else:
            wages = 0.0
        contrib = min(p["contrib"], wages) if working else 0.0   # 403(b) contributions only while working full-time

        # --- Social Security, with the earnings test and its give-back at FRA
        ss_paid = withheld = 0.0
        if age >= claim_age:
            if ss_monthly == 0:                  # first year of benefits
                ss_monthly = pia * ss_factor(claim_age)
            # At 67, Social Security credits back months it withheld by raising your check,
            # as if you had claimed that many months later.
            #   https://www.ssa.gov/benefits/retirement/planner/whileworking.html#:~:text=We%20will%20recalculate%20your%20benefit%20amount%20to%20give%20you%20credit%20for%20the%20months
            #   "We will recalculate your benefit amount to give you credit for the months"  (link highlights it)
            if age >= FRA and withheld_months > 0 and not recomputed:
                ss_monthly = pia * ss_factor(min(FRA, claim_age + withheld_months / 12))
                recomputed = True
            ss_annual = ss_monthly * 12
            if age < FRA:
                # Earnings test: $1 held back for every $2 of wages over the limit
                withheld = min(ss_annual, max(0.0, (wages - EARNINGS_TEST_LIMIT) / 2))
                withheld_months += withheld / ss_monthly
            ss_paid = ss_annual - withheld

        # --- spending: today's level while working, the retirement level after,
        #     and a lower level once you reach late_age ("slow-go" years)
        if working:
            spend = p["spend_now"]
        else:
            spend = base_ret_spend * (p["late_factor"] if age >= p["late_age"] else 1.0)

        # --- required minimum distribution from the 403(b), if you're old enough
        rmd = bal403 / RMD_DIVISOR.get(age, RMD_DIVISOR_120_PLUS) if age >= p["rmd_age"] else 0.0
        fica = payroll_tax(wages, p["pays_ss_tax"])

        def outcome(w):
            """Cash left over this year if you withdraw `w` from the 403(b).

            Negative means you're short. Taxes and health premiums change with w,
            which is why this is recalculated for each possible withdrawal.
            """
            ordinary = wages - contrib + w       # income subject to income tax
            fed, taxable_ss = federal_tax(ordinary, ss_paid, age, year)
            ca = california_tax(ordinary)
            magi = ordinary + ss_paid            # ACA/IRMAA MAGI counts all Social Security
            if working and p["employer_health"]:
                health = 0.0                     # covered by the employer
            elif age < 65:                       # the gap before Medicare: Covered California
                prem = p["mkt_premium"] * 12
                health = (aca_net_premium(prem, magi) if p["use_aca"] else prem) + p["oop"]
            else:                                # 65+: Medicare
                health = p["medicare_monthly"] * 12 + p["oop"]
            net = wages - contrib + ss_paid + w - fed - ca - fica - spend - health
            return net, fed, ca, health, magi

        # --- decide how much to withdraw
        # Start with just the required withdrawal (0 before RMD age).
        w = min(rmd, bal403)
        net, *_ = outcome(w)
        from_sav = shortfall = 0.0
        if net < 0:
            # Short this year: use other (already-taxed) savings first...
            from_sav = min(sav, -net)
            sav -= from_sav
            if outcome(bal403)[0] + from_sav < 0:
                # ...and even emptying the 403(b) isn't enough: savings have run out.
                w = bal403
                shortfall = -(outcome(w)[0] + from_sav)
            elif outcome(w)[0] + from_sav < 0:
                # ...then find the smallest 403(b) withdrawal that covers the rest,
                # including the extra tax that withdrawal creates (binary search).
                lo, hi = w, bal403
                for _ in range(45):
                    mid = (lo + hi) / 2
                    if outcome(mid)[0] + from_sav >= 0:
                        hi = mid
                    else:
                        lo = mid
                w = hi
        net, fed, ca, health, magi = outcome(w)
        # Anything left over (e.g. while working, or from a large RMD) goes into savings.
        surplus = max(0.0, net + from_sav)
        sav += surplus

        if shortfall > 1 and broke_age is None:  # first year you couldn't cover spending
            broke_age = age

        # --- grow both accounts by the after-inflation return for the year
        bal403 = max(0.0, (bal403 - w + contrib) * (1 + r))
        sav = max(0.0, sav * (1 + r))

        # --- record the year (these become the columns of the year-by-year table)
        rows.append(dict(Age=age, Year=year, Working="Full-time" if working else ("Part-time" if wages else "Retired"),
                         Wages=wages, **{"403(b) in": contrib, "Social Security": ss_paid,
                                         "SS withheld": withheld, "403(b) out": w,
                                         "From savings": from_sav, "Federal tax": fed,
                                         "CA tax": ca, "Payroll tax": fica, "Health": health,
                                         "Spending": spend, "Saved": surplus, "Shortfall": shortfall,
                                         "MAGI": magi, "403(b) balance": bal403,
                                         "Savings balance": sav, "Total": bal403 + sav}))
    df = pd.DataFrame(rows)
    # IRMAA: Medicare premiums at 65+ are based on income from two years earlier,
    # so flag any year 65+ where income two rows up was over the threshold.
    df["IRMAA risk"] = [(a >= 65) and (df["MAGI"].shift(2).iloc[k] or 0) > IRMAA_THRESHOLD
                        for k, a in enumerate(df["Age"])]
    return df, broke_age, ss_monthly


def sustainable_spend(p, retire_age, claim_age):
    """Most you could spend per year in retirement and still not run out by plan_age."""
    # Binary search: try a spending level; if the money lasts, try higher,
    # if it runs out, try lower. 30 rounds narrows it to within a few cents.
    lo, hi = 0.0, max(p["spend_now"] * 3, 300_000)
    for _ in range(30):
        mid = (lo + hi) / 2
        _, broke, _ = simulate(p, retire_age, claim_age, ret_spend=mid)
        lo, hi = (mid, hi) if broke is None else (lo, mid)
    return lo
