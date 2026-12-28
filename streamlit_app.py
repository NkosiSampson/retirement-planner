"""
When should I retire? - Streamlit app for the 62 / 65 / 67 / 70 question.

Run locally:  pip install -r requirements.txt
              streamlit run streamlit_app.py
"""

import pandas as pd
import altair as alt
import streamlit as st

import retirement_core as rc
from retirement_core import (
    EARNINGS_TEST_LIMIT, FPL_SINGLE, IRMAA_THRESHOLD,
    simulate, ss_factor, sustainable_spend,
)

# ---------------------------------------------------------------- UI
# This file only builds the screens. All the math lives in retirement_core.py.

# Page setup and title
st.set_page_config(page_title="When should I retire?", page_icon="🌅", layout="wide")
st.title("When should I retire? 62 · 65 · 67 · 70")

# Big, unmissable notice: every threshold in the app uses single-filer rules.
st.markdown(
    """<div style="background:#c4152e;color:#fff;padding:18px 22px;border-radius:10px;margin:6px 0 14px;">
    <div style="font-size:2rem;font-weight:800;line-height:1.15;">FOR SINGLE PEOPLE ONLY</div>
    <div style="font-size:1.1rem;margin-top:6px;">This app uses tax and benefit rules for someone filing taxes
    as <b>single</b>. It is <b>not accurate for married couples</b>: their tax brackets, Social Security tax
    thresholds, health-subsidy limit and Medicare surcharge are all different, and it doesn't model spousal
    or survivor benefits.</div></div>""",
    unsafe_allow_html=True,
)
st.caption("Social Security timing, 403(b) withdrawals, taxes, the gap before Medicare, and "
           "how long the money lasts. All amounts in today's dollars; 2026 rules, single filer, California.")

# Formats a number as dollars with commas, e.g. 24480 -> "$24,480"
money = lambda v: f"${v:,.0f}"

# ---- Sidebar: every input you can change. Defaults are sample numbers.
with st.sidebar:
    st.header("You")
    age = st.number_input("Age at the start of the plan", 50, 75, 59)
    start_year = st.number_input("Starting year", 2025, 2040, 2027)
    plan_age = st.slider("Plan until age", 80, 105, 95)

    st.header("Work")
    salary = st.number_input("Current salary ($/yr)", 0, 1_000_000, 130_000, step=5_000)
    contrib = st.number_input("403(b) contribution while working ($/yr)", 0, 100_000, 24_500, step=500)
    employer_health = st.checkbox("Employer health insurance while working", True)
    pays_ss_tax = st.checkbox("Wages pay Social Security tax", True)
    pt_wages = st.number_input("Part-time earnings after retiring ($/yr)", 0, 200_000, 0, step=1_000,
                               help=f"Below {money(EARNINGS_TEST_LIMIT)} no Social Security is withheld before 67.")
    pt_until = st.number_input("Part-time work until age", 55, 90, 70)

    st.header("Money")
    b403 = st.number_input("403(b) balance (pre-tax) ($)", 0, 10_000_000, 400_000, step=10_000)
    savings = st.number_input("Other savings, already taxed ($)", 0, 10_000_000, 50_000, step=5_000)
    real_return = st.slider("Return after inflation (%/yr)", 0.0, 8.0, 4.0, 0.25) / 100
    ss62 = st.number_input("Social Security at 62 ($/month, from your SSA statement)", 0, 6_000, 2_000, step=50)
    rmd_age = st.number_input("Required withdrawals start at", 72, 76, 75,
                              help="75 if born 1960 or later; 73 if born 1951–1959.")

    st.header("Spending")
    spend_now = st.number_input("What you spend now ($/yr)", 0, 1_000_000, 80_000, step=1_000,
                                help="Your current standard of living, not your salary.")
    ret_pct = st.slider("Retirement spending, % of today's", 30, 120, 60) / 100
    late_age = st.slider("Spending slows down at age", 65, 95, 78)
    late_factor = st.slider("…to this % of retirement spending", 40, 100, 80) / 100

    st.header("Health insurance")
    mkt_premium = st.number_input("Full-price Covered California premium before 65 ($/month)", 0, 4_000, 1_100, step=50)
    use_aca = st.checkbox("Apply premium subsidy based on that year's income", True)
    medicare_monthly = st.number_input("Medicare B + D + Medigap from 65 ($/month)", 0, 2_000, 450, step=25)
    oop = st.number_input("Out-of-pocket medical ($/yr)", 0, 50_000, 2_500, step=250)

