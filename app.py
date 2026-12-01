"""HW6 — Bigfoot Sightings Across the United States (BFRO).

Streamlit app for IS 445 Homework 6. Two visualizations of the BFRO
Bigfoot Field Researchers Organization sighting reports, built with
Altair/Vega-Lite. Same dataset as Homework 5, but both plots are new:
a map of sighting locations and a month-by-classification heatmap.
"""

import altair as alt
import pandas as pd
import streamlit as st
from vega_datasets import data as vega_data

DATA_URL = (
    "https://raw.githubusercontent.com/UIUC-iSchool-DataViz/"
    "is445_data/main/bfro_reports_fall2022.csv"
)

CLASS_COLORS = {
    "Class A": "#1b7837",  # green — clear sighting
    "Class B": "#762a83",  # purple — possible evidence, no clear sighting
    "Class C": "#e08214",  # orange — second-hand account
}
CLASS_ORDER = ["Class A", "Class B", "Class C"]
MONTH_NAMES = [
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
]


@st.cache_data
def load_data():
    df = pd.read_csv(DATA_URL, parse_dates=["date"])
    df = df.dropna(subset=["date", "latitude", "longitude"]).copy()
    df["year"] = df["date"].dt.year
    df["month"] = df["date"].dt.month
    df["month_name"] = df["month"].apply(lambda m: MONTH_NAMES[m - 1])
    return df


st.set_page_config(page_title="Bigfoot Sightings (BFRO)", layout="wide")
st.title("Bigfoot Sightings Across the United States (BFRO)")
st.write(
    "This app explores 3,797 dated Bigfoot sighting reports collected by the "
    "Bigfoot Field Researchers Organization (BFRO), from 1869 to 2018. "
    "Each report is classified by how convincing the evidence is: "
    "**Class A** is a clear sighting of a Bigfoot-like creature, **Class B** "
    "is possible evidence (sounds, tracks, smells) without a clear sighting, "
    "and **Class C** is a second-hand account. Use the controls in the "
    "sidebar to filter both visualizations."
)

df = load_data()

# ---------------------------------------------------------------- widgets
st.sidebar.header("Filter the sightings")
year_min, year_max = int(df["year"].min()), int(df["year"].max())
year_range = st.sidebar.slider(
    "Year range",
    min_value=year_min,
    max_value=year_max,
    value=(1950, 2018),
    help="Sightings before 1950 are very sparse, so the default starts at 1950.",
)
classes = st.sidebar.multiselect(
    "Classification",
    options=CLASS_ORDER,
    default=CLASS_ORDER,
    help="Pick which classes of report to show.",
)
season = st.sidebar.selectbox(
    "Season",
    options=["All", "Fall", "Spring", "Summer", "Winter", "Unknown"],
    help="Show reports from one season, or all of them.",
)
heatmap_scheme = st.sidebar.radio(
    "Heatmap color scheme",
    options=["blues", "oranges", "greens"],
    help="Change the sequential color scheme of the heatmap below.",
)

filtered = df[
    (df["year"] >= year_range[0])
    & (df["year"] <= year_range[1])
    & (df["classification"].isin(classes))
]
if season != "All":
    filtered = filtered[filtered["season"] == season]

st.sidebar.write(f"Showing **{len(filtered):,}** of {len(df):,} reports.")

if filtered.empty:
    st.warning("No reports match the current filters — widen the year range "
               "or select at least one classification.")
    st.stop()

# ------------------------------------------------------- Plot 1: the map
st.header("Where were Bigfoot sightings reported?")
states = alt.topo_feature(vega_data.us_10m.url, "states")
background = (
    alt.Chart(states)
    .mark_geoshape(fill="lightgray", stroke="white")
    .project(type="albersUsa")
    .properties(width=700, height=450)
)
points = (
    alt.Chart(filtered)
    .mark_circle(size=40, opacity=0.7)
    .encode(
        longitude="longitude:Q",
        latitude="latitude:Q",
        color=alt.Color(
            "classification:N",
            scale=alt.Scale(
                domain=CLASS_ORDER,
                range=[CLASS_COLORS[c] for c in CLASS_ORDER],
            ),
            legend=alt.Legend(title="Classification"),
        ),
        tooltip=[
            alt.Tooltip("date:T", title="Date"),
            alt.Tooltip("state:N", title="State"),
            alt.Tooltip("county:N", title="County"),
            alt.Tooltip("classification:N", title="Classification"),
            alt.Tooltip("season:N", title="Season"),
        ],
    )
)
map_chart = (background + points).properties(
    title="BFRO Bigfoot sightings, one circle per report"
)
st.altair_chart(map_chart, use_container_width=True)

st.markdown(
    """
    **About this map.** Each circle is one dated sighting report, placed at
    the latitude and longitude recorded for it, on top of a map of the United
    States. I used position — the most precise encoding available for
    location — because the interesting question here is *where* sightings
    cluster, and I colored the circles by classification with a categorical
    palette (green for Class A, purple for Class B, orange for Class C) so
    the more convincing reports stand out from the possible-evidence ones
    without implying any ranking between the colors. The Albers USA
    projection keeps the relative sizes of states roughly true, which matters
    because a Mercator map would exaggerate the northern states where many
    sightings happen. The densest clusters are in the Pacific Northwest —
    Washington and Oregon — with a second band through the Great Lakes and
    the Southeast, while the Great Plains are nearly empty. The map is
    interactive through the sidebar: the year slider, classification
    multiselect, and season selector all filter which circles are drawn, so
    you can watch, for example, how the pattern changes when you look only
    at summer Class A reports. If I had more time, I would aggregate
    overlapping circles into counts per county so the densest areas stop
    hiding reports underneath each other, and I would add a click selection
    that highlights one state and shows its reports in a small table.
    """
)

# --------------------------------------------------- Plot 2: the heatmap
st.header("When in the year are sightings reported?")
heat = (
    filtered.groupby(["month", "month_name", "classification"])
    .size()
    .reset_index(name="reports")
)
heatmap = (
    alt.Chart(heat)
    .mark_rect()
    .encode(
        x=alt.X(
            "month_name:O",
            sort=MONTH_NAMES,
            title="Month",
        ),
        y=alt.Y(
            "classification:N",
            sort=CLASS_ORDER,
            title="Classification",
        ),
        color=alt.Color(
            "reports:Q",
            scale=alt.Scale(scheme=heatmap_scheme),
            legend=alt.Legend(title="Reports"),
        ),
        tooltip=[
            alt.Tooltip("month_name:N", title="Month"),
            alt.Tooltip("classification:N", title="Classification"),
            alt.Tooltip("reports:Q", title="Reports"),
        ],
    )
    .properties(
        width=650, height=220, title="Reports by month and classification"
    )
)
text = heatmap.mark_text(baseline="middle").encode(
    text=alt.Text("reports:Q"),
    color=alt.condition(
        alt.datum.reports > heat["reports"].max() * 0.6,
        alt.value("white"),
        alt.value("black"),
    ),
)
st.altair_chart(
    (heatmap + text).properties(title="Reports by month and classification"),
    use_container_width=True,
)

st.markdown(
    """
    **About this heatmap.** Each cell counts how many reports fall in one
    month of the year for one classification, with darker cells meaning more
    reports. I chose a heatmap — a rectangular mark with a sequential color
    scale — because the question is about a two-way pattern (month by
    classification) and color intensity is the clearest way to compare
    twelve months at a glance, with the exact count printed in each cell so
    the color never has to do all the work alone. The counts are highest in
    July and October for both Class A and Class B, and lowest in February,
    which fits a story of more people outdoors in summer and autumn — and
    more hunting-season activity in October — rather than Bigfoot itself
    being seasonal. Class C is barely visible in every month because there
    are only 16 dated Class C reports in the whole dataset, so its row is
    mostly pale. Like the map, this chart responds to the sidebar filters:
    the year range, classification multiselect, and season selector all
    change which reports are counted, and the radio buttons switch the
    color scheme between blues, oranges, and greens. If I had more time, I
    would add a second heatmap of reports by month and *state group* to see
    whether the October peak is a national pattern or driven by a few
    states, and I would normalize by the number of days in each month so
    February's shortness stops looking like a dip.
    """
)

st.divider()
st.markdown(
    "**Data:** Bigfoot Field Researchers Organization (BFRO) reports, "
    "Fall 2022 snapshot — "
    f"[bfro_reports_fall2022.csv]({DATA_URL}) — "
    f"{len(df):,} dated reports with locations, 1869–2018. "
    "950 of the original 4,747 rows had no date or location and were "
    "excluded from both plots."
)
