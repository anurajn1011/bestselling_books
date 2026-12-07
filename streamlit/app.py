import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Bestsellers Dashboard", layout="wide")

# dbt marts
DB_SCHEMA = "NU_FIVETRAN_DB.NU_FIVETRAN_DB"

# Map source country labels to names Plotly's map understands
COUNTRY_FIX = {"UK": "United Kingdom", "England": "United Kingdom", "US": "United States", "USA": "United States"}

SEASONS = {12: "Winter", 1: "Winter", 2: "Winter", 3: "Spring", 4: "Spring", 5: "Spring", 6: "Summer", 7: "Summer", 8: "Summer", 9: "Fall", 10: "Fall", 11: "Fall"}

@st.cache_data(ttl=3600, show_spinner="Loading from Snowflake")
def load_data() -> pd.DataFrame:
    conn = st.connection("snowflake")
    df = conn.query(f"""
        SELECT f.row_id, f.book_key, f.rank_date, f.book_rank,
               c.country_name AS ranking_country,
               b.book_title, b.publisher,
               a.author_key, a.author_name, a.author_gender
        FROM {DB_SCHEMA}.fct_bestseller_rankings f
        JOIN {DB_SCHEMA}.dim_books b ON f.book_key = b.book_key
        LEFT JOIN {DB_SCHEMA}.dim_countries c ON f.country_of_origin_key = c.country_key
        LEFT JOIN {DB_SCHEMA}.bridge_book_authors br ON f.book_key = br.book_key
        LEFT JOIN {DB_SCHEMA}.dim_authors a ON br.author_key = a.author_key
    """)
    df.columns = df.columns.str.lower()
    df["rank_date"] = pd.to_datetime(df["rank_date"])
    df["season"] = df["rank_date"].dt.month.map(SEASONS)
    df["ranking_country"] = df["ranking_country"].replace(COUNTRY_FIX)
    return df

@st.cache_data(ttl=3600)
def load_nationalities() -> pd.DataFrame:
    conn = st.connection("snowflake")
    n = conn.query(f"SELECT author_key, nationality FROM {DB_SCHEMA}.bridge_author_nationalities")
    n.columns = n.columns.str.lower()
    return n

df = load_data()

# Sidebar navigation
st.sidebar.title("Bestsellers")

if "page" not in st.session_state:
    st.session_state.page = "Popularity"

for name in ["Popularity", "Country", "Publisher"]:
    is_active = st.session_state.page == name
    if st.sidebar.button(name, key=f"nav_{name}", use_container_width=True,
                         type="primary" if is_active else "secondary"):
        st.session_state.page = name
        st.rerun()

page = st.session_state.page

### Popularity
def popularity():
    st.header("Author popularity")

    nats = load_nationalities()

    c1, c2, c3, c4 = st.columns(4)
    top_n = c1.slider("Top N authors", 2, 10, 10)
    nat = c2.multiselect("Nationality", sorted(nats["nationality"].unique()))
    gen = c3.multiselect("Gender", sorted(df["author_gender"].dropna().unique()))
    sea = c4.multiselect("Season", ["Winter", "Spring", "Summer", "Fall"])

    d = df.dropna(subset=["author_name"])
    if nat:
        keep = nats.loc[nats["nationality"].isin(nat), "author_key"]
        d = d[d["author_key"].isin(keep)]
    if gen:
        d = d[d["author_gender"].isin(gen)]
    if sea:
        d = d[d["season"].isin(sea)]
    if d.empty:
        st.info("No data for these filters.")
        return

    totals = d.groupby("author_name")["book_key"].nunique().nlargest(top_n)
    by_rank = (d[d["author_name"].isin(totals.index)]
               .groupby(["author_name", "book_rank"])["book_key"].nunique())

    hover = {}
    for author in totals.index:
        ranks = by_rank.loc[author].sort_index()
        hover[author] = "<br>".join(
            f"Rank {int(r)}: {n} book{'s' if n != 1 else ''}" for r, n in ranks.items())

    plot_df = totals.sort_values().reset_index()  # smallest first so the biggest is on top
    plot_df.columns = ["author", "books"]
    fig = go.Figure(go.Bar(
        x=plot_df["books"], y=plot_df["author"], orientation="h",
        customdata=plot_df["author"].map(hover),
        hovertemplate="<b>%{y}</b><br>Books: %{x}<br><br>%{customdata}<extra></extra>",
    ))
    fig.update_layout(xaxis_title="Number of books in the ranks", yaxis_title="",
                      height=max(350, 50 * len(plot_df)))
    st.plotly_chart(fig, use_container_width=True)
    st.caption("Hover a bar to see how many of the author's books appeared at each rank.")