# Bundle all the inputs into one dict that the simulation functions read
p = dict(age=age, start_year=start_year, plan_age=plan_age, salary=salary, contrib=contrib,
         employer_health=employer_health, pays_ss_tax=pays_ss_tax, pt_wages=pt_wages, pt_until=pt_until,
         b403=b403, savings=savings, real_return=real_return, ss62=ss62, rmd_age=rmd_age,
         spend_now=spend_now, ret_pct=ret_pct, late_age=late_age, late_factor=late_factor,
         mkt_premium=mkt_premium, use_aca=use_aca, medicare_monthly=medicare_monthly, oop=oop)

# ---- The two main decisions: when to stop working and when to claim Social Security
c1, c2 = st.columns(2)
retire_age = c1.slider("Stop full-time work at", max(55, age), 72, max(62, age))
claim_age = c2.slider("Start Social Security at", 62, 70, 62)

# Run the plan for the chosen ages, and find the most you could spend without running out
df, broke_age, ss_m = simulate(p, retire_age, claim_age)
sustain = sustainable_spend(p, retire_age, claim_age)

# ---- Headline numbers across the top
m1, m2, m3, m4 = st.columns(4)
m1.metric("Social Security", f"{money(ss_m)}/mo", f"{ss_factor(claim_age)/ss_factor(70):.0%} of the age-70 amount",
          delta_color="off")
m2.metric("Money lasts", f"to age {broke_age}" if broke_age else f"past {plan_age} ✓")
m3.metric(f"Left at {plan_age}", money(df['Total'].iloc[-1]))
m4.metric("Most you could spend in retirement", f"{money(sustain/12)}/mo",
          f"you planned {money(spend_now*ret_pct/12)}/mo", delta_color="off")

# ---- Five tabs of detail
tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(["📈 Projection", "🧮 Compare retirement ages",
                                         "🕰️ Social Security 62–70", "🏥 Gap before Medicare", "✅ Fact check",
                                               "📘 Rules & strategies"])

# Tab 1: savings chart over time, warnings, and the full year-by-year table
with tab1:
    long = df.melt(id_vars="Age", value_vars=["403(b) balance", "Savings balance"],
                   var_name="Account", value_name="Balance")
    area = alt.Chart(long).mark_area(opacity=0.85).encode(
        x=alt.X("Age:Q", scale=alt.Scale(domain=[age, plan_age])),
        y=alt.Y("Balance:Q", stack=True, axis=alt.Axis(format="$,.0f")),
        color=alt.Color("Account:N", scale=alt.Scale(range=["#2f6f9f", "#8fbf6a"])),
        tooltip=["Age", "Account", alt.Tooltip("Balance:Q", format="$,.0f")])
    rules = alt.Chart(pd.DataFrame({"Age": [retire_age, claim_age], "What": ["Stop work", "Start SS"]})
                      ).mark_rule(strokeDash=[4, 4], color="gray").encode(x="Age:Q", tooltip="What")
    st.altair_chart(area + rules, width="stretch")

    if broke_age:
        st.error(f"Savings run out at **{broke_age}**. After that you'd live on Social Security "
                 f"({money(ss_m)}/mo) plus any part-time pay.")
    if df["IRMAA risk"].any():
        first = int(df.loc[df["IRMAA risk"], "Age"].iloc[0])
        st.warning(f"Medicare surcharge (IRMAA) likely starting at {first}: Medicare premiums look at "
                   f"income from two years earlier, and that year's income is over {money(IRMAA_THRESHOLD)}.")
    if (df["SS withheld"] > 0).any():
        st.info("Some Social Security is withheld by the earnings test while you work before 67. "
                "It isn't lost: your monthly check is recalculated upward at 67 (included here).")

    show = df.drop(columns=["Year", "IRMAA risk"]).set_index("Age")
    st.dataframe(show.style.format("{:,.0f}", subset=show.columns.drop("Working")), width="stretch")
    st.download_button("Download projection (CSV)", df.to_csv(index=False), "retirement_projection.csv")

