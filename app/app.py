"""AttributionLab demo.  streamlit run app/app.py"""

import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from attributionlab.pipeline import SQL, build  # noqa: E402
from attributionlab.simulate import raw_tables  # noqa: E402

METHOD = {"last_click": "Last click", "first_click": "First click", "linear": "Equal credit", "time_decay": "Time decay",
          "position_based": "40 / 20 / 40"}
WORLD = {"free_rider": "World A", "works": "World B"}
st.set_page_config(page_title="AttributionLab", page_icon="🔀", layout="wide")
st.title("🔀 AttributionLab")
st.markdown("**Which channel would you cut?** The same clicks and orders, credited five ways in SQL, next to the truth.")
st.caption("A made-up shop: 60,000 people, 60 days. We know the truth only because the data is simulated.")


@st.cache_data(show_spinner="Running the SQL models…")
def tables(world: str) -> dict[str, pd.DataFrame]:
    con = build(tables=raw_tables(world=world))
    out = {t: con.execute(f"from {t}").df() for t in ("channel_report", "funnel")}
    con.close()
    return out


def nice(channel: str) -> str:
    return channel.replace("_", " ").capitalize()


choose, worlds, funnel, sql = st.tabs(["Make the cut", "Why reports can't tell", "Funnel", "Read the SQL"])

with choose:
    left, right = st.columns([2, 1])
    method = left.radio("How should a sale be credited?", list(METHOD), format_func=METHOD.get, horizontal=True)
    report = tables("free_rider")["channel_report"]
    one = report[report["method"] == method].sort_values("rank_best_first")
    real = report[report["method"] == "truth"].set_index("channel")
    show = right.toggle("Show the truth")
    names = [nice(c) for c in one["channel"]]
    fig = go.Figure()
    fig.add_bar(y=names, x=one["cost_per_order"], orientation="h", name=f"{METHOD[method]} report", marker_color="#257de0",
                text=[f"${v:,.0f}" for v in one["cost_per_order"]], textposition="outside", hovertemplate="$%{x:,.2f}")
    if show:
        fig.add_bar(y=names, x=real.loc[one["channel"], "cost_per_order"], orientation="h", name="Truth", marker_color="#f47230",
                    text=[f"${v:,.0f}" for v in real.loc[one["channel"], "cost_per_order"]], textposition="outside",
                    hovertemplate="$%{x:,.2f}")
    fig.update_layout(title="Cost per order ($). Lower looks better", height=430, bargap=0.35, bargroupgap=0.08, plot_bgcolor="#ffffff",
                      font_color="#191919", legend={"orientation": "h", "y": -0.12}, showlegend=show, margin={"l": 10, "r": 40, "t": 50, "b": 10})
    fig.update_yaxes(autorange="reversed")
    fig.update_xaxes(gridcolor="#e7e7e7", zerolinecolor="#c2c2c2")
    st.plotly_chart(fig, width="stretch")
    cut = one.iloc[-1]["channel"]
    lost = int(real.loc[cut, "orders"])
    st.info(f"This report says: cut **{nice(cut)}**. In this shop that saves **${real.loc[cut, 'spend']:,.0f}** and loses **{lost} orders**.")
    if show:
        worst = real["cost_per_order"].idxmax()
        st.success(f"The truth says: cut **{nice(worst)}**. That saves **${real.loc[worst, 'spend']:,.0f}** and loses only "
                   f"**{int(real.loc[worst, 'orders'])} orders**. Most of those buyers were coming anyway.")

with worlds:
    st.markdown("Two shops with similar reports. In **World A**, brand search mostly catches people who were going to buy anyway. "
                "In **World B**, those ads really win the sale.")
    rows = []
    for w, label in WORLD.items():
        r = tables(w)["channel_report"].query("channel == 'brand_search'").set_index("method")["cost_per_order"]
        rows.append({"Shop": label} | {METHOD[m]: r[m] for m in METHOD} | {"Truth": r["truth"]})
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch",
                 column_config={c: st.column_config.NumberColumn(format="$%.2f") for c in [*METHOD.values(), "Truth"]})
    st.caption("Cost per order for brand search.")
    st.markdown("**No report can tell you which shop you are in**, because clicks show who was *there*, not who was *persuaded*. "
                "Across 20 simulated shops of each kind, every method gave the same advice in both worlds:")
    res = pd.read_csv(ROOT / "data" / "results.csv")
    res["method"] = res["method"].map(METHOD | {"truth": "Truth"})
    wide = res.pivot(index="method", columns="world", values=["usual_cut", "picks_right_cut"]).loc[[*METHOD.values(), "Truth"]]
    st.dataframe(pd.DataFrame({
        "Method": wide.index, "Advice in World A": wide["usual_cut", "free_rider"].map(nice), "Right?": wide["picks_right_cut", "free_rider"] == 1,
        "Advice in World B": wide["usual_cut", "works"].map(nice), "Right? ": wide["picks_right_cut", "works"] == 1,
    }), hide_index=True, width="stretch")
    st.markdown("The way out is a test: switch the ads off in some places and compare. That is the next project, "
                "[LiftLab](https://github.com/ArunVijayNura/liftlab).")

with funnel:
    f = tables("free_rider")["funnel"].rename(columns={
        "first_channel": "First ad clicked", "people": "People", "saw_product": "Saw a product", "added_to_cart": "Added to cart",
        "bought": "Bought", "bought_pct": "Bought (%)"})
    f["First ad clicked"] = f["First ad clicked"].map(nice)
    st.dataframe(f, hide_index=True, width="stretch")
    st.markdown("Brand search converts best **because its visitors had already decided**. A high conversion rate is not proof that an ad works.")

with sql:
    files = sorted((SQL / "models").glob("*.sql")) + sorted((SQL / "checks").glob("*.sql"))
    pick = st.selectbox("File", files, format_func=lambda f: f"{f.parent.name} / {f.name}", index=3)
    st.code(pick.read_text(), language="sql", line_numbers=True)
