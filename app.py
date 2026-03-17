import os
from datetime import datetime, timedelta
from typing import List, Optional, Tuple

import altair as alt
import plotly.express as px
import pandas as pd
import streamlit as st
from sqlalchemy import create_engine


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
EXPORT_DIR = os.path.join(BASE_DIR, "data", "exports")


def inject_global_styles() -> None:
    """Inject global CSS to give the app a modern light-theme admin-dashboard look."""
    st.markdown(
        """
        <style>
        body, .main {
            background-color: #F5F7FA;
            color: #1F2933;
            font-family: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
        }
        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, #1F2A44 0%, #151B2C 100%);
            color: #E5F5FB;
        }
        [data-testid="stSidebar"] * {
            color: #E5F5FB !important;
        }

        /* ---- Sidebar input readability overrides ----
           We keep the dark sidebar but ensure light inputs have dark text. */
        [data-testid="stSidebar"] .stDateInput input,
        [data-testid="stSidebar"] .stTextInput input,
        [data-testid="stSidebar"] input,
        [data-testid="stSidebar"] textarea {
            background: #FFFFFF !important;
            color: #111827 !important; /* near-black */
            caret-color: #111827 !important;
        }

        [data-testid="stSidebar"] input::placeholder,
        [data-testid="stSidebar"] textarea::placeholder {
            color: #6B7280 !important; /* medium gray */
            opacity: 1 !important;
        }

        /* BaseWeb Select (used by st.selectbox) */
        [data-testid="stSidebar"] [data-baseweb="select"] > div {
            background: #FFFFFF !important;
            color: #111827 !important;
        }
        [data-testid="stSidebar"] [data-baseweb="select"] * {
            color: #111827 !important;
        }
        /* Dropdown arrow / icons */
        [data-testid="stSidebar"] [data-baseweb="select"] svg {
            fill: #4B5563 !important; /* dark gray */
        }

        /* Focused / active state */
        [data-testid="stSidebar"] input:focus,
        [data-testid="stSidebar"] textarea:focus {
            outline: none !important;
            box-shadow: 0 0 0 3px rgba(46, 196, 182, 0.25) !important;
            border-color: rgba(46, 196, 182, 0.9) !important;
            color: #111827 !important;
        }
        .app-header {
            padding: 0.75rem 0 1rem 0;
            border-bottom: 1px solid rgba(15, 23, 42, 0.08);
            margin-bottom: 0.5rem;
        }
        .app-title {
            font-size: 1.4rem;
            font-weight: 600;
            color: #102A43;
        }
        .app-subtitle {
            font-size: 0.9rem;
            color: #627D98;
        }
        .card {
            background-color: #FFFFFF;
            border-radius: 0.75rem;
            padding: 1.2rem 1.4rem;
            box-shadow: 0 10px 30px rgba(15, 23, 42, 0.08);
            border: 1px solid rgba(15, 23, 42, 0.04);
            margin-bottom: 1rem;
        }
        .card-header {
            font-size: 0.95rem;
            font-weight: 600;
            color: #102A43;
            margin-bottom: 0.25rem;
        }
        .card-subheader {
            font-size: 0.8rem;
            color: #7B8794;
            margin-bottom: 0.5rem;
        }
        .metric-card {
            background: linear-gradient(135deg, rgba(46, 196, 182, 0.12), rgba(15, 23, 42, 0.03));
            border-radius: 0.9rem;
            padding: 0.9rem 1.1rem;
            border: 1px solid rgba(46, 196, 182, 0.25);
            box-shadow: 0 10px 25px rgba(15, 23, 42, 0.10);
        }
        .metric-label {
            font-size: 0.75rem;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            color: #627D98;
            margin-bottom: 0.25rem;
        }
        .metric-value {
            font-size: 1.2rem;
            font-weight: 600;
            color: #102A43;
        }
        .metric-subtext {
            font-size: 0.75rem;
            color: #829AB1;
            margin-top: 0.15rem;
        }
        .stButton>button {
            border-radius: 999px;
            border: none;
            background: #2EC4B6;
            color: #0B1021;
            font-weight: 500;
        }
        .stButton>button:hover {
            background: #1EB3A5;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_metric_card(label: str, value, comment: str) -> None:
    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-label">{label}</div>
            <div class="metric-value">{value}</div>
            <div class="metric-subtext">{comment}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def card_container(title: str, subtitle: Optional[str] = None):
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown(f'<div class="card-header">{title}</div>', unsafe_allow_html=True)
    if subtitle:
        st.markdown(f'<div class="card-subheader">{subtitle}</div>', unsafe_allow_html=True)


def get_db_url() -> Optional[str]:
    # Prefer DATABASE_URL if present (works well with Streamlit Cloud secrets).
    url = os.getenv("DATABASE_URL")
    if url:
        return url

    host = os.getenv("POSTGRES_HOST")
    db = os.getenv("POSTGRES_DB")
    user = os.getenv("POSTGRES_USER")
    password = os.getenv("POSTGRES_PASSWORD")
    port = os.getenv("POSTGRES_PORT", "5432")
    if all([host, db, user, password]):
        return f"postgresql+psycopg2://{user}:{password}@{host}:{port}/{db}"
    return None


@st.cache_data(show_spinner=False)
def load_from_csv(name: str) -> Tuple[pd.DataFrame, datetime]:
    path = os.path.join(EXPORT_DIR, name)
    df = pd.read_csv(path)
    refreshed_at = datetime.fromtimestamp(os.path.getmtime(path))
    return df, refreshed_at


@st.cache_data(show_spinner=False)
def load_from_db(table_or_view: str, db_url: str) -> Tuple[pd.DataFrame, datetime]:
    engine = create_engine(db_url)
    query = f"SELECT * FROM {table_or_view}"
    df = pd.read_sql(query, con=engine)
    return df, datetime.utcnow()


def ensure_exports_exist(required_files: List[str]) -> None:
    missing = [f for f in required_files if not os.path.exists(os.path.join(EXPORT_DIR, f))]
    if missing:
        st.error(f"Missing export files in data/exports/: {', '.join(missing)}")
        st.stop()


def load_datasets() -> Tuple[dict, datetime, str]:
    """
    Load all datasets either from PostgreSQL (if configured) or from CSV.
    Returns (data_dict, last_refreshed, source).
    """
    db_url = get_db_url()
    data = {}
    timestamps: List[datetime] = []

    if db_url:
        source = "PostgreSQL"
        mapping = {
            "fact_kpi_monthly.csv": "dw.v_kpi_monthly",
            "cohort_retention_matrix.csv": "dw.v_cohort_retention_matrix",
            "customer_segments.csv": "dw.v_customer_churn_segments",
            # For simplicity, keep churn drivers & executive summary CSV-based unless you add SQL views.
        }
        for filename, table in mapping.items():
            try:
                df, ts = load_from_db(table, db_url)
                data[filename] = df
                timestamps.append(ts)
            except Exception as e:
                st.warning(f"Falling back to CSV for {filename} (DB error: {e})")
                df, ts = load_from_csv(filename)
                data[filename] = df
                timestamps.append(ts)

        # Always read these from CSV (no DB views defined in this project)
        for filename in ["churn_drivers_summary.csv", "executive_summary.csv"]:
            df, ts = load_from_csv(filename)
            data[filename] = df
            timestamps.append(ts)
    else:
        source = "CSV"
        required_files = [
            "fact_kpi_monthly.csv",
            "cohort_retention_matrix.csv",
            "customer_segments.csv",
            "churn_drivers_summary.csv",
            "executive_summary.csv",
        ]
        ensure_exports_exist(required_files)
        for filename in required_files:
            df, ts = load_from_csv(filename)
            data[filename] = df
            timestamps.append(ts)

    last_refreshed = max(timestamps) if timestamps else datetime.utcnow()
    return data, last_refreshed, source


def page_executive_overview(executive_summary: pd.DataFrame):
    st.markdown("### Executive Overview")
    if executive_summary.empty:
        st.info("No data available for the selected filters.")
        return

    cols = st.columns(min(4, len(executive_summary)))
    for col, (_, row) in zip(cols, executive_summary.iterrows()):
        with col:
            render_metric_card(
                label=row["metric"],
                value=row["value"],
                comment=row.get("comment", ""),
            )

    st.markdown("")
    card_container("Executive summary details")
    st.table(executive_summary)
    st.markdown("</div>", unsafe_allow_html=True)


def page_kpi_trends(kpi: pd.DataFrame):
    st.markdown("### KPI Trends")
    if "order_month" not in kpi.columns:
        st.warning("`order_month` is missing from KPI data. Re-run the pipeline exports.")
        return

    if kpi.empty:
        st.info("No data available for the selected filters. Try broadening the filters.")
        return

    kpi = kpi.copy()
    kpi["order_month"] = pd.to_datetime(kpi["order_month"], errors="coerce")
    kpi = kpi.dropna(subset=["order_month"]).sort_values("order_month")
    if kpi.empty:
        st.info("No data available for the selected filters and date range. Try broadening the filters.")
        return

    # Time-range quick controls
    min_date = kpi["order_month"].min().date()
    max_date = kpi["order_month"].max().date()
    today = max_date

    col1, _ = st.columns([2, 3])
    with col1:
        range_choice = st.radio(
            "Quick range",
            ["ALL", "1M", "3M", "6M", "1Y"],
            horizontal=True,
        )

    if range_choice != "ALL":
        if range_choice == "1M":
            start_cut = today - timedelta(days=30)
        elif range_choice == "3M":
            start_cut = today - timedelta(days=90)
        elif range_choice == "6M":
            start_cut = today - timedelta(days=180)
        else:  # "1Y"
            start_cut = today - timedelta(days=365)
        kpi = kpi[kpi["order_month"].dt.date >= start_cut]

    if kpi.empty:
        st.info("No KPI rows remain after applying the selected time range.")
        return

    customers_col: Optional[str] = None
    for c in ["total_customers", "active_customers", "customers"]:
        if c in kpi.columns:
            customers_col = c
            break

    st.caption(f"Filtered KPI rows: {len(kpi):,}")

    main_series = [c for c in ["total_revenue", "total_orders", customers_col] if c and c in kpi.columns]
    if main_series:
        card_container("Volume & revenue", "Interactive trends over time")
        fig_main = px.line(
            kpi,
            x="order_month",
            y=main_series,
            labels={"order_month": "Month", "value": "Value", "variable": "Metric"},
        )
        fig_main.update_layout(margin=dict(l=10, r=10, t=30, b=10), height=360)
        st.plotly_chart(fig_main, use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)
    else:
        st.warning("No expected KPI columns found for volume/revenue trends.")

    rate_series = [c for c in ["churn_rate", "retention_rate", "repeat_purchase_rate", "conversion_rate_proxy"] if c in kpi.columns]
    if rate_series:
        card_container("Rates", "Churn, retention, repeat, and conversion")
        fig_rates = px.line(
            kpi,
            x="order_month",
            y=rate_series,
            labels={"order_month": "Month", "value": "Rate", "variable": "Metric"},
        )
        fig_rates.update_yaxes(tickformat=".0%")
        fig_rates.update_layout(margin=dict(l=10, r=10, t=30, b=10), height=360)
        st.plotly_chart(fig_rates, use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)
    else:
        st.warning("No expected KPI columns found for rate trends.")


def page_cohort_retention(cohort: pd.DataFrame):
    st.markdown("### Cohort Retention Analysis")
    st.caption("Rows are cohorts by acquisition month; columns are months since acquisition (cohort index).")

    if "cohort_month" not in cohort.columns:
        st.warning("`cohort_month` is missing from cohort data. Re-run the pipeline exports.")
        st.dataframe(cohort, use_container_width=True)
        return

    if cohort.empty:
        st.info("No cohort data available for the selected filters. Try broadening the filters.")
        return

    cohort = cohort.copy()
    cohort["cohort_month"] = pd.to_datetime(cohort["cohort_month"], errors="coerce")
    cohort = cohort.dropna(subset=["cohort_month"]).sort_values("cohort_month")
    if cohort.empty:
        st.info("No cohort data remains after date parsing. Try broadening the filters.")
        return

    month_cols = [c for c in cohort.columns if c != "cohort_month"]
    if not month_cols:
        st.warning("No cohort index columns found.")
        st.dataframe(cohort, use_container_width=True)
        return

    long = cohort.melt(
        id_vars=["cohort_month"],
        value_vars=month_cols,
        var_name="cohort_index",
        value_name="retention_rate",
    )
    long["cohort_index"] = pd.to_numeric(long["cohort_index"], errors="coerce")
    long = long.dropna(subset=["cohort_index"])

    heatmap = (
        alt.Chart(long)
        .mark_rect()
        .encode(
            x=alt.X("cohort_index:O", title="Months Since Acquisition"),
            y=alt.Y("cohort_month:T", title="Cohort Month"),
            color=alt.Color("retention_rate:Q", title="Retention", scale=alt.Scale(scheme="blues")),
            tooltip=[
                alt.Tooltip("cohort_month:T", title="Cohort Month"),
                alt.Tooltip("cohort_index:Q", title="Cohort Index"),
                alt.Tooltip("retention_rate:Q", title="Retention", format=".2%"),
            ],
        )
        .properties(height=420)
    )
    st.caption(f"Filtered cohort rows: {len(cohort):,}")

    card_container("Cohort retention heatmap")
    st.altair_chart(heatmap, use_container_width=True)
    st.markdown("</div>", unsafe_allow_html=True)

    card_container("Cohort retention matrix")
    st.dataframe(cohort, use_container_width=True)
    st.markdown("</div>", unsafe_allow_html=True)


def page_customer_segment_drilldown(segments: pd.DataFrame):
    st.markdown("### Customer Segment Drilldown")

    for col in ["cohort_month", "order_month", "signup_date"]:
        if col in segments.columns:
            segments[col] = pd.to_datetime(segments[col], errors="ignore")

    if "customer_id" in segments.columns:
        dupes = segments["customer_id"].duplicated().sum()
        if dupes > 0:
            st.warning(f"Found {dupes:,} duplicate rows by customer_id. Showing first row per customer.")
            segments = segments.drop_duplicates(subset=["customer_id"], keep="first")

    filters_col, table_col = st.columns([1, 3])

    with filters_col:
        if "churn_segment" in segments.columns:
            churn_options = sorted(segments["churn_segment"].dropna().unique().tolist())
            churn_segment = st.selectbox(
                "Churn Segment",
                options=["All"] + churn_options,
                index=0,
            )
        else:
            churn_segment = "All"
            st.warning("Missing `churn_segment` column in customer_segments.csv")

        if "region" in segments.columns:
            region_options = sorted(segments["region"].dropna().unique().tolist())
            region = st.selectbox(
                "Region",
                options=["All"] + region_options,
                index=0,
            )
        else:
            region = "All"

        if "acquisition_channel" in segments.columns:
            channel_options = sorted(segments["acquisition_channel"].dropna().unique().tolist())
            channel = st.selectbox(
                "Acquisition Channel",
                options=["All"] + channel_options,
                index=0,
            )
        else:
            channel = "All"

        if "subscription_status" in segments.columns:
            subs_options = sorted(segments["subscription_status"].dropna().unique().tolist())
            subscription_status = st.selectbox(
                "Subscription Status",
                options=["All"] + subs_options,
                index=0,
            )
        else:
            subscription_status = "All"

    filtered = segments.copy()
    if churn_segment != "All":
        filtered = filtered[filtered["churn_segment"] == churn_segment]
    if region != "All":
        filtered = filtered[filtered["region"] == region]
    if channel != "All":
        filtered = filtered[filtered["acquisition_channel"] == channel]
    if subscription_status != "All":
        filtered = filtered[filtered["subscription_status"] == subscription_status]

    with table_col:
        card_container(
            "Customer segments",
            f"{len(filtered):,} customers after filters",
        )
        show_cols = [
            c
            for c in [
                "customer_id",
                "region",
                "acquisition_channel",
                "subscription_status",
                "churn_segment",
                "recency_days",
                "frequency",
                "monetary_value",
            ]
            if c in filtered.columns
        ]
        st.dataframe(filtered[show_cols], use_container_width=True)

        csv = filtered.to_csv(index=False).encode("utf-8")
        st.download_button(
            "Download filtered customers as CSV",
            data=csv,
            file_name="customer_segments_filtered.csv",
            mime="text/csv",
        )
        st.markdown("</div>", unsafe_allow_html=True)


def page_churn_driver_summary(churn_summary: pd.DataFrame):
    st.markdown("### Churn Driver Summary")
    if churn_summary.empty:
        st.info("No churn driver data available for the selected filters.")
        return

    card_container("Churn segment comparison", "Average metrics by churn segment")
    st.bar_chart(
        churn_summary.set_index("churn_segment")[["avg_monetary", "avg_recency", "avg_frequency"]]
    )
    st.markdown("</div>", unsafe_allow_html=True)

    card_container("Churn driver table")
    st.dataframe(churn_summary, use_container_width=True)

    csv = churn_summary.to_csv(index=False).encode("utf-8")
    st.download_button(
        "Download churn driver summary as CSV",
        data=csv,
        file_name="churn_drivers_summary.csv",
        mime="text/csv",
    )
    st.markdown("</div>", unsafe_allow_html=True)


def main():
    st.set_page_config(
        page_title="Customer Retention & KPI Analytics",
        layout="wide",
    )
    inject_global_styles()

    with st.container():
        st.markdown(
            """
            <div class="app-header">
                <div class="app-title">Customer Retention & KPI Analytics</div>
                <div class="app-subtitle">Subscription & e-commerce retention, churn risk, and cohort performance</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    if st.sidebar.button("🔄 Refresh data"):
        st.cache_data.clear()
        st.rerun()

    data, last_refreshed, source = load_datasets()

    # Base datasets (still loaded for potential future use, but filters are applied on segments)
    raw_fact_kpi = data["fact_kpi_monthly.csv"]
    raw_cohort = data["cohort_retention_matrix.csv"]
    segments = data["customer_segments.csv"]
    raw_churn_summary = data["churn_drivers_summary.csv"]
    raw_executive = data["executive_summary.csv"]

    st.sidebar.markdown(f"**Data source:** {source}")
    st.sidebar.markdown(f"**Last refreshed:** {last_refreshed.strftime('%Y-%m-%d %H:%M:%S UTC')}")

    # ---- Global filters applied to detailed customer_segments ----
    seg_filters = segments.copy()
    seg_filters["order_month"] = pd.to_datetime(seg_filters.get("order_month", pd.NaT), errors="coerce")

    if "order_month" in seg_filters.columns:
        min_date = seg_filters["order_month"].min().date()
        max_date = seg_filters["order_month"].max().date()
        start_date, end_date = st.sidebar.date_input(
            "Date range",
            value=(min_date, max_date),
            min_value=min_date,
            max_value=max_date,
        )
        seg_filters = seg_filters[
            seg_filters["order_month"].dt.date.between(start_date, end_date, inclusive="both")
        ]
    else:
        start_date = end_date = None

    region_options = sorted(seg_filters["region"].dropna().unique().tolist()) if "region" in seg_filters.columns else []
    channel_options = (
        sorted(seg_filters["acquisition_channel"].dropna().unique().tolist())
        if "acquisition_channel" in seg_filters.columns
        else []
    )
    subs_options = (
        sorted(seg_filters["subscription_status"].dropna().unique().tolist())
        if "subscription_status" in seg_filters.columns
        else []
    )
    segment_options = (
        sorted(seg_filters["churn_segment"].dropna().unique().tolist())
        if "churn_segment" in seg_filters.columns
        else []
    )

    selected_region = st.sidebar.selectbox(
        "Region",
        ["All"] + region_options,
        index=0,
    )
    selected_channel = st.sidebar.selectbox(
        "Acquisition Channel",
        ["All"] + channel_options,
        index=0,
    )
    selected_sub = st.sidebar.selectbox(
        "Subscription Status",
        ["All"] + subs_options,
        index=0,
    )
    selected_segment = st.sidebar.selectbox(
        "Churn Segment",
        ["All"] + segment_options,
        index=0,
    )

    seg_global = seg_filters.copy()
    if selected_region != "All" and "region" in seg_global.columns:
        seg_global = seg_global[seg_global["region"] == selected_region]
    if selected_channel != "All" and "acquisition_channel" in seg_global.columns:
        seg_global = seg_global[seg_global["acquisition_channel"] == selected_channel]
    if selected_sub != "All" and "subscription_status" in seg_global.columns:
        seg_global = seg_global[seg_global["subscription_status"] == selected_sub]
    if selected_segment != "All" and "churn_segment" in seg_global.columns:
        seg_global = seg_global[seg_global["churn_segment"] == selected_segment]

    # ---- Recompute page datasets from filtered segments ----
    # Executive Overview metrics
    exec_df = pd.DataFrame(columns=["metric", "value", "comment"])
    if not seg_global.empty:
        # Latest month within the filtered window
        latest_month = seg_global["order_month"].max()
        latest_mask = seg_global["order_month"] == latest_month
        seg_latest = seg_global[latest_mask]

        latest_revenue = seg_latest.get("monetary_value", seg_latest.get("total_revenue", pd.Series([0]))).sum()
        churn_rate = seg_latest.get("churn_flag", pd.Series([0])).mean()
        high_risk = seg_latest["customer_id"][
            seg_latest.get("churn_segment", pd.Series([])).isin(["at_risk", "churned"])
        ].nunique()
        total_customers = seg_global["customer_id"].nunique()

        exec_df = pd.DataFrame(
            [
                {
                    "metric": "Latest Month Revenue",
                    "value": round(latest_revenue, 2),
                    "comment": "Total revenue in the latest month (filtered).",
                },
                {
                    "metric": "Latest Month Churn Rate",
                    "value": round(float(churn_rate), 4) if not pd.isna(churn_rate) else 0.0,
                    "comment": "Churn rate in the latest month (filtered).",
                },
                {
                    "metric": "High-Risk Customers",
                    "value": int(high_risk),
                    "comment": "Customers in churned/at_risk segments (filtered).",
                },
                {
                    "metric": "Total Customers",
                    "value": int(total_customers),
                    "comment": "Distinct customers in the filtered dataset.",
                },
            ]
        )

    # KPI Trends from filtered segments
    kpi_trends = pd.DataFrame()
    if "order_month" in seg_global.columns:
        kpi_trends = (
            seg_global.groupby("order_month")
            .agg(
                total_revenue=("monetary_value", "sum"),
                total_customers=("customer_id", "nunique"),
                churn_rate=("churn_flag", "mean"),
                high_risk_customers=("churn_segment", lambda s: s.isin(["at_risk", "churned"]).sum()),
            )
            .reset_index()
        )
        kpi_trends["retention_rate"] = 1 - kpi_trends["churn_rate"].fillna(0)

    # Cohort retention matrix from filtered segments
    cohort_matrix = pd.DataFrame()
    if {"cohort_month", "order_month", "customer_id"}.issubset(seg_global.columns):
        cohort = seg_global[["customer_id", "cohort_month", "order_month"]].dropna().copy()
        cohort["cohort_month"] = pd.to_datetime(cohort["cohort_month"])
        cohort["order_month"] = pd.to_datetime(cohort["order_month"])
        cohort["cohort_index"] = (
            (cohort["order_month"].dt.year - cohort["cohort_month"].dt.year) * 12
            + (cohort["order_month"].dt.month - cohort["cohort_month"].dt.month)
            + 1
        )
        cohort_counts = (
            cohort.groupby(["cohort_month", "cohort_index"])["customer_id"]
            .nunique()
            .reset_index(name="active_customers")
        )
        cohort_sizes = (
            cohort_counts[cohort_counts["cohort_index"] == 1][["cohort_month", "active_customers"]]
            .rename(columns={"active_customers": "cohort_size"})
        )
        cohort_counts = cohort_counts.merge(cohort_sizes, on="cohort_month", how="left")
        cohort_counts["retention_rate"] = cohort_counts["active_customers"] / cohort_counts["cohort_size"].replace(0, pd.NA)
        cohort_matrix = cohort_counts.pivot_table(
            index="cohort_month", columns="cohort_index", values="retention_rate"
        ).reset_index().rename_axis(None, axis=1)

    # Churn driver summary from filtered segments
    churn_drivers = pd.DataFrame()
    if "churn_segment" in seg_global.columns:
        churn_drivers = (
            seg_global.groupby("churn_segment")
            .agg(
                customers=("customer_id", "nunique"),
                avg_recency=("recency_days", "mean"),
                avg_frequency=("frequency", "mean"),
                avg_monetary=("monetary_value", "mean"),
                avg_ticket_count=("ticket_count", "mean") if "ticket_count" in seg_global.columns else ("customer_id", "size"),
                avg_session_count=("session_count", "mean") if "session_count" in seg_global.columns else ("customer_id", "size"),
            )
            .reset_index()
        )

    # Temporary debug section
    with st.expander("Debug: active filters and row counts"):
        st.write("Date range:", start_date, "to", end_date)
        st.write("Selected region:", selected_region)
        st.write("Selected channel:", selected_channel)
        st.write("Selected subscription status:", selected_sub)
        st.write("Selected churn segment:", selected_segment)
        st.write("customer_segments rows (before filters):", len(segments))
        st.write("customer_segments rows (after filters):", len(seg_global))
        st.write("Executive Overview source: exec_df (from seg_global)")
        st.write("KPI Trends source: kpi_trends (from seg_global)")
        st.write("Cohort source: cohort_matrix (from seg_global)")
        st.write("Churn Driver Summary source: churn_drivers (from seg_global)")


    page = st.sidebar.radio(
        "Navigate",
        [
            "Executive Overview",
            "KPI Trends",
            "Cohort Retention Analysis",
            "Customer Segment Drilldown",
            "Churn Driver Summary",
        ],
    )

    if page == "Executive Overview":
        page_executive_overview(exec_df)
    elif page == "KPI Trends":
        page_kpi_trends(kpi_trends)
    elif page == "Cohort Retention Analysis":
        page_cohort_retention(cohort_matrix)
    elif page == "Customer Segment Drilldown":
        page_customer_segment_drilldown(seg_global)
    elif page == "Churn Driver Summary":
        page_churn_driver_summary(churn_drivers if not churn_drivers.empty else raw_churn_summary)


if __name__ == "__main__":
    main()

