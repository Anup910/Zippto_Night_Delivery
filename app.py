import os
import re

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

trend, drill, exp, forecast, ask = st.tabs(["Weekly trend", "Drill-down", "Experiment", "Forecast", "Ask the data"])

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

with forecast:
    st.caption("Night orders per day: actuals since launch and a 4-week forecast with an approximate 80% daily range. "
               "Responds to the city filter only.")
    if not os.path.exists("data/forecast.csv"):
        st.info("Forecast file not found.")
    else:
        fc = pd.read_csv("data/forecast.csv", parse_dates=["day"])
        fc = fc[fc.city.isin(cities)]
        for name, d in fc.groupby("city"):
            st.subheader(name)
            st.line_chart(d.set_index("day")[["actual", "forecast", "low", "high"]])
        night_all = orders[(orders.period == "night") & (orders.week >= 9)]
        stores_per_city = night_all.groupby("city").store_id.nunique()
        per_store = fc.dropna(subset=["forecast"]).groupby("city").forecast.mean() / stores_per_city
        check = pd.DataFrame({
            "forecast_orders_per_store_night": per_store.dropna(),
            "breakeven_as_run": 2300 / night_all.margin_before_store.mean(),
            "breakeven_at_control_margin": 2300 / night_all[night_all.grp == "control"].margin_before_store.mean(),
        })
        st.subheader("Will a night store cover its ₹2,300 cost?")
        st.dataframe(check.round(1), width="stretch")
        st.caption("The control-group column assumes every order pays the night fee. It does not adjust the "
                   "forecast for the fewer orders that a fee would bring.")


CITY_WORDS = {"bengaluru": "Bengaluru", "bangalore": "Bengaluru", "blr": "Bengaluru", "mumbai": "Mumbai",
              "bombay": "Mumbai", "gurugram": "Gurugram", "gurgaon": "Gurugram", "hyderabad": "Hyderabad",
              "hyd": "Hyderabad"}
METRICS = [  # order matters: the first match wins
    ("refund rate", r"refund"),
    ("net GMV", r"net gmv"),
    ("AOV", r"\baov\b|average order value|basket"),
    ("on-time %", r"on[- ]?time"),
    ("margin", r"margin|profit|loss|lose|burn"),
    ("repeat rate", r"repeat"),
    ("night share", r"(share|proportion|percentage|%).*night|night.*(share|proportion)"),
    ("GMV", r"\bgmv\b|\bsales\b"),
    ("orders", r"\borders?\b"),
]
UNSUPPORTED = r"\b(why|should|predict|forecast|month|weekend|yesterday|today|last week|promo|rider|discount|" \
              r"revenue|fee|per day|day of week|delhi|pune|chennai|kolkata|noida|conversion)\b"


def parse(question):
    q = question.lower()
    bad = re.search(UNSUPPORTED, q)
    metric = next((name for name, pattern in METRICS if re.search(pattern, q)), None)
    if bad or metric is None:
        return None
    spec = {"metric": metric}
    spec["cities"] = sorted({v for k, v in CITY_WORDS.items() if re.search(rf"\b{k}\b", q)})
    night, day = re.search(r"\bnights?\b", q), re.search(r"\bday(time)?\b", q)
    spec["period"] = None if metric == "night share" or bool(night) == bool(day) else ("night" if night else "day")
    weeks_match = re.search(r"weeks?\s*(\d+)(?:\s*(?:to|-|and)\s*(\d+))?", q)
    if weeks_match:
        first = int(weeks_match.group(1))
        spec["weeks"] = (first, int(weeks_match.group(2) or first))
    elif re.search(r"before (the )?launch|pre[- ]launch", q):
        spec["weeks"] = (1, 8)
    elif re.search(r"all (16 )?weeks|all time|overall since august", q):
        spec["weeks"] = (1, 16)
    else:
        spec["weeks"] = (9, 16)
    free, control = "free" in q, "control" in q
    spec["group"] = None if free == control else ("free_delivery" if free else "control")

    by = []
    if re.search(r"(by|each|per|which|every) (city|cities)|cities", q):
        by.append("city")
    if re.search(r"(by|each|which|every|per) stores?\b", q):
        by.append("store_id")
    if re.search(r"by week|weekly|each week|per week|trend", q):
        by.append("week")
    if re.search(r"by hour|hourly|each hour|which hour", q):
        by.append("hour")
    if spec["period"] is None and metric != "night share" and (night and day):
        by.append("period")
    if (free and control) or re.search(r"by group|experiment group", q):
        by.append("grp")
    spec["by"] = by
    spec["ascending"] = bool(re.search(r"worst|lowest|least|most negative|fewest|smallest", q))
    spec["total"] = metric == "margin" and "total" in q
    return spec