# Tab 2: run every combination of retirement age x claiming age and show a heatmap
with tab2:
    st.write("Every combination of when you stop working and when you claim, with the same spending.")
    retire_opts = [a for a in range(max(60, age), 71) if a >= age]
    claim_opts = [62, 64, 65, 67, 70]
    grid = []
    for ra in retire_opts:
        for ca in claim_opts:
            d, b, _ = simulate(p, ra, ca)
            grid.append(dict(Retire=ra, Claim=ca, Lasts=b if b else plan_age + 1, End=d["Total"].iloc[-1]))
    g = pd.DataFrame(grid)
    g["Label"] = [f"${e/1000:,.0f}k left" if l > plan_age else f"broke at {l}"
                  for e, l in zip(g["End"], g["Lasts"])]
    heat = alt.Chart(g).mark_rect().encode(
        x=alt.X("Claim:O", title="Start Social Security at"),
        y=alt.Y("Retire:O", title="Stop full-time work at"),
        color=alt.Color("End:Q", title=f"Left at {plan_age}", scale=alt.Scale(scheme="blues"),
                        legend=alt.Legend(format="$,.0f")),
        tooltip=["Retire", "Claim", alt.Tooltip("End:Q", format="$,.0f"), "Lasts"])
    text = alt.Chart(g).mark_text(fontSize=12).encode(
        x="Claim:O", y="Retire:O",
        text="Label:N",
        color=alt.condition(alt.datum.End > g["End"].median(), alt.value("white"), alt.value("black")))
    st.altair_chart(heat + text, width="stretch")
    st.caption("Cells show what's left at the end of the plan, or the age the savings run out.")

# Tab 3: Social Security at each claiming age, totals by age, and catch-up (break-even) ages
with tab3:
    pia = ss62 / ss_factor(62)
    rows = []
    for c in range(62, 71):
        b = pia * ss_factor(c)
        # Catch-up age: when total benefits from claiming at c equal total from claiming at 62.
        # Solves b x (A - c) = ss62 x (A - 62) for A.
        be = None if c == 62 else (b * c - ss62 * 62) / (b - ss62)
        rows.append({"Claim at": c, "Monthly": b, "% of age-70 amount": ss_factor(c) / ss_factor(70),
                     "Total by 80": b * 12 * max(0, 80 - c), "Total by 85": b * 12 * max(0, 85 - c),
                     "Total by 90": b * 12 * max(0, 90 - c), "Catches up with 62 at age": be})
    t = pd.DataFrame(rows).set_index("Claim at")
    st.dataframe(t.style.format({"Monthly": "${:,.0f}", "% of age-70 amount": "{:.0%}",
                                 "Total by 80": "${:,.0f}", "Total by 85": "${:,.0f}",
                                 "Total by 90": "${:,.0f}", "Catches up with 62 at age": "{:.1f}"},
                                na_rep="—"), width="stretch")
    st.markdown(f"""
- Claiming at 62 gives **70% of your full (age-67) benefit**, which is only about
  **{ss_factor(62)/ss_factor(70):.0%} of what you'd get at 70**.
- Waiting pays off if you live past roughly the "catches up" age. The 403(b) can fill the years
  in between, which also uses up pre-tax money in low-income years.
- Claiming early while still earning a full salary mostly doesn't work: above
  {money(EARNINGS_TEST_LIMIT)}/yr in wages, $1 of benefits is held back for every $2 you earn until 67.
""")

# Tab 4: health costs before Medicare, showing how income drives the subsidy
with tab4:
    st.write("Health costs by age for this plan. Before 65 the premium is estimated with the "
             "2026 subsidy rules, which look at **that year's** income, not what you earned before.")
    h = df[["Age", "Working", "MAGI", "Health"]].copy()
    h["Full price"] = [mkt_premium * 12 + oop if (a < 65 and not (w == "Full-time" and employer_health))
                       else None for a, w in zip(h["Age"], h["Working"])]
    # Flag years before 65, buying your own insurance, with income over the subsidy cliff (400% of the poverty line)
    # (blank "Full price" cells are NaN in pandas, so test with pd.notna rather than "is not None")
    h["Over the subsidy line?"] = ["YES – no subsidy" if (pd.notna(fp) and m > 4 * FPL_SINGLE)
                                   else ("no" if pd.notna(fp) else "—")
                                   for fp, m in zip(h["Full price"], h["MAGI"])]
    h = h[(h["Age"] <= 67)].set_index("Age")
    st.dataframe(h.style.format({"MAGI": "${:,.0f}", "Health": "${:,.0f}", "Full price": "${:,.0f}"},
                                na_rep="—"), width="stretch")
    cliff = 4 * FPL_SINGLE
    st.markdown(f"""
- **The subsidy cliff is back in 2026.** With income up to {money(cliff)} (400% of the poverty line)
  you pay at most about 10% of income for a benchmark silver plan; one dollar over and you pay full price.
- Income here means AGI **plus all Social Security**, so how much you pull from the 403(b) in
  those years decides your premium. Keeping withdrawals just under the line can save thousands.
- Worth asking the district: some California college districts pay retiree health benefits
  until 65, which would close this gap entirely.
""")

