"""
When should I retire? - Streamlit app for the 62 / 65 / 67 / 70 question.

Run locally:  pip install -r requirements.txt
              streamlit run streamlit_app.py
"""

import pandas as pd
import altair as alt
import streamlit as st

from retirement_core import (
    EARNINGS_TEST_LIMIT, FPL_SINGLE, IRMAA_THRESHOLD,
    simulate, ss_factor, sustainable_spend,
)

# ---------------------------------------------------------------- UI
# This file only builds the screens. All the math lives in retirement_core.py.

# Page setup and title
st.set_page_config(page_title="When should I retire?", page_icon="🌅", layout="wide")
st.title("When should I retire? 62 · 65 · 67 · 70")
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
tab1, tab2, tab3, tab4, tab5 = st.tabs(["📈 Projection", "🧮 Compare retirement ages",
                                         "🕰️ Social Security 62–70", "🏥 Gap before Medicare", "✅ Fact check"])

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
