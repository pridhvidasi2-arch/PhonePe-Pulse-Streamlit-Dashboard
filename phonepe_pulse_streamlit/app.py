from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st


# ---------------------------------------------------------
# 1. PAGE SETUP
# ---------------------------------------------------------
st.set_page_config(
    page_title="PhonePe Pulse Analytics",
    page_icon="📱",
    layout="wide"
)

st.title("📱 PhonePe Pulse Data Analytics Dashboard")
st.caption("Explore digital payment transactions and registered-user trends across India (2018–2022).")


# ---------------------------------------------------------
# 2. LOAD THE SIX PROVIDED DATASETS
# ---------------------------------------------------------
DATA_DIR = Path(__file__).parent / "data"


@st.cache_data
def load_data():
    """Read the six prepared PhonePe Pulse CSV files."""
    datasets = {
        "agg_transaction": "aggregated_transaction.csv",
        "agg_user": "aggregated_user.csv",
        "map_transaction": "map_transaction.csv",
        "map_user": "map_user.csv",
        "top_transaction": "top_transaction.csv",
        "top_user": "top_user.csv",
    }

    loaded = {}
    for key, filename in datasets.items():
        path = DATA_DIR / filename
        if not path.exists():
            raise FileNotFoundError(
                f"Missing file: {path}. Keep all six CSV files inside the data folder."
            )
        df = pd.read_csv(path)
        # The supplied CSV files contain an extra index column.
        df = df.loc[:, ~df.columns.str.startswith("Unnamed:")]
        loaded[key] = df

    return loaded


try:
    data = load_data()
except Exception as error:
    st.error(f"Could not load the project data: {error}")
    st.stop()

agg_transaction_all = data["agg_transaction"]
agg_user_all = data["agg_user"]
map_transaction_all = data["map_transaction"]
map_user_all = data["map_user"]
top_transaction_all = data["top_transaction"]
top_user_all = data["top_user"]

required_columns = {
    "agg_transaction": {"states", "year", "quarter", "trans_type", "trans_counts", "amount"},
    "agg_user": {"states", "year", "quarter", "brand", "user_counts"},
    "map_transaction": {"states", "year", "quarter", "district", "trans_counts", "amount"},
    "map_user": {"states", "year", "quarter", "district", "registered_user_counts"},
    "top_transaction": {"states", "year", "quarter", "district", "trans_counts", "amount"},
    "top_user": {"states", "year", "quarter", "district", "registered_user_counts"},
}
for key, required in required_columns.items():
    missing = required - set(data[key].columns)
    if missing:
        st.error(f"The {key} dataset is missing these required columns: {', '.join(sorted(missing))}")
        st.stop()

st.success("All six PhonePe Pulse datasets loaded successfully.")


# ---------------------------------------------------------
# 3. SIDEBAR FILTERS
# ---------------------------------------------------------
st.sidebar.title("🎛️ Dashboard Controls")
st.sidebar.caption("Choose the data you want to explore.")

years = sorted(int(value) for value in agg_transaction_all["year"].dropna().unique())
selected_year = st.sidebar.selectbox("1. Select year", years, index=len(years) - 1)

quarters = ["All quarters", 1, 2, 3, 4]
selected_quarter = st.sidebar.selectbox("2. Select quarter", quarters)

states = ["All states / UTs"] + sorted(agg_transaction_all["states"].dropna().unique())
selected_state = st.sidebar.selectbox("3. Select state / UT", states)

dashboard_section = st.sidebar.selectbox(
    "4. Dashboard section",
    ["Complete dashboard", "Transactions", "Users", "Geographical view", "Business insights"]
)

transaction_metric = st.sidebar.selectbox(
    "5. Transaction measure",
    ["Transaction count", "Transaction value"]
)

user_metric = st.sidebar.selectbox(
    "6. User measure",
    ["Registered users", "Mobile-brand users"]
)

map_metric = st.sidebar.selectbox(
    "7. Map measure",
    ["Transaction value", "Transaction count", "Registered users"]
)

top_n = st.sidebar.selectbox("8. Number of top results", [5, 10, 15, 20], index=1)

trend_metric = st.sidebar.selectbox(
    "9. Trend to compare",
    ["Transaction count", "Transaction value"]
)

breakdown_metric = st.sidebar.selectbox(
    "10. Category breakdown",
    ["Transaction type", "State / UT"]
)

st.sidebar.markdown("---")
st.sidebar.caption("The supplied dataset covers 2018–2022.")