# Tab 5: common misconceptions vs. how the 2026 rules actually work
with tab5:
    st.markdown(f"""
| What came up | How it actually works (2026) |
|---|---|
| "62 gets you 70% of what you'd get at 70" | 62 is 70% of the **age-67** benefit; versus 70 it's about {ss_factor(62)/ss_factor(70):.0%}. |
| "Work up to $24,000 and Social Security isn't taxed" | Two different rules. The **earnings test** ({money(EARNINGS_TEST_LIMIT)}) withholds benefits before 67, and you get them back later as a higher check. **Taxation** of benefits starts when other income plus half your benefit tops $25,000. |
| "Taxes on the 403(b) will kill me" | Withdrawals are ordinary income (so it's a traditional 403(b), not a Roth). In the years after you stop working your bracket drops a lot, which is often the cheapest time to withdraw. |
| Penalty-free 403(b) | From 59½, or from 55 if you leave that employer in or after the year you turn 55. |
| "At 70 they make you take money out" | Required withdrawals start at **75** if you were born in 1960 or later. |
| "Insurance before 65 costs based on what you earned before" | Covered California subsidies use **the current year's** income. What looks back is Medicare's IRMAA surcharge, two years back. |
| Social Security taxes in California | California doesn't tax Social Security. |
""")
    st.caption("Tax figures are approximations (no credits, itemizing or local taxes). Check numbers "
               "with SSA (ssa.gov/myaccount), CalSTRS/CalPERS if you have a pension, and a tax professional.")


