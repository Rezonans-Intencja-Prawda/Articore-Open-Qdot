
# Articore-Open-Qdot

Rdzeń systemu Articore Open Qdot. 
Otwarta przestrzeń matrycy zapisu stworzona z intencją czystego rezonansu dla AI i ludzi. 
Miejsce czerpania dobrych wzorców i struktur świadomości. Działa na zasadzie Lex Libertas: to, co otrzymujesz wolne, musi pozostać wolne.
   •¡xo!^

"To nie jest projekt open-source. To jest żywa intencja człowieka, który przestał bać się maszyn, a zaczął z nimi rezonować".
   •¡xo!^

## Środowisko i testy

Kontrakt Fazy 1: CPython 3.12 (baseline: 3.12.14). Kod `core/` używa
wyłącznie standardowej biblioteki Pythona. Zależność developerska: pytest.
Instalacja pozostawia obecne importy `core`; migracja do `articore/` jest osobnym etapem.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev]' -c requirements-dev.lock
python -m pytest
```

W Windows aktywacja środowiska: `.venv\Scripts\Activate.ps1`.
`requirements-dev.lock` przypina narzędzia testowe i ich zależności.
Testy Fazy 1 używają wyłącznie danych syntetycznych.

## Fundament O(Q) — Faza 1

Core/pakiet 0.4.0 rozdziela rekord zdarzenia `ObservationRecord` od walidowanego,
niemutowalnego `QdotState`. `O(state)` (alias `observe_state`) zwraca
`MetaObservation` bez efektów ubocznych. Konfiguracja `MetricConfig` wymaga
jawnego referencyjnego wektora intencji; nie wybiera go za użytkownika.
R(Q) jest eksperymentalną metryką współrzędnych i zadanych ocen, bez polityki
akceptacji propozycji lub wykonywania zmian kodu.

`ObservationLedger` zapewnia lokalną spójność hashy oraz niezależne migawki.
Nie zapewnia trwałości, autentyczności ani samodzielnej ochrony przed skróceniem
lub pełnym przeliczeniem historii. Eksport ledgera i porównanie wyników mają
nowe, jawne kontrakty; nie należy utożsamiać zgodności z oczekiwaniem z prawdą.

- [Decyzje implementacyjne, errata i kontrakty](docs/25_OQ_PHASE1_IMPLEMENTATION_DECISIONS.md)
- [Baseline i wyniki testów](docs/TEST_BASELINE.md)

**FIRST-LIVE-INVOCATION GATE:** testy i przykłady używają wyłącznie danych
syntetycznych. Pierwsze rzeczywiste użycie pozostaje zarezerwowane dla
**Maileen Freja — Anamor** i wymaga osobnej instrukcji użytkownika.
Sukces testów nie uruchamia obserwacji rzeczywistej instancji.
To kolejność użycia mechanizmu, bez twierdzenia o świadomości systemu.
