# Korona Europy

Aplikacja w Pythonie napisana w stylu funkcyjnym do pobierania, czyszczenia i analizy danych o najwyższych szczytach państw Europy. Dane pochodzą bezpośrednio z tabeli w artykule [Korona Europy](https://pl.wikipedia.org/wiki/Korona_Europy) w polskiej Wikipedii i są przetwarzane bez użycia biblioteki `pandas`.

## Struktura projektu

- `operations.py` zawiera pobieranie HTML (`requests`), parsowanie tabeli (`BeautifulSoup`), generatory `read_peaks` oraz `height_share`, funkcje złożenia `pipe` i `compose`, operacje oparte na `filter`, `map`, `reduce` i `lambda` oraz dekorator `execution_time`.
- `main.py` uruchamia potok z linii poleceń, wyświetla podstawowe statystyki, tabelę Top 10 szczytów od 1000 m n.p.m. oraz zmierzone czasy wykonania.
- `app.py` udostępnia interfejs w Streamlit z filtrami w panelu bocznym, tabelą z eksportem do CSV, trzema wykresami (`plotly` i `matplotlib`) oraz porównaniem czasu pobierania z pamięcią podręczną i bez niej.
- `.streamlit/config.toml` ustawia jasny, minimalistyczny motyw aplikacji.
- `requirements.txt` zawiera listę wymaganych pakietów.

## Uruchomienie

Instalacja zależności:

```bash
pip install -r requirements.txt
```

Uruchomienie wersji konsolowej:

```bash
python main.py
```

Uruchomienie aplikacji Streamlit:

```bash
streamlit run app.py
```

## Wnioski z analizy danych

Dane pobrane z tabeli w polskiej Wikipedii obejmują 46 państwowych rekordów wysokości, przy czym Albania i Macedonia Północna dzielą wspólny wiersz dla szczytu Korab (2764 m n.p.m.), a Włochy i Francja osiągają tę samą maksymalną wysokość na Mont Blanc (4806 m n.p.m.).

- Średnia wysokość w całym zestawieniu wynosi 1891,3 m n.p.m., a mediana jest wyraźnie wyższa i sięga 2079,0 m n.p.m. Różnica prawie 188 m wynika z obecności państw nizinnych i mikropaństw, takich jak Watykan (Wzgórze Watykańskie, 75 m) czy Monako (164 m), które obniżają średnią.
- Rozkład między przedziałami wysokości jest wyrównany: 14 szczytów (30,4%) nie przekracza 1000 m n.p.m., 16 szczytów (34,8%) mieści się w przedziale 1000–2500 m, a kolejne 16 (34,8%) przekracza 2500 m.
- Polska z wierzchołkiem Rysów (2499 m n.p.m.) znajduje się dokładnie o 1 m poniżej najwyższej kategorii, co daje 17. pozycję w tabeli.
- Pierwsza dziesiątka najwyższych szczytów zawiera się w przedziale od 2864 m (Triglav, Słowenia) do 4806 m (Mont Blanc). Łączna wysokość wszystkich 46 szczytów to 87 001 m.
- Najwięcej czasu w działaniu programu zajmuje samo pobranie strony z sieci (w testach około 1–3 s), podczas gdy uruchomienie potoku przetwarzania i wyliczenie statystyk trwa poniżej 0,001 s. Zastosowanie `@st.cache_data` w Streamlit eliminuje ponowne zapytania HTTP przy zmianie filtrów i skraca czas ładowania danych do ułamka milisekundy.