### Country
def country():
    st.header("Country representation")

    entries = (df.drop_duplicates("row_id").dropna(subset=["ranking_country"])
               .groupby("ranking_country").size().sort_values(ascending=False))
    top5 = entries.head(5)
    pie_df = pd.concat([top5, pd.Series({"Rest": entries.iloc[5:].sum()})]).reset_index()
    pie_df.columns = ["country", "entries"]

    fig = px.pie(pie_df, names="country", values="entries", hole=0.35)
    fig.update_traces(textinfo="percent+label")
    st.plotly_chart(fig, use_container_width=True)

    # Top 3 authors per top-5 country, by distinct books ranked
    d = df[df["ranking_country"].isin(top5.index)].dropna(subset=["author_name"])
    top_auth = (d.groupby(["ranking_country", "author_name"])["book_key"].nunique()
                .reset_index(name="books"))
    lines = {}
    for ctry, g in top_auth.groupby("ranking_country"):
        g = g.sort_values("books", ascending=False).head(3)
        lines[ctry] = "<br>".join(f"{r.author_name} ({r.books})" for r in g.itertuples())

    map_df = top5.reset_index()
    map_df.columns = ["country", "entries"]
    map_df["authors"] = map_df["country"].map(lines).fillna("No author data")

    st.subheader("Where they are")
    fig = go.Figure(go.Choropleth(
        locations=map_df["country"], locationmode="country names",
        z=map_df["entries"], customdata=map_df["authors"],
        colorscale=[[0, "#1e6fd9"], [1, "#ffd23f"]],
        marker_line_color="#000000", marker_line_width=0.6,
        colorbar=dict(title="Entries", tickfont=dict(color="white"),
                      title_font=dict(color="white")),
        hovertemplate="<b>%{location}</b><br>Entries: %{z}<br><br>"
                      "Top authors (books):<br>%{customdata}<extra></extra>",
    ))
    fig.update_layout(
        height=550, margin=dict(l=0, r=0, t=0, b=0),
        paper_bgcolor="black", plot_bgcolor="black",
        geo=dict(
            bgcolor="black",
            showframe=False, showcoastlines=False,
            showland=True, landcolor="#2a2a2a",
            showcountries=True, countrycolor="#555555",
            showocean=True, oceancolor="black",
            showlakes=False,
            projection_type="natural earth",
        ),
    )
    st.plotly_chart(fig, use_container_width=True, theme=None)

### Publisher
def publisher():
    st.header("Publisher popularity")

    nats = load_nationalities()

    c1, c2, c3 = st.columns(3)
    top_n = c1.slider("Number of publishers", 10, 60, 30)
    nat = c2.multiselect("Nationality", sorted(nats["nationality"].unique()), key="pub_nat")
    gen = c3.multiselect("Gender", sorted(df["author_gender"].dropna().unique()), key="pub_gen")

    # Filter at the author level first, then collapse to one row per ranking entry
    d = df.dropna(subset=["publisher"])
    if nat:
        keep = nats.loc[nats["nationality"].isin(nat), "author_key"]
        d = d[d["author_key"].isin(keep)]
    if gen:
        d = d[d["author_gender"].isin(gen)]
    d = d.drop_duplicates("row_id")

    if d.empty:
        st.info("No data for these filters.")
        return

    pub = d.groupby("publisher").agg(
        entries=("row_id", "count"),
        books=("book_key", "nunique"),
        countries=("ranking_country", "nunique"),
        avg_rank=("book_rank", "mean"),
    ).nlargest(top_n, "entries").reset_index()

    fig = px.scatter(
        pub, x="countries", y="books", size="entries", color="avg_rank",
        hover_name="publisher", size_max=70, color_continuous_scale="Viridis_r",
        labels={"countries": "Countries charted in", "books": "Distinct books",
                "entries": "Ranking entries", "avg_rank": "Avg rank"},
    )
    fig.update_layout(height=600)
    st.plotly_chart(fig, use_container_width=True)
    st.caption("Bubble size = number of ranking entries. Colour = average rank (darker is better).")


{"Popularity": popularity, "Country": country, "Publisher": publisher}[page]()