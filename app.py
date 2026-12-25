import pandas as pd
import streamlit as st

st.set_page_config(page_title="Zippto Night Owl", layout="wide")


@st.cache_data
def load():
    return (pd.read_parquet("data/orders.parquet"),
            pd.read_csv("data/users.csv"))


orders, users = load()

st.title("Zippto Night Owl: should nights stay open?")
st.caption("Cleaned, delivered orders. Weeks 9-16 are since the 28 Sep 2026 launch. "
           "Margin follows the cost sheet (refunds not deducted); night store cost is spread "
           "over each store's orders that week.")

st.sidebar.header("Filters")
cities = st.sidebar.multiselect("City", sorted(orders.city.unique()), default=sorted(orders.city.unique()))
band_order = ["Night 00-04", "Morning 04-12", "Afternoon 12-17", "Evening 17-24"]
bands = st.sidebar.multiselect("Hour band", band_order, default=band_order)
weeks = st.sidebar.slider("Week", 1, 16, (9, 16))
groups = st.sidebar.multiselect("Experiment group", ["control", "free_delivery"], default=["control", "free_delivery"])

f = orders[orders.city.isin(cities) & orders.band.isin(bands)
           & orders.week.between(*weeks) & orders.grp.isin(groups)]
if f.empty:
    st.warning("No orders match these filters.")
    st.stop()


def summarise(d, by):
    g = d.groupby(by, observed=True)
    out = g.agg(orders=("gmv", "size"), gmv=("gmv", "sum"), aov=("gmv", "mean"),
                margin_per_order=("margin", "mean"), on_time_pct=("on_time", "mean"))
    out["on_time_pct"] *= 100
    per_customer = d.groupby(by + ["customer_id"], observed=True).size()
    out["repeat_rate_pct"] = (per_customer >= 2).groupby(level=list(range(len(by)))).mean() * 100
    return out.round(2)


per_customer = f.groupby("customer_id").size()
k = st.columns(6)
k[0].metric("Orders", f"{len(f):,}")
k[1].metric("GMV", f"₹{f.gmv.sum() / 1e7:,.2f} Cr")
k[2].metric("AOV", f"₹{f.gmv.mean():,.2f}")
k[3].metric("Margin / order", f"₹{f.margin.mean():,.2f}")
k[4].metric("Repeat rate", f"{(per_customer >= 2).mean() * 100:.1f}%")
k[5].metric("On-time", f"{f.on_time.mean() * 100:.1f}%")

trend, drill, exp = st.tabs(["Weekly trend", "Drill-down", "Experiment"])

with trend:
    for label, col, how in [("Orders", "gmv", "size"), ("Margin per order (₹)", "margin", "mean"),
                            ("AOV (₹)", "gmv", "mean"), ("On-time share", "on_time", "mean")]:
        st.subheader(label)
        st.line_chart(f.groupby(["week", "period"])[col].agg(how).unstack())

with drill:
    st.subheader("1. By city")
    st.dataframe(summarise(f, ["city"]), width="stretch")
    city = st.selectbox("2. Pick a city to see its stores", sorted(f.city.unique()))
    fc = f[f.city == city]
    st.dataframe(summarise(fc, ["store_id"]), width="stretch")
    store = st.selectbox("3. Pick a store to see its hours", sorted(fc.store_id.unique()))
    st.dataframe(summarise(fc[fc.store_id == store], ["hour"]), width="stretch")

with exp:
    st.caption("Per assigned user, including users with no orders. Responds to city, week and group filters; "
               "the hour band filter does not apply here.")
    e = orders[orders.city.isin(cities) & orders.week.between(*weeks) & orders.grp.isin(groups)]
    n = users[users.city.isin(cities) & users.grp.isin(groups)].groupby("grp").users.sum()
    night = e[e.period == "night"]
    totals = pd.DataFrame({
        "assigned_users": n,
        "night_orders_per_user": night.groupby("grp").size() / n,
        "all_orders_per_user": e.groupby("grp").size() / n,
        "margin_per_user_before_store_cost": e.groupby("grp").margin_before_store.sum() / n,
    })
    st.dataframe(totals.round(4), width="stretch")
    st.subheader("Night orders per assigned user, by week")
    st.line_chart(night.groupby(["week", "grp"]).size().unstack().div(n, axis=1))