def answer(spec):
    d = orders[orders.week.between(*spec["weeks"])]
    if spec["cities"]:
        d = d[d.city.isin(spec["cities"])]
    if spec["period"]:
        d = d[d.period == spec["period"]]
    if spec["group"]:
        d = d[d.grp == spec["group"]]
    by, metric = spec["by"], spec["metric"]
    if d.empty:
        return None
    d = d.assign(all="All")
    keys = by or ["all"]
    g = d.groupby(keys)
    if metric == "orders":
        out = g.size()
    elif metric == "GMV":
        out = g.gmv.sum()
    elif metric == "AOV":
        out = g.gmv.mean()
    elif metric == "on-time %":
        out = g.on_time.mean() * 100
    elif metric == "margin":
        out = g.margin.sum() if spec["total"] else g.margin.mean()
    elif metric == "night share":
        out = g.period.apply(lambda x: (x == "night").mean() * 100)
    elif metric == "repeat rate":
        n = d.groupby(keys + ["customer_id"]).size()
        out = (n >= 2).groupby(level=list(range(len(keys)))).mean() * 100
    else:  # refund rate and net GMV need the refunds file
        if not set(by) <= {"city", "week", "period", "grp"} or not os.path.exists("data/refunds.csv"):
            return None
        r = pd.read_csv("data/refunds.csv")
        r = r[r.week.between(*spec["weeks"])]
        if spec["cities"]:
            r = r[r.city.isin(spec["cities"])]
        if spec["period"]:
            r = r[r.period == spec["period"]]
        if spec["group"]:
            r = r[r.grp == spec["group"]]
        refund = r.assign(all="All").groupby(keys).refund.sum().reindex(g.size().index, fill_value=0)
        gmv = g.gmv.sum()
        out = gmv - refund if metric == "net GMV" else refund / gmv * 100
    out = out.rename(metric).round(2).reset_index()
    if not set(by) & {"week", "hour"}:
        out = out.sort_values(metric, ascending=spec["ascending"])
    return out


with ask:
    st.caption("A keyword-based question box (not an AI model). It ignores the sidebar filters and reads them "
               "from your question. If no period is given, it uses weeks 9-16.")
    examples = ["", "What is the margin per order for night vs day?", "Net GMV by city since launch",
                "Which city has the worst night margin?", "On-time % by city at night",
                "Night orders by week for free delivery vs control", "What share of orders are night orders?",
                "Refund rate night and day"]
    picked = st.selectbox("Try an example", examples)
    question = st.text_input("Or type your own question", value=picked)
    if question:
        spec = parse(question)
        result = answer(spec) if spec else None
        if result is None:
            st.warning("I can't answer that. Ask about orders, GMV, net GMV, AOV, margin, on-time %, repeat rate, "
                       "refund rate or night share, by city, store, week, hour or experiment group.")
        else:
            st.write(f"**Read as:** {spec['metric']} | cities: {', '.join(spec['cities']) or 'all'} | "
                     f"period: {spec['period'] or 'night and day'} | weeks {spec['weeks'][0]}-{spec['weeks'][1]} | "
                     f"group: {spec['group'] or 'both'} | split by: {', '.join(spec['by']) or 'nothing'}"
                     f"{' | total, not per order' if spec['total'] else ''}")
            st.dataframe(result, width="stretch", hide_index=True)