# ---------------------------------------------------------
# 4. APPLY FILTERS ONCE
# ---------------------------------------------------------
def filter_period(df, year=None, quarter=None, state=None):
    result = df.copy()
    if year is not None:
        result = result[result["year"] == year]
    if quarter != "All quarters" and "quarter" in result.columns:
        result = result[result["quarter"] == quarter]
    if state != "All states / UTs" and "states" in result.columns:
        result = result[result["states"] == state]
    return result


# Current-period data powers KPIs and most charts.
at = filter_period(agg_transaction_all, selected_year, selected_quarter, selected_state)
au = filter_period(agg_user_all, selected_year, selected_quarter, selected_state)
mt = filter_period(map_transaction_all, selected_year, selected_quarter, selected_state)
mu = filter_period(map_user_all, selected_year, selected_quarter, selected_state)
tt = filter_period(top_transaction_all, selected_year, selected_quarter, selected_state)
tu = filter_period(top_user_all, selected_year, selected_quarter, selected_state)

if at.empty:
    st.warning("No transaction records match these filters. Please change the year, quarter or state.")
    st.stop()


# ---------------------------------------------------------
# 5. KPI CARDS
# ---------------------------------------------------------
total_transactions = at["trans_counts"].sum()
total_value = at["amount"].sum()
state_count = at["states"].nunique()
registered_users = mu["registered_user_counts"].sum() if not mu.empty else 0

st.subheader(f"Key Performance Indicators — {selected_year}")
k1, k2, k3, k4 = st.columns(4)
k1.metric("Total transactions", f"{total_transactions:,.0f}")
k2.metric("Transaction value", f"₹{total_value:,.0f}")
k3.metric("States / UTs represented", f"{state_count:,}")
k4.metric("Registered users in map data", f"{registered_users:,.0f}")


# ---------------------------------------------------------
# 6. YEAR-ON-YEAR TREND
# Keep all years here so the selected year filter does not
# collapse the historical trend to a single point.
# ---------------------------------------------------------
st.subheader("Transaction growth over time")
trend_source = agg_transaction_all.copy()
if selected_state != "All states / UTs":
    trend_source = trend_source[trend_source["states"] == selected_state]
if selected_quarter != "All quarters":
    trend_source = trend_source[trend_source["quarter"] == selected_quarter]

trend_column = "trans_counts" if trend_metric == "Transaction count" else "amount"
yearly = (
    trend_source.groupby("year", as_index=False)[trend_column]
    .sum()
    .sort_values("year")
)
trend_title = "Year-wise transaction count" if trend_metric == "Transaction count" else "Year-wise transaction value"
trend_fig = px.line(yearly, x="year", y=trend_column, markers=True, title=trend_title)
trend_fig.update_xaxes(dtick=1)
trend_fig.update_layout(xaxis_title="Year", yaxis_title=trend_metric)
st.plotly_chart(trend_fig, use_container_width=True)

if len(yearly) >= 2:
    previous = yearly.iloc[-2][trend_column]
    latest = yearly.iloc[-1][trend_column]
    if previous:
        yoy = (latest - previous) / previous * 100
        st.caption(f"Latest available year-over-year change in this selection: {yoy:,.2f}% (compares the last two years in the selected trend).")


# ---------------------------------------------------------
# 7. TRANSACTION ANALYSIS
# ---------------------------------------------------------
show_transactions = dashboard_section in ["Complete dashboard", "Transactions"]
show_users = dashboard_section in ["Complete dashboard", "Users"]
show_geo = dashboard_section in ["Complete dashboard", "Geographical view"]
show_insights = dashboard_section in ["Complete dashboard", "Business insights"]

