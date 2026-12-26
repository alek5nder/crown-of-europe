import csv
import io

import matplotlib.pyplot as plt
import plotly.graph_objects as go
import streamlit as st

from operations import (
    HEIGHT_TIERS,
    WIKIPEDIA_URL,
    calculate_stats,
    execution_time,
    fetch_html,
    height_share,
    read_peaks,
    run_pipeline,
    top_peaks,
)

ACCENT = "#1E3A5F"
SLATE_MID = "#64748B"
SLATE_LIGHT = "#CBD5E1"
TEXT_MAIN = "#18181B"
TEXT_MUTED = "#52525B"
BORDER = "#E4E4E7"
SURFACE = "#FFFFFF"
BG_PAGE = "#FAFAFA"

SORT_LABELS = {
    "Wysokość malejąco": "height_desc",
    "Wysokość rosnąco": "height_asc",
    "Państwo A-Z": "country_asc",
    "Szczyt A-Z": "peak_asc",
}

LIMIT_OPTIONS = {
    "5": 5,
    "10": 10,
    "20": 20,
    "Wszystkie": None,
}

CUSTOM_CSS = """
<style>
    .block-container {
        max-width: 1120px;
        padding-top: 2.2rem;
        padding-bottom: 3rem;
    }
    h1, h2, h3 {
        color: #18181B;
        font-weight: 600;
        letter-spacing: -0.02em;
    }
    h1 {
        font-size: 2rem;
        margin-bottom: 0.25rem;
    }
    h2 {
        font-size: 1.15rem;
        margin-top: 1.8rem;
        margin-bottom: 0.6rem;
    }
    .subtitle {
        color: #52525B;
        font-size: 0.95rem;
        margin-bottom: 1.5rem;
    }
    [data-testid="stMetric"] {
        background-color: #FFFFFF;
        border: 1px solid #E4E4E7;
        border-radius: 6px;
        padding: 0.9rem 1rem;
    }
    [data-testid="stMetricLabel"] {
        color: #52525B;
        font-size: 0.82rem;
    }
    [data-testid="stMetricValue"] {
        color: #18181B;
        font-size: 1.45rem;
        font-weight: 600;
    }
    [data-testid="stSidebar"] {
        border-right: 1px solid #E4E4E7;
    }
    .timing-box {
        background-color: #FAFAFA;
        border: 1px solid #E4E4E7;
        border-radius: 6px;
        padding: 0.75rem 0.9rem;
        font-size: 0.85rem;
        color: #18181B;
        line-height: 1.6;
    }
    .timing-muted {
        color: #52525B;
    }
    hr {
        border: none;
        border-top: 1px solid #E4E4E7;
        margin: 1.5rem 0;
    }
</style>
"""


@st.cache_data(show_spinner=False)
def _fetch_and_parse_cached(url: str) -> tuple[list[dict], float]:
    html = fetch_html(url)
    peaks = list(read_peaks(html))
    return peaks, fetch_html.last_duration


@execution_time
def load_peaks_cached(url: str = WIKIPEDIA_URL) -> tuple[list[dict], float]:
    return _fetch_and_parse_cached(url)


def load_peaks_uncached(url: str = WIKIPEDIA_URL) -> tuple[list[dict], float]:
    html = fetch_html(url)
    peaks = list(read_peaks(html))
    return peaks, fetch_html.last_duration


def peaks_to_csv_bytes(rows: list[dict]) -> bytes:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["Państwo", "Szczyt", "Wysokość (m n.p.m.)", "Udział (%)"])
    for row in rows:
        writer.writerow(
            [row["country"], row["peak"], row["height"], f"{row['share_pct']:.2f}"]
        )
    # BOM poprawia odczyt polskich znaków w arkuszach kalkulacyjnych
    return buffer.getvalue().encode("utf-8-sig")


def build_top_peaks_chart(peaks: list[dict]) -> go.Figure:
    top_items = top_peaks(peaks, n=10)
    ordered = list(reversed(top_items))
    labels = [f"{item['peak']} ({item['country']})" for item in ordered]
    heights = [item["height"] for item in ordered]

    fig = go.Figure(
        go.Bar(
            x=heights,
            y=labels,
            orientation="h",
            marker_color=ACCENT,
            text=[f"{h} m" for h in heights],
            textposition="outside",
            textfont={"color": TEXT_MAIN, "size": 11},
            hovertemplate="%{y}<br>Wysokość: %{x} m n.p.m.<extra></extra>",
        )
    )

    max_val = max(heights) if heights else 100
    fig.update_layout(
        height=360,
        margin={"l": 10, "r": 55, "t": 12, "b": 36},
        paper_bgcolor=SURFACE,
        plot_bgcolor=SURFACE,
        font={"family": "sans-serif", "color": TEXT_MAIN, "size": 12},
        xaxis={
            "title": "Wysokość (m n.p.m.)",
            "range": [0, max_val * 1.18],
            "gridcolor": BORDER,
            "zerolinecolor": BORDER,
            "showline": False,
        },
        yaxis={
            "showgrid": False,
            "showline": False,
            "automargin": True,
        },
    )
    return fig


