"""Checks of the retirement rules against hand-worked numbers.

Run in PyCharm (right-click the tests folder > Run 'pytest in tests')
or from a terminal:  pytest -v
"""
import pytest

from retirement_core import (
    FED_BRACKETS, aca_net_premium, bracket_tax, california_tax, federal_tax,
    simulate, ss_factor, taxable_social_security,
)

SAMPLE = dict(age=59, start_year=2027, plan_age=95, salary=130_000, contrib=24_500,
              employer_health=True, pays_ss_tax=True, pt_wages=0, pt_until=70,
              b403=400_000, savings=50_000, real_return=0.04, ss62=2_000, rmd_age=75,
              spend_now=80_000, ret_pct=0.60, late_age=78, late_factor=0.80,
              mkt_premium=1_100, use_aca=True, medicare_monthly=450, oop=2_500)


# --- Social Security claiming ages -------------------------------------------
@pytest.mark.parametrize("age, expected", [
    (62, 0.70),        # 60 months early: 36 x 5/9% + 24 x 5/12% = 30% cut
    (64, 0.80),        # 36 months early: 20% cut
    (65, 1 - 24 * 5 / 900),
    (67, 1.00),        # full retirement age
    (70, 1.24),        # 3 years x 8% delayed credits
])
def test_ss_factor(age, expected):
    assert ss_factor(age) == pytest.approx(expected)


def test_62_vs_70_is_56_percent():
    assert ss_factor(62) / ss_factor(70) == pytest.approx(0.5645, abs=1e-4)


def test_67_vs_70_is_81_percent():
    assert ss_factor(67) / ss_factor(70) == pytest.approx(0.8065, abs=1e-4)


# --- Taxes --------------------------------------------------------------------
def test_federal_brackets():
    # 10% of 12,400 + 12% of (50,400 - 12,400)
    assert bracket_tax(50_400, FED_BRACKETS) == pytest.approx(1_240 + 4_560)


def test_social_security_untaxed_when_income_low():
    assert taxable_social_security(0, 24_000) == 0


def test_social_security_85_percent_tier():
    # provisional income = 40,000 + 12,000 = 52,000
    # min(0.85 x 24,000, 0.85 x (52,000 - 34,000) + 4,500) = min(20,400, 19,800)
    assert taxable_social_security(40_000, 24_000) == pytest.approx(19_800)


def test_no_federal_tax_on_social_security_alone():
    tax, taxable = federal_tax(0, 24_000, age=62, year=2029)
    assert tax == 0 and taxable == 0


def test_california_ignores_social_security():
    assert california_tax(0) == 0


# --- Health insurance before 65 ----------------------------------------------
def test_subsidy_cliff_above_400_percent_fpl():
    assert aca_net_premium(13_200, 70_000) == 13_200          # over ~62,600: full price


def test_subsidy_below_cliff_caps_premium():
    assert aca_net_premium(13_200, 60_000) == pytest.approx(0.0996 * 60_000)


# --- Simulation -------------------------------------------------------------
def test_earnings_test_withholds_one_for_two():
    p = dict(SAMPLE, pt_wages=40_000, pt_until=67)
    df, _, _ = simulate(p, retire_age=62, claim_age=62)
    row = df[df["Age"] == 62].iloc[0]
    assert row["SS withheld"] == pytest.approx((40_000 - 24_480) / 2)


def test_withheld_benefits_raise_check_at_67():
    p = dict(SAMPLE, pt_wages=40_000, pt_until=67)
    df, _, ss_monthly = simulate(p, retire_age=62, claim_age=62)
    assert ss_monthly > 2_000


def test_no_withdrawals_needed_while_working():
    df, _, _ = simulate(SAMPLE, retire_age=62, claim_age=62)
    assert (df.loc[df["Age"] < 62, "403(b) out"] == 0).all()


def test_rmd_starts_at_75():
    df, _, _ = simulate(dict(SAMPLE, spend_now=1_000), retire_age=62, claim_age=70)
    assert df.loc[df["Age"] == 74, "403(b) out"].iloc[0] == 0
    assert df.loc[df["Age"] == 75, "403(b) out"].iloc[0] > 0


def test_sample_plan_results():
    _, broke, _ = simulate(SAMPLE, retire_age=62, claim_age=62)
    assert broke == 91
    _, broke, _ = simulate(SAMPLE, retire_age=65, claim_age=67)
    assert broke is None


def test_rmd_divisors_match_irs_table_iii():
    # Spot-check against IRS Pub 590-B, Appendix B, Table III (Uniform Lifetime)
    from retirement_core import RMD_DIVISOR, RMD_DIVISOR_120_PLUS
    assert RMD_DIVISOR[75] == 24.6
    assert RMD_DIVISOR[90] == 12.2
    assert RMD_DIVISOR[105] == 4.6
    assert RMD_DIVISOR_120_PLUS == 2.0
    assert all(RMD_DIVISOR[a] > RMD_DIVISOR[a + 1] for a in range(72, 119))  # always shrinking