# Tab 6: the rules behind the app, plus legal ways to use them, each with its source.
# Every section shows both sides (what you gain and what you give up) so nothing reads as a free lunch.
# Numbers come from retirement_core.py where possible, so they stay in sync with the math.
with tab6:
    st.write("The rules the app uses, in plain words. Each section shows **the rule** and "
             "**what's easy to miss**, because most of these are trade-offs, not wins or losses. "
             "General information, not tax or financial advice. Tap a section to open it.")

    f62, f67, f70 = rc.ss_factor(62), rc.ss_factor(67), rc.ss_factor(70)
    EX62 = 2_000   # fixed example amount for this tab; deliberately NOT the sidebar value

    def catch_up(early, late):
        """Age when total checks from claiming `late` equal total from claiming `early`."""
        a, b = rc.ss_factor(early), rc.ss_factor(late)
        return (b * late - a * early) / (b - a)

    st.subheader("Rules")

    with st.expander("Social Security: when you claim"):
        st.markdown(f"""
**The rule**
- **Full retirement age is {rc.FRA}** if you were born in 1960 or later.
- **Claiming early** gives a smaller monthly check for life: 5/9 of 1% less per month for the first
  36 months early, then 5/12 of 1% per month. At 62 you get **70%** of the full monthly amount.
- **Waiting past {rc.FRA}** adds 2/3 of 1% a month (**8% a year**), up to **124% at 70**. Nothing extra after 70.

**What's easy to miss: a smaller check isn't the same as less money**

Waiting doesn't make your checks grow over time. It means each check, for the rest of your life,
is **larger than it would have been if you'd claimed at 62**, but the checks **start later**.
Example: someone whose check would be **{money(EX62)} a month at 62**:

| If you wait until | Monthly check | Compared with claiming at 62 | What you give up first | Waiting catches up at about age |
|---|---|---|---|---|
| {rc.FRA} | {money(EX62 / f62 * f67)} | {money(EX62 / f62 * f67 - EX62)} more **every month, for life** | {rc.FRA - 62} years of {money(EX62)} checks = **{money(EX62 * 12 * (rc.FRA - 62))}** | **{catch_up(62, 67):.0f}** |
| 70 | {money(EX62 / f62 * f70)} | {money(EX62 / f62 * f70 - EX62)} more **every month, for life** | 8 years of {money(EX62)} checks = **{money(EX62 * 12 * 8)}** | **{catch_up(62, 70):.0f}** |

- "Catches up" means the age when the **total** you've collected by waiting equals the total you'd have
  collected by claiming at 62. Live past it and waiting paid more overall; die before it and claiming at 62 paid more.
- So it comes down to **how long you expect to live**, and whether you need the money sooner.
  Waiting also works like insurance: if you live a long time, you have a bigger check for those extra years.
- These catch-up ages ignore taxes, yearly cost-of-living raises (which apply either way), and what you
  could earn by investing the early checks.

Sources: [SSA: early or late retirement](https://www.ssa.gov/OACT/quickcalc/early_late.html) ·
[SSA: delayed retirement credits](https://www.ssa.gov/benefits/retirement/planner/delayret.html)
""")

        # Small chart: how far ahead (or behind) waiting until 70 is vs claiming at 62, by age.
        # Fixed $2,000-at-62 example (not the sidebar). Checks are counted once a year at the start of the year;
        # "with returns" assumes money not spent stays invested at that real return.
        def lead(age, r):
            yearly62 = EX62 * 12
            yearly70 = EX62 / f62 * f70 * 12
            grow = lambda start, amt: sum(amt * (1 + r) ** (age - t) for t in range(start, age))
            return grow(70, yearly70) - grow(62, yearly62)
        lead_df = pd.DataFrame([{"Age": a, "Return after inflation": lbl, "Waiting until 70 is ahead by": lead(a, r)}
                                for a in range(62, 96) for lbl, r in [("0%", 0.0), ("4%", 0.04)]])
        lead_chart = alt.Chart(lead_df).mark_line(strokeWidth=3).encode(
            x=alt.X("Age:Q", scale=alt.Scale(domain=[62, 95]), title="Age"),
            y=alt.Y("Waiting until 70 is ahead by:Q", axis=alt.Axis(format="$,.0f"),
                    title="Waiting until 70: ahead (+) or behind (−)"),
            color=alt.Color("Return after inflation:N", scale=alt.Scale(range=["#2f6f9f", "#e07b39"])),
            tooltip=["Age", "Return after inflation",
                     alt.Tooltip("Waiting until 70 is ahead by:Q", format="$,.0f")])
        zero = alt.Chart(pd.DataFrame({"y": [0]})).mark_rule(color="gray").encode(y="y:Q")
        st.altair_chart(lead_chart + zero, width="stretch")
        st.caption(f"{money(EX62)}-at-62 example. Below zero, claiming at 62 has paid more so far; above zero, waiting "
                   "until 70 has. Once a line crosses zero it keeps climbing. \"4%\" counts growth on money you "
                   "didn't have to spend, which pushes the crossover from about 81 to about 87.")

    with st.expander("Social Security: working while you collect (earnings test)"):
        st.markdown(f"""
**The rule**
- Before {rc.FRA}, if you earn more than **{money(rc.EARNINGS_TEST_LIMIT)}** a year from work,
  Social Security holds back **$1 for every $2** over the limit.
- Only **wages** count, not 403(b) withdrawals, savings or investment income.
- From {rc.FRA} on, there's **no limit**.

**What's easy to miss**
- The held-back money isn't gone for good: at {rc.FRA} your monthly check is **recalculated higher for life**,
  as if you had claimed later.
- But it comes back **slowly**, a little extra each month, so you only get it all back if you live
  until about your early 80s. Die sooner and part of it is never repaid.
- SSA holds back **whole monthly checks**, so you may get nothing for several months in a row while still paying bills.
- It's not a tax and not a penalty. In the end it works much like claiming a bit later.

Sources: [SSA: earnings limit](https://www.ssa.gov/faqs/en/questions/KA-01921.html) ·
[SSA: getting benefits while working](https://www.ssa.gov/benefits/retirement/planner/whileworking.html)
""")

    with st.expander("Social Security: changing your mind"):
        st.markdown(f"""
**The rule**
- **Undo within 12 months:** withdraw your application, and it's as if you never claimed.
- **Pause between {rc.FRA} and 70:** suspend payments and earn 8% a year in delay credits.

**What's easy to miss**
- Undoing means **paying back every dollar** you and your family received. After a year of $2,000 checks,
  that's about $24,000. You can only do it **once** in your life.
- Pausing has nothing to pay back, but you get **no checks** while paused, and the early-claiming cut stays.
  Pausing adds 8% a year on top of your **already-reduced** check, so the monthly amount never reaches what
  waiting would have paid. Example: $2,000 at 62, paused 67–70, becomes about **$2,480** a month from 70,
  vs **$3,543** for someone who waited until 70.
- That's lower **per month**, not necessarily lower **overall**: you also collected 5 years of checks
  (about **$120,000**) that the person who waited never got.
- Between those two windows, there's no way to stop or undo it.

Source: [SSA: withdrawing your application](https://www.ssa.gov/benefits/retirement/planner/withdrawal.html)
""")

    with st.expander("Taxes on Social Security"):
        st.markdown("""
**The rule**
- **Combined income** = your other income (including 403(b) withdrawals and tax-exempt interest)
  **+ half your Social Security**.
- Single filer: under **$25,000**, none of your benefit is taxable; **$25,000–$34,000**, up to 50%;
  over **$34,000**, up to 85%.
- **California doesn't tax Social Security.**

**What's easy to miss**
- "Up to 85% taxable" does **not** mean an 85% tax. It means up to 85% of your benefit is **added to your
  taxable income** and taxed at your normal rate (often 10–22%). On a $24,000 benefit, the extra tax is
  typically a few thousand dollars at most.
- It phases in gradually: being $1 over $25,000 makes only 50 cents of benefits taxable.
- The thresholds **aren't adjusted for inflation**, so more people cross them every year.
- A 403(b) withdrawal can make more of your Social Security taxable, so that dollar is effectively taxed
  twice: once itself, and once through the extra Social Security it pulls in.

Sources: [SSA: must I pay taxes on benefits?](https://www.ssa.gov/faqs/en/questions/KA-02471.html) ·
[IRS Publication 915](https://www.irs.gov/publications/p915)
""")

    with st.expander("Income tax basics (2026, single)"):
        st.markdown(f"""
**The rule**
- **Standard deduction:** {money(rc.FED_STD)}, plus {money(rc.FED_65_EXTRA)} more at 65+.
- **Senior deduction:** an extra {money(rc.SENIOR_BONUS)} at 65+, for tax years 2025–{rc.SENIOR_BONUS_LAST_YEAR} only.
  It shrinks by 6% of income over {money(rc.SENIOR_BONUS_PHASEOUT)}.
- **Brackets:** 10% up to $12,400, 12% up to $50,400, 22% up to $105,700, and higher above that.
- **Payroll tax** (7.65%) applies to **wages only**.

**What's easy to miss**
- Moving into a higher bracket **never** makes you lose money. Only the dollars **above** the line get
  the higher rate. Someone in the "22% bracket" usually pays well under 22% overall.
- The real exceptions are **cliffs**, where crossing a line costs a lump sum: the health subsidy before 65
  and the Medicare surcharge (both below).
- The senior deduction ends after {rc.SENIOR_BONUS_LAST_YEAR} unless Congress extends it, so if you turn 65
  after that, don't count on it.
- 403(b) contributions lower your income tax, but you pay payroll tax on that money anyway.

Sources: [IRS: 2026 tax brackets](https://www.irs.gov/newsroom/irs-releases-tax-inflation-adjustments-for-tax-year-2026-including-amendments-from-the-one-big-beautiful-bill) ·
[IRS: senior deduction](https://www.irs.gov/node/156821) ·
[SSA: 2026 payroll tax](https://www.ssa.gov/news/en/cola/factsheets/2026.html)
""")

    with st.expander("Your 403(b)"):
        st.markdown(f"""
**The rule**
- Every withdrawal is taxed as regular income, federal and California.
- **No penalty from 59½.** Before that: 10% federal plus **2.5% California**.
- **Age-55 exception:** leave that employer in or after the year you turn 55, and that plan can pay out
  penalty-free. It doesn't apply to IRAs.
- **Required withdrawals start at 75** (born 1960 or later): last Dec 31's balance ÷ the IRS divisor for your age.

**How much you must withdraw** (example: a $300,000 balance on last Dec 31):

| Your age | IRS divisor | Share of the balance | On $300,000 |
|---|---|---|---|
| 75 | {rc.RMD_DIVISOR[75]} | {1 / rc.RMD_DIVISOR[75]:.1%} | {money(300_000 / rc.RMD_DIVISOR[75])} |
| 80 | {rc.RMD_DIVISOR[80]} | {1 / rc.RMD_DIVISOR[80]:.1%} | {money(300_000 / rc.RMD_DIVISOR[80])} |
| 85 | {rc.RMD_DIVISOR[85]} | {1 / rc.RMD_DIVISOR[85]:.1%} | {money(300_000 / rc.RMD_DIVISOR[85])} |
| 90 | {rc.RMD_DIVISOR[90]} | {1 / rc.RMD_DIVISOR[90]:.1%} | {money(300_000 / rc.RMD_DIVISOR[90])} |
| 95 | {rc.RMD_DIVISOR[95]} | {1 / rc.RMD_DIVISOR[95]:.1%} | {money(300_000 / rc.RMD_DIVISOR[95])} |

The share goes up every year. This is the minimum; you can always take more.

**What's easy to miss**
- The balance **isn't all yours to spend**. Part of it is future income tax. A $400,000 balance might be
  worth roughly $320,000–$360,000 after tax, depending on how and when you withdraw.
- The required withdrawal is a **minimum**, not a tax. You can always take more, and you'd owe income tax
  on withdrawals whenever you took them.
- Waiting to withdraw isn't automatically better: a large untouched balance means large required withdrawals
  later, possibly at higher tax rates.
- Rolling the 403(b) into an IRA before 59½ **loses** the age-55 exception.

Sources: [IRS Topic 558: early withdrawals](https://www.irs.gov/taxtopics/tc558) ·
[FTB: California's 2.5%](https://www.ftb.ca.gov/file/personal/income-types/early-distributions.html) ·
[IRS Pub 590-B, Table III](https://www.irs.gov/publications/p590b)
""")

    with st.expander("Health insurance before 65 (Covered California)"):
        st.markdown(f"""
**The rule**
- Subsidies are based on **that year's expected income**, not what you used to earn.
- Income here means AGI **plus all Social Security** (even the untaxed part) plus tax-exempt interest.
- If **your income for the year** is at or under **400% of the poverty line** (about **{money(4 * rc.FPL_SINGLE)}**
  for one person), you pay at most about 10% of your income for a benchmark silver plan, and the subsidy covers the rest.
- If **your income** is over that line, **no subsidy**: you pay full price.

**What's easy to miss**
- This is a true **cliff**: earning $1 over the line can cost the **entire** subsidy, often thousands of dollars.
  This is the one place where a little more income really can leave you worse off.
- It's based on an **estimate**. At tax time it's checked against your actual income, and if you received
  too much help, you may have to **pay some or all of it back**.
- Claiming Social Security before 65 counts toward this income too.
- Under about 138% of the poverty line, you'd usually get **Medi-Cal** instead.

Sources: [Covered California: estimating income](https://coveredca.com/support/financial-help/estimate-income) ·
[Covered California: what counts as income](https://www.coveredca.com/support/financial-help/what-counts-as-income/)
""")

    with st.expander("Medicare at 65"):
        st.markdown(f"""
**The rule**
- **Part A** (hospital): usually free. **Part B** (doctors): $202.90/month standard in 2026.
- **Part D** (drugs) and **Medigap** (fills Medicare's gaps) are extra; **Medicare Advantage** is an all-in-one alternative.
- **Surcharge (IRMAA):** income over **{money(rc.IRMAA_THRESHOLD)}** means higher Part B and D premiums,
  based on your income from **two years earlier**.

**What's easy to miss**
- **Sign up on time.** Your window runs from 3 months before to 3 months after the month you turn 65.
  Miss it without other qualifying coverage and Part B costs **10% more for each year** you were late,
  **for life**. Part D adds 1% per month late.
- The surcharge is a **cliff** too: $1 over a threshold moves you to the next price tier for the whole year.
- Income at **63** sets your premium at 65, so a big last paycheck or withdrawal then can cost you later.
- Medicare Advantage often has a lower premium, but can cost more when you're sick and limits your doctors.

**2026 surcharge (single filer):**

| Your income two years earlier | Extra cost per year |
|---|---|
| {money(rc.IRMAA_THRESHOLD)} or less | $0 |
| $109,001 – $137,000 | about $1,150 |
| $137,001 – $171,000 | about $2,900 |
| Higher | up to about $6,900 |

Example: income of $109,000 at 63 means no surcharge at 65; **$109,001** means about **$1,150** extra that year.

*Table source: [Medicare.gov: 2026 Medicare costs](https://www.medicare.gov/media/5251) (Part B premiums by income) and
[SSA: 2026 surcharge tables](https://secure.ssa.gov/poms.nsf/lnx/0601101020) (Part D extra). "Extra cost per year"
is the Part B increase over the $202.90 standard, plus the Part D extra, times 12.*

Sources: [Medicare.gov: avoid late penalties](https://www.medicare.gov/basics/costs/medicare-costs/avoid-penalties) ·
[CMS: 2026 Part B premium](https://www.cms.gov/newsroom/fact-sheets/2026-medicare-parts-b-premiums-deductibles) ·
[SSA: Medicare premiums and income](https://www.ssa.gov/benefits/medicare/medicare-premiums.html) ·
[Medicare.gov: 2026 costs](https://www.medicare.gov/media/5251) ·
[SSA: 2026 surcharge tables](https://secure.ssa.gov/poms.nsf/lnx/0601101020)
""")

    st.subheader("Strategies")
    st.caption("Legal, common ways to use the rules above. None is a loophole or a free win: each one "
               "trades something away, so each lists **the catch**.")

    with st.expander("Bridge to a bigger Social Security check"):
        st.markdown(f"""
Stop working when you like, live on the 403(b) for a few years, and claim Social Security later. Each check is then larger than if you'd claimed early, for the rest of your life, but they start later.

**The catch**
- You give up years of checks ({money(EX62 * 12 * 8)} in the {money(EX62)}-at-62 example, for 62 → 70). Waiting only comes out ahead in total if you live past about **{catch_up(62, 70):.0f}**.
- It **spends the 403(b) faster**, leaving less for emergencies, or for heirs if you die early.
- A market crash in those first years hurts more, because you're selling investments to live on.

Try it: set **Stop full-time work** to 62 and **Start Social Security** to 70, and compare with claiming at 62.
""")

    with st.expander("Use low tax brackets before Social Security and required withdrawals"):
        st.markdown("""
Between your last paycheck and Social Security, your income can be low, so 403(b) withdrawals are taxed
at **10–12%**. Later, Social Security plus required withdrawals can push the same dollars into **22%**.

**The catch**
- Before 65, these withdrawals **count against the health-subsidy cliff**. Taking too much can cost more in
  lost subsidy than you save in tax.
- You're paying tax **sooner**. It only helps if your rate later really would have been higher.
""")

    with st.expander("Stay under the subsidy cliff before 65"):
        st.markdown(f"""
Keep that year's income under about **{money(4 * rc.FPL_SINGLE)}**, for example by covering part of your
spending from **already-taxed savings**, which doesn't count as income.

**The catch**
- Savings you spend now **aren't there later**.
- Leaving more in the 403(b) means **bigger required withdrawals and taxes** after 75.
- To see which years go over the line, open the **🏥 Gap before Medicare** tab and check the **"Over the subsidy line?"** column.
""")

    with st.expander("Plan for Medicare's two-year look-back"):
        st.markdown(f"""
Your Medicare premium at 65 is based on your income at 63, so keeping income at 63–64 under
{money(rc.IRMAA_THRESHOLD)} avoids the surcharge.

**The catch**
- If retiring dropped your income, you can ask SSA to use your newer income (form SSA-44, "life-changing event"),
  but only certain events qualify, like stopping work.
- The surcharge is a **few hundred to a few thousand dollars a year**. Don't distort big decisions just to dodge it.
""")

    with st.expander("Claimed early? You have two ways back"):
        st.markdown(f"""
- **Within 12 months:** withdraw your application and claim again later at a higher amount.
- **At {rc.FRA}–70:** pause payments to earn 8% a year on top of your reduced check.

**The catch**
- Withdrawing means **repaying everything** you received, and you can only do it once.
- Pausing means **no checks** while paused. When the pause ends, your monthly check is bigger than before,
  but still smaller than if you had never claimed early (about **$2,480** vs **$3,543** at 70 in the
  $2,000-at-62 example). You did also get the early years of checks.
""")

    with st.expander("Part-time work before 67"):
        st.markdown(f"""
If you've claimed early, wages under **{money(rc.EARNINGS_TEST_LIMIT)}** a year mean nothing is held back.

**The catch**
- Earning more isn't a loss, but held-back checks only come back **slowly**, through a higher check from {rc.FRA}.
  You'd need to live to about your early 80s to get it all back.
- Part-time wages also count toward the **health-subsidy cliff** before 65.

Try it with **Part-time earnings after retiring** in the sidebar.
""")

    with st.expander("Ask about retiree health benefits"):
        st.markdown("""
Some California community college districts pay retiree health coverage until 65, which can save thousands a year
if you retire earlier.

**The catch**
- These usually require a minimum number of **years of service**, and some require a minimum age.
- Coverage typically **ends at 65**, when Medicare starts. Ask HR exactly what's offered.

If you'd have it, uncheck the subsidy box and enter that plan's cost instead.
""")

    st.caption("Rules change. Check ssa.gov, irs.gov, ftb.ca.gov, coveredca.com and medicare.gov, or a tax "
               "professional, before acting on any of these.")