def build_tier_donut_chart(tier_counts: dict[str, int]) -> go.Figure:
    labels = [tier for tier in HEIGHT_TIERS if tier_counts.get(tier, 0) > 0]
    values = [tier_counts[tier] for tier in labels]
    color_map = {
        HEIGHT_TIERS[0]: SLATE_LIGHT,
        HEIGHT_TIERS[1]: SLATE_MID,
        HEIGHT_TIERS[2]: ACCENT,
    }
    colors = [color_map[label] for label in labels]
    total = sum(values)

    fig = go.Figure(
        go.Pie(
            labels=labels,
            values=values,
            hole=0.58,
            sort=False,
            marker={"colors": colors, "line": {"color": SURFACE, "width": 2}},
            textinfo="percent",
            textfont={"size": 12},
            hovertemplate="%{label}<br>Liczba szczytów: %{value} (%{percent})<extra></extra>",
        )
    )
    fig.update_layout(
        height=360,
        margin={"l": 10, "r": 10, "t": 12, "b": 42},
        paper_bgcolor=SURFACE,
        font={"family": "sans-serif", "color": TEXT_MAIN, "size": 12},
        legend={
            "orientation": "h",
            "yanchor": "top",
            "y": -0.05,
            "xanchor": "center",
            "x": 0.5,
        },
        annotations=[
            {
                "text": f"{total}",
                "x": 0.5,
                "y": 0.5,
                "font": {"size": 22, "color": TEXT_MAIN},
                "showarrow": False,
            }
        ],
    )
    return fig


