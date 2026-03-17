import os

import numpy as np
import pandas as pd
from scipy import stats


BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_CLEAN_DIR = os.path.join(BASE_DIR, "data", "cleaned")
RESULTS_PATH = os.path.join(DATA_CLEAN_DIR, "hypothesis_testing_summary.txt")


def load_features_and_related():
    features = pd.read_csv(os.path.join(DATA_CLEAN_DIR, "customer_features.csv"))
    tickets = pd.read_csv(os.path.join(DATA_CLEAN_DIR, "support_tickets_clean.csv"))
    campaigns = pd.read_csv(os.path.join(DATA_CLEAN_DIR, "marketing_campaigns_clean.csv"))
    return features, tickets, campaigns


def chi_square_churn_vs_support(features, tickets) -> str:
    ticket_customers = tickets["customer_id"].unique()
    features["has_ticket"] = features["customer_id"].isin(ticket_customers)

    contingency = pd.crosstab(features["has_ticket"], features["churn_flag"])
    chi2, p, dof, expected = stats.chi2_contingency(contingency)

    interpretation = (
        "We reject the null hypothesis: having support tickets is associated with churn."
        if p < 0.05
        else "We fail to reject the null hypothesis: no strong evidence that support tickets are associated with churn."
    )

    return (
        "H1: Customers with support tickets churn at a different rate.\n"
        f"Contingency table:\n{contingency}\n"
        f"chi2={chi2:.3f}, p={p:.4f}, dof={dof}\n"
        f"Interpretation: {interpretation}\n"
    )


def chi_square_churn_vs_subscription(features) -> str:
    features["is_subscribed_bool"] = features["is_subscribed"].astype(bool)
    contingency = pd.crosstab(features["is_subscribed_bool"], features["churn_flag"])
    chi2, p, dof, expected = stats.chi2_contingency(contingency)

    interpretation = (
        "We reject the null hypothesis: subscription customers have different churn than non-subscribers."
        if p < 0.05
        else "We fail to reject the null hypothesis: no strong evidence that subscription affects churn."
    )

    return (
        "H2: Subscription customers churn at a different rate than non-subscription customers.\n"
        f"Contingency table:\n{contingency}\n"
        f"chi2={chi2:.3f}, p={p:.4f}, dof={dof}\n"
        f"Interpretation: {interpretation}\n"
    )


def chi_square_churn_vs_paid_channel(features) -> str:
    paid = features["acquisition_channel"].isin(["Paid Search", "Paid Social"])
    contingency = pd.crosstab(paid, features["churn_flag"])
    chi2, p, dof, expected = stats.chi2_contingency(contingency)

    interpretation = (
        "We reject the null hypothesis: paid channels show different churn compared to non-paid."
        if p < 0.05
        else "We fail to reject the null hypothesis: no strong evidence of churn difference between paid and non-paid channels."
    )

    return (
        "H3: Customers from paid channels churn at a different rate than organic/referral customers.\n"
        f"Contingency table:\n{contingency}\n"
        f"chi2={chi2:.3f}, p={p:.4f}, dof={dof}\n"
        f"Interpretation: {interpretation}\n"
    )


def ttest_clv_discount_vs_full_price(features, campaigns) -> str:
    converted = campaigns[campaigns["converted"] == True]
    discount_map = (
        converted.groupby("customer_id")["discount_offered"]
        .mean()
        .rename("avg_discount")
    )
    merged = features.merge(discount_map, on="customer_id", how="left")

    high_disc = merged[merged["avg_discount"] >= 10]["monetary_value"]
    low_disc = merged[merged["avg_discount"] < 10]["monetary_value"]

    high_disc = high_disc.dropna()
    low_disc = low_disc.dropna()

    if len(high_disc) < 30 or len(low_disc) < 30:
        return "H4: Not enough data for t-test on discount vs. full price CLV.\n"

    t_stat, p = stats.ttest_ind(high_disc, low_disc, equal_var=False)

    interpretation = (
        "We reject the null hypothesis: high-discount customers have different CLV than low-discount customers."
        if p < 0.05
        else "We fail to reject the null hypothesis: no strong evidence that discount level impacts CLV."
    )

    return (
        "H4: High-discount customers have different lifetime value than low/no-discount customers.\n"
        f"t={t_stat:.3f}, p={p:.4f}\n"
        f"Interpretation: {interpretation}\n"
    )


def main():
    features, tickets, campaigns = load_features_and_related()
    sections = []

    sections.append(chi_square_churn_vs_support(features.copy(), tickets))
    sections.append(chi_square_churn_vs_subscription(features.copy()))
    sections.append(chi_square_churn_vs_paid_channel(features.copy()))
    sections.append(ttest_clv_discount_vs_full_price(features.copy(), campaigns))

    output = "\n" + "=" * 80 + "\n\n"
    output = output.join(sections)

    with open(RESULTS_PATH, "w", encoding="utf-8") as f:
        f.write(output)

    print("Hypothesis testing completed. Results written to", RESULTS_PATH)


if __name__ == "__main__":
    main()