if show_transactions:
    st.header("Transaction analysis")
    left, right = st.columns(2)

    with left:
        state_value = at.groupby("states", as_index=False)["amount"].sum().sort_values("amount", ascending=False).head(top_n)
        state_count_df = at.groupby("states", as_index=False)["trans_counts"].sum().sort_values("trans_counts", ascending=False).head(top_n)
        if transaction_metric == "Transaction value":
            bar_data, y_col, bar_title = state_value, "amount", f"Top {top_n} states by transaction value"
        else:
            bar_data, y_col, bar_title = state_count_df, "trans_counts", f"Top {top_n} states by transaction count"
        fig_state = px.bar(bar_data, x="states", y=y_col, title=bar_title, labels={"states": "State / UT", y_col: transaction_metric})
        fig_state.update_layout(xaxis_tickangle=-35)
        st.plotly_chart(fig_state, use_container_width=True)

    with right:
        if breakdown_metric == "Transaction type":
            category_data = at.groupby("trans_type", as_index=False)["trans_counts"].sum().sort_values("trans_counts", ascending=False)
            fig_category = px.pie(category_data, names="trans_type", values="trans_counts", hole=0.45, title="Transaction share by type")
        else:
            category_data = at.groupby("states", as_index=False)["trans_counts"].sum().sort_values("trans_counts", ascending=False).head(top_n)
            fig_category = px.bar(category_data, x="states", y="trans_counts", title=f"Top {top_n} states by transaction count")
            fig_category.update_layout(xaxis_tickangle=-35)
        st.plotly_chart(fig_category, use_container_width=True)

    quarter_data = (
        filter_period(agg_transaction_all, selected_year, "All quarters", selected_state)
        .groupby("quarter", as_index=False)["trans_counts"].sum()
        .sort_values("quarter")
    )
    quarter_fig = px.bar(quarter_data, x="quarter", y="trans_counts", title=f"Quarter-wise transaction count — {selected_year}")
    quarter_fig.update_xaxes(dtick=1)
    st.plotly_chart(quarter_fig, use_container_width=True)

    st.subheader("District transaction leaders")
    if not mt.empty:
        district_tx = mt.groupby("district", as_index=False)[["trans_counts", "amount"]].sum()
        district_tx = district_tx.sort_values("amount", ascending=False).head(top_n)
        district_fig = px.bar(district_tx, x="district", y="amount", title=f"Top {top_n} districts by transaction value")
        district_fig.update_layout(xaxis_tickangle=-40)
        st.plotly_chart(district_fig, use_container_width=True)
    else:
        st.info("No district transaction records match the current filters.")


# ---------------------------------------------------------
# 8. USER ANALYSIS
# ---------------------------------------------------------
if show_users:
    st.header("User analysis")
    user_left, user_right = st.columns(2)

    with user_left:
        if user_metric == "Mobile-brand users":
            brand_data = au.groupby("brand", as_index=False)["user_counts"].sum().sort_values("user_counts", ascending=False).head(top_n)
            user_fig = px.bar(brand_data, x="brand", y="user_counts", title=f"Top {top_n} mobile brands by users")
            user_fig.update_layout(xaxis_tickangle=-30)
            st.plotly_chart(user_fig, use_container_width=True)
        else:
            district_data = mu.groupby("district", as_index=False)["registered_user_counts"].sum().sort_values("registered_user_counts", ascending=False).head(top_n)
            user_fig = px.bar(district_data, x="district", y="registered_user_counts", title=f"Top {top_n} districts by registered users")
            user_fig.update_layout(xaxis_tickangle=-35)
            st.plotly_chart(user_fig, use_container_width=True)

    with user_right:
        state_users = mu.groupby("states", as_index=False)["registered_user_counts"].sum().sort_values("registered_user_counts", ascending=False).head(top_n)
        state_user_fig = px.bar(state_users, x="states", y="registered_user_counts", title=f"Top {top_n} states by registered users")
        state_user_fig.update_layout(xaxis_tickangle=-35)
        st.plotly_chart(state_user_fig, use_container_width=True)

    st.subheader("Top districts by transaction activity")
    if not tt.empty:
        top_districts = tt.groupby("district", as_index=False)[["trans_counts", "amount"]].sum().sort_values("trans_counts", ascending=False).head(top_n)
        top_district_fig = px.bar(top_districts, x="district", y="trans_counts", title=f"Top {top_n} districts by transaction count")
        top_district_fig.update_layout(xaxis_tickangle=-40)
        st.plotly_chart(top_district_fig, use_container_width=True)


