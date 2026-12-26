from functools import partial, reduce, wraps
import re
import statistics
import time

from bs4 import BeautifulSoup
import requests

WIKIPEDIA_URL = "https://pl.wikipedia.org/wiki/Korona_Europy"
REQUEST_HEADERS = {"User-Agent": "StudentPythonProject/1.0"}
HEIGHT_TIERS = ("< 1000 m", "1000–2500 m", "> 2500 m")

# kolejność znaków ułatwiająca polskie sortowanie bez zależności od locale systemu
_PL_ORDER = {
    ch: idx
    for idx, ch in enumerate("aąbcćdeęfghijklłmnńoópqrsśtuvwxyzźż")
}


def execution_time(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        result = func(*args, **kwargs)
        wrapper.last_duration = time.perf_counter() - start
        return result

    wrapper.last_duration = 0.0
    return wrapper


def pipe(data, *funcs):
    return reduce(lambda acc, fn: fn(acc), funcs, data)


def compose(*funcs):
    return lambda data: reduce(lambda acc, fn: fn(acc), reversed(funcs), data)


@execution_time
def fetch_html(url: str = WIKIPEDIA_URL, timeout: int = 10) -> str:
    try:
        response = requests.get(url, headers=REQUEST_HEADERS, timeout=timeout)
        response.raise_for_status()
        return response.text
    except requests.Timeout as exc:
        raise RuntimeError("Przekroczono czas oczekiwania na odpowiedź serwera.") from exc
    except requests.HTTPError as exc:
        status = exc.response.status_code if exc.response is not None else "nieznany"
        raise RuntimeError(f"Strona zwróciła błąd HTTP ({status}).") from exc
    except requests.RequestException as exc:
        raise RuntimeError("Brak połączenia ze stroną źródłową.") from exc


def _clean_text(cell) -> str:
    # zamiana <br> na przecinek, żeby nazwy typu Albania / Macedonia Północna się nie zlewały
    for br in cell.find_all("br"):
        br.replace_with(", ")
    text = cell.get_text()
    text = re.sub(r"\[[^\]]*\]", "", text)
    text = text.replace("\xa0", " ")
    return re.sub(r"\s+", " ", text).strip()


def _parse_height(raw_text: str) -> int | None:
    # pierwsza liczba z wpisu typu "4806 lub 4748"
    match = re.search(r"\d+(?:\s\d{3})*", raw_text)
    if not match:
        return None
    value = int(match.group(0).replace(" ", ""))
    return value if value > 0 else None


def read_peaks(html: str):
    soup = BeautifulSoup(html, "html.parser")
    table = soup.find("table", class_="wikitable")
    if table is None:
        raise ValueError("Nie znaleziono tabeli wikitable na stronie.")

    rows = table.find_all("tr")
    if len(rows) < 2:
        raise ValueError("Tabela na stronie nie zawiera danych.")

    headers = [_clean_text(th).lower() for th in rows[0].find_all(["th", "td"])]
    if len(headers) < 4 or not (
        "państwo" in headers[1] and "wysokość" in headers[2] and "szczyt" in headers[3]
    ):
        raise ValueError("Struktura tabeli na stronie źródłowej uległa zmianie.")

    for row in rows[1:]:
        cells = row.find_all("td")
        if len(cells) < 4:
            continue

        country = _clean_text(cells[1])
        height = _parse_height(_clean_text(cells[2]))
        peak = _clean_text(cells[3])

        if not country or not peak or height is None:
            continue

        yield {"country": country, "peak": peak, "height": height}


def filter_by_min_height(peaks: list[dict], min_height: int) -> list[dict]:
    return list(filter(lambda p: p["height"] >= min_height, peaks))


def filter_by_query(peaks: list[dict], query: str) -> list[dict]:
    needle = query.strip().lower()
    if not needle:
        return list(peaks)
    return list(
        filter(
            lambda p: needle in p["country"].lower() or needle in p["peak"].lower(),
            peaks,
        )
    )


def to_peak_tuples(peaks: list[dict]) -> list[tuple[str, str, int]]:
    return list(map(lambda p: (p["peak"], p["country"], p["height"]), peaks))


def _height_tier(height: int) -> str:
    if height < 1000:
        return HEIGHT_TIERS[0]
    if height <= 2500:
        return HEIGHT_TIERS[1]
    return HEIGHT_TIERS[2]


def assign_height_tier(peaks: list[dict]) -> list[dict]:
    return list(map(lambda p: {**p, "tier": _height_tier(p["height"])}, peaks))


def total_height(peaks: list[dict]) -> int:
    return reduce(lambda acc, p: acc + p["height"], peaks, 0)


def height_share(peaks: list[dict]):
    total = total_height(peaks)
    for peak in peaks:
        share = round((peak["height"] / total) * 100, 2) if total > 0 else 0.0
        yield {**peak, "share_pct": share}


def _pl_sort_key(text: str) -> list[tuple[int, str]]:
    return [(_PL_ORDER.get(ch, 100), ch) for ch in text.casefold()]


def sort_peaks(peaks: list[dict], mode: str = "height_desc") -> list[dict]:
    if mode == "height_asc":
        return sorted(peaks, key=lambda p: (p["height"], _pl_sort_key(p["country"])))
    if mode == "country_asc":
        return sorted(peaks, key=lambda p: _pl_sort_key(p["country"]))
    if mode == "peak_asc":
        return sorted(peaks, key=lambda p: _pl_sort_key(p["peak"]))
    return sorted(peaks, key=lambda p: (-p["height"], _pl_sort_key(p["country"])))


def top_peaks(peaks: list[dict], n: int = 10) -> list[dict]:
    return sort_peaks(peaks, mode="height_desc")[:n]


def limit_peaks(peaks: list[dict], limit: int | None) -> list[dict]:
    return list(peaks) if limit is None else list(peaks[:limit])


@execution_time
def run_pipeline(
    peaks: list[dict],
    min_height: int = 0,
    query: str = "",
    sort_mode: str = "height_desc",
    limit: int | None = None,
) -> list[dict]:
    steps = [
        partial(filter_by_min_height, min_height=min_height),
        partial(filter_by_query, query=query),
        partial(sort_peaks, mode=sort_mode),
    ]
    if limit is not None:
        steps.append(partial(limit_peaks, limit=limit))
    return pipe(peaks, *steps)


@execution_time
def calculate_stats(peaks: list[dict]) -> dict:
    if not peaks:
        return {
            "count": 0,
            "total_height": 0,
            "avg_height": 0.0,
            "median_height": 0.0,
            "min_peak": None,
            "max_peak": None,
            "tier_counts": {tier: 0 for tier in HEIGHT_TIERS},
        }

    heights = [p["height"] for p in peaks]
    total = total_height(peaks)
    tiered = assign_height_tier(peaks)
    tier_counts = {
        tier: sum(1 for item in tiered if item["tier"] == tier)
        for tier in HEIGHT_TIERS
    }

    return {
        "count": len(peaks),
        "total_height": total,
        "avg_height": round(total / len(peaks), 1),
        "median_height": round(statistics.median(heights), 1),
        "min_peak": min(peaks, key=lambda p: p["height"]),
        "max_peak": max(peaks, key=lambda p: p["height"]),
        "tier_counts": tier_counts,
    }