def build_height_histogram(
    all_peaks: list[dict],
    min_height: int,
    mean_height: float,
):
    heights = [item["height"] for item in all_peaks]
    fig, ax = plt.subplots(figsize=(9.2, 3.3), dpi=130)
    fig.patch.set_facecolor(SURFACE)
    ax.set_facecolor(SURFACE)

    if heights:
        ax.hist(
            heights,
            bins=12,
            color=ACCENT,
            alpha=0.88,
            edgecolor=SURFACE,
            linewidth=1.0,
        )
        ax.axvline(
            mean_height,
            color=TEXT_MAIN,
            linestyle="--",
            linewidth=1.3,
            label=f"Średnia ({mean_height:.0f} m)",
        )
        if min_height > 0:
            ax.axvline(
                min_height,
                color=SLATE_MID,
                linestyle=":",
                linewidth=1.6,
                label=f"Próg filtra ({min_height} m)",
            )
        ax.legend(frameon=False, fontsize=9, loc="upper right")

    ax.set_xlabel("Wysokość (m n.p.m.)", fontsize=9.5, color=TEXT_MAIN, labelpad=6)
    ax.set_ylabel("Liczba szczytów", fontsize=9.5, color=TEXT_MAIN, labelpad=6)
    ax.tick_params(colors=TEXT_MUTED, labelsize=8.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(BORDER)
    ax.spines["bottom"].set_color(BORDER)
    ax.yaxis.grid(True, color=BORDER, linewidth=0.7)
    ax.set_axisbelow(True)
    fig.tight_layout()
    return fig


def main() -> None:
    st.set_page_config(
        page_title="Korona Europy",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

    st.title("Korona Europy")
    st.markdown(
        '<div class="subtitle">'
        "Zestawienie najwyższych szczytów państw Europy pobrane z tabeli w polskiej Wikipedii."
        "</div>",
        unsafe_allow_html=True,
    )

    with st.sidebar:
        st.subheader("Filtry")
        limit_label = st.selectbox(
            "Liczba prezentowanych szczytów",
            options=list(LIMIT_OPTIONS.keys()),
            index=3,
        )
        min_height = st.slider(
            "Minimalna wysokość (m)",
            min_value=0,
            max_value=4800,
            value=0,
            step=50,
        )
        sort_label = st.selectbox(
            "Sortowanie",
            options=list(SORT_LABELS.keys()),
            index=0,
        )
        query = st.text_input(
            "Szukaj państwa lub szczytu",
            placeholder="np. Polska, Mont Blanc",
        )

        st.divider()
        st.subheader("Pomiar czasu")
        fetch_fresh = st.button(
            "Pobierz bez pamięci podręcznej",
            use_container_width=True,
        )

    try:
        cached_peaks, first_fetch_duration = load_peaks_cached(WIKIPEDIA_URL)
        cached_call_duration = load_peaks_cached.last_duration
        if "uncached_duration" not in st.session_state:
            st.session_state["uncached_duration"] = first_fetch_duration

        if fetch_fresh:
            all_peaks, fresh_duration = load_peaks_uncached(WIKIPEDIA_URL)
            st.session_state["uncached_duration"] = fresh_duration
        else:
            all_peaks = cached_peaks
    except RuntimeError as exc:
        st.error(f"Nie udało się pobrać danych. {exc}")
        return
    except ValueError as exc:
        st.error(f"Nie udało się odczytać tabeli z Wikipedii. {exc}")
        return

    if not all_peaks:
        st.error("Tabela źródłowa nie zawiera poprawnych rekordów do analizy.")
        return

    all_stats = calculate_stats(all_peaks)
    selected_peaks = run_pipeline(
        all_peaks,
        min_height=min_height,
        query=query,
        sort_mode=SORT_LABELS[sort_label],
        limit=LIMIT_OPTIONS[limit_label],
    )
    selected_stats = calculate_stats(selected_peaks)

    with st.sidebar:
        uncached_time = st.session_state.get("uncached_duration", 0.0)
        st.markdown(
            f"""
            <div class="timing-box">
                <div><span class="timing-muted">Z cache:</span> {cached_call_duration:.4f} s</div>
                <div><span class="timing-muted">Bez cache:</span> {uncached_time:.4f} s</div>
                <div><span class="timing-muted">Potok danych:</span> {run_pipeline.last_duration:.5f} s</div>
                <div><span class="timing-muted">Statystyki:</span> {calculate_stats.last_duration:.5f} s</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Liczba szczytów", f"{selected_stats['count']} / {all_stats['count']}")
    col2.metric(
        "Średnia wysokość",
        f"{selected_stats['avg_height']:.0f} m" if selected_stats["count"] else "-",
    )
    col3.metric(
        "Mediana wysokości",
        f"{selected_stats['median_height']:.0f} m" if selected_stats["count"] else "-",
    )
    if selected_stats["max_peak"] is not None:
        max_item = selected_stats["max_peak"]
        col4.metric("Najwyższy szczyt", f"{max_item['height']} m", max_item["peak"])
    else:
        col4.metric("Najwyższy szczyt", "-")

    if not selected_peaks:
        st.info("Brak szczytów dla wybranych filtrów.")
    else:
        rows_with_share = list(height_share(selected_peaks))
        table_rows = [
            {
                "Państwo": row["country"],
                "Szczyt": row["peak"],
                "Wysokość (m n.p.m.)": row["height"],
                "Udział (%)": row["share_pct"],
            }
            for row in rows_with_share
        ]

        st.subheader("Wybrane szczyty")
        st.dataframe(table_rows, use_container_width=True, hide_index=True)

        st.download_button(
            label="Pobierz CSV",
            data=peaks_to_csv_bytes(rows_with_share),
            file_name="korona_europy.csv",
            mime="text/csv",
        )

        st.subheader("Zestawienie i udział przedziałów")
        left_col, right_col = st.columns([1.45, 1.0], gap="large")
        with left_col:
            st.caption("Top 10 najwyższych szczytów w wybranym zestawie")
            st.plotly_chart(
                build_top_peaks_chart(selected_peaks),
                use_container_width=True,
                config={"displayModeBar": False},
            )
        with right_col:
            st.caption("Udział przedziałów wysokości w wybranym zestawie")
            st.plotly_chart(
                build_tier_donut_chart(selected_stats["tier_counts"]),
                use_container_width=True,
                config={"displayModeBar": False},
            )

    st.subheader("Rozkład wysokości w całej Europie")
    st.caption("Wszystkie pobrane szczyty z zaznaczoną średnią i bieżącym progiem filtra")
    hist_fig = build_height_histogram(all_peaks, min_height, all_stats["avg_height"])
    st.pyplot(hist_fig, use_container_width=True)
    plt.close(hist_fig)


if __name__ == "__main__":
    main()