# ---------------------------------------------------------
# 9. GEOGRAPHICAL VIEW
# The provided files contain state/district names but no
# latitude/longitude. Plotly's geographic scatter uses
# documented approximate state-centre coordinates.
# ---------------------------------------------------------
if show_geo:
    st.header("India geographical view")
    st.caption("Bubble locations use approximate state/UT centre coordinates. Bubble size and colour represent the selected measure; this is a state-level view, not a district-boundary map.")

    state_centres = {
        "andaman-&-nicobar-islands": (11.7401, 92.6586),
        "andhra-pradesh": (15.9129, 79.7400),
        "arunachal-pradesh": (28.2180, 94.7278),
        "assam": (26.2006, 92.9376),
        "bihar": (25.0961, 85.3131),
        "chandigarh": (30.7333, 76.7794),
        "chhattisgarh": (21.2787, 81.8661),
        "dadra-&-nagar-haveli-&-daman-&-diu": (20.1809, 73.0169),
        "delhi": (28.7041, 77.1025),
        "goa": (15.2993, 74.1240),
        "gujarat": (22.2587, 71.1924),
        "haryana": (29.0588, 76.0856),
        "himachal-pradesh": (31.1048, 77.1734),
        "jammu-&-kashmir": (33.7782, 76.5762),
        "jharkhand": (23.6102, 85.2799),
        "karnataka": (15.3173, 75.7139),
        "kerala": (10.8505, 76.2711),
        "ladakh": (34.1526, 77.5771),
        "lakshadweep": (10.5667, 72.6417),
        "madhya-pradesh": (22.9734, 78.6569),
        "maharashtra": (19.7515, 75.7139),
        "manipur": (24.6637, 93.9063),
        "meghalaya": (25.4670, 91.3662),
        "mizoram": (23.1645, 92.9376),
        "nagaland": (26.1584, 94.5624),
        "odisha": (20.9517, 85.0985),
        "puducherry": (11.9416, 79.8083),
        "punjab": (31.1471, 75.3412),
        "rajasthan": (27.0238, 74.2179),
        "sikkim": (27.5330, 88.5122),
        "tamil-nadu": (11.1271, 78.6569),
        "telangana": (18.1124, 79.0193),
        "tripura": (23.9408, 91.9882),
        "uttar-pradesh": (26.8467, 80.9462),
        "uttarakhand": (30.0668, 79.0193),
        "west-bengal": (22.9868, 87.8550),
    }

    if map_metric == "Transaction value":
        geo_data = at.groupby("states", as_index=False)["amount"].sum()
        geo_column = "amount"
    elif map_metric == "Transaction count":
        geo_data = at.groupby("states", as_index=False)["trans_counts"].sum()
        geo_column = "trans_counts"
    else:
        geo_data = mu.groupby("states", as_index=False)["registered_user_counts"].sum()
        geo_column = "registered_user_counts"

    geo_data["latitude"] = geo_data["states"].map(lambda state: state_centres.get(state, (None, None))[0])
    geo_data["longitude"] = geo_data["states"].map(lambda state: state_centres.get(state, (None, None))[1])
    geo_data["state_label"] = geo_data["states"].str.replace("-", " ", regex=False).str.title()
    geo_data = geo_data.dropna(subset=["latitude", "longitude"])

    if not geo_data.empty:
        geo_fig = px.scatter_geo(
            geo_data,
            lat="latitude",
            lon="longitude",
            size=geo_column,
            color=geo_column,
            hover_name="state_label",
            hover_data={geo_column: ":,.0f", "latitude": False, "longitude": False},
            scope="asia",
            title=f"State-wise India map — {map_metric}",
            size_max=35,
        )
        geo_fig.update_geos(
            center={"lat": 22.5, "lon": 82.0},
            lataxis_range=[5, 38],
            lonaxis_range=[67, 98],
            showcountries=True,
            showland=True,
            landcolor="rgb(243, 246, 250)",
            countrycolor="gray",
        )
        geo_fig.update_layout(height=620, margin={"l": 0, "r": 0, "t": 55, "b": 0})
        st.plotly_chart(geo_fig, use_container_width=True)
    else:
        st.info("No geographic records match the current filters.")


# ---------------------------------------------------------
# 10. BUSINESS INSIGHTS
# ---------------------------------------------------------
if show_insights:
    st.header("Business insights")
    best_state = at.groupby("states")["amount"].sum().idxmax()
    best_state_value = at.groupby("states")["amount"].sum().max()
    best_type = at.groupby("trans_type")["trans_counts"].sum().idxmax()
    best_type_count = at.groupby("trans_type")["trans_counts"].sum().max()

    insight_a, insight_b = st.columns(2)
    insight_a.info(
        f"**Highest transaction-value state/UT:** {best_state.replace('-', ' ').title()} "
        f"with ₹{best_state_value:,.0f} in the selected period."
    )
    insight_b.info(
        f"**Most common transaction category:** {best_type}, "
        f"with {best_type_count:,.0f} transactions in the selected period."
    )

    if not mu.empty:
        leading_user_state = mu.groupby("states")["registered_user_counts"].sum().idxmax()
        leading_user_count = mu.groupby("states")["registered_user_counts"].sum().max()
        st.info(
            f"**Highest registered-user state/UT in the map dataset:** "
            f"{leading_user_state.replace('-', ' ').title()} "
            f"({leading_user_count:,.0f} registered users in the selected period)."
        )

    st.caption("Insights are calculated from the supplied prepared CSV files and update when the filters change.")


# ---------------------------------------------------------
# 11. DATA TABLES / DOWNLOAD
# ---------------------------------------------------------
with st.expander("View filtered transaction records"):
    st.dataframe(at, use_container_width=True)
    csv_bytes = at.to_csv(index=False).encode("utf-8")
    st.download_button(
        "Download filtered transaction data (CSV)",
        data=csv_bytes,
        file_name=f"phonepe_transactions_{selected_year}.csv",
        mime="text/csv",
    )

st.markdown("---")
st.caption("PhonePe Pulse educational analytics project | Data supplied in the project assignment.")
