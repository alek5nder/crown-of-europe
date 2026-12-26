import sys

from operations import (
    WIKIPEDIA_URL,
    calculate_stats,
    fetch_html,
    height_share,
    read_peaks,
    run_pipeline,
    to_peak_tuples,
)


def main() -> int:
    try:
        html = fetch_html(WIKIPEDIA_URL)
        all_peaks = list(read_peaks(html))
    except (RuntimeError, ValueError) as exc:
        print(f"Błąd pobierania lub odczytu danych: {exc}", file=sys.stderr)
        return 1

    if not all_peaks:
        print("Nie udało się odczytać żadnych poprawnych rekordów.", file=sys.stderr)
        return 1

    all_stats = calculate_stats(all_peaks)
    filtered = run_pipeline(
        all_peaks,
        min_height=1000,
        sort_mode="height_desc",
        limit=10,
    )
    filtered_with_share = list(height_share(filtered))
    filtered_tuples = to_peak_tuples(filtered)

    print("Korona Europy - podsumowanie danych z Wikipedii")
    print("-" * 58)
    print(f"Liczba wszystkich szczytów: {all_stats['count']}")
    print(f"Średnia wysokość:           {all_stats['avg_height']:.1f} m n.p.m.")
    print(f"Mediana wysokości:          {all_stats['median_height']:.1f} m n.p.m.")
    print(
        f"Najwyższy szczyt:           {all_stats['max_peak']['peak']} "
        f"({all_stats['max_peak']['country']}, {all_stats['max_peak']['height']} m)"
    )
    print(
        f"Najniższy szczyt:           {all_stats['min_peak']['peak']} "
        f"({all_stats['min_peak']['country']}, {all_stats['min_peak']['height']} m)"
    )

    print("\nPrzedziały wysokości (cały zbiór):")
    for tier, count in all_stats["tier_counts"].items():
        print(f"  {tier:<12} {count}")

    print("\nTop 10 szczytów >= 1000 m n.p.m.:")
    country_w = max(len("Państwo"), *(len(r["country"]) for r in filtered_with_share))
    peak_w = max(len("Szczyt"), *(len(r["peak"]) for r in filtered_with_share))
    header = (
        f"{'Lp.':<4} {'Państwo':<{country_w}}  {'Szczyt':<{peak_w}}  "
        f"{'Wys. (m)':>8}  {'Udział':>7}"
    )
    print(header)
    print("-" * len(header))
    for idx, (row, peak_tuple) in enumerate(
        zip(filtered_with_share, filtered_tuples), start=1
    ):
        peak_name, country_name, height_val = peak_tuple
        print(
            f"{idx:<4} {country_name:<{country_w}}  {peak_name:<{peak_w}}  "
            f"{height_val:>8}  {row['share_pct']:>6.2f}%"
        )

    print("\nCzasy wykonania (execution_time):")
    print(f"  Pobranie strony:   {fetch_html.last_duration:.4f} s")
    print(f"  Potok danych:      {run_pipeline.last_duration:.6f} s")
    print(f"  Statystyki:        {calculate_stats.last_duration:.6f} s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
