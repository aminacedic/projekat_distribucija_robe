# Optimizacija distribucije robe u BiH (HVRPTW)

Projekat iz predmeta **Uvod u vještačku inteligenciju** – rješavanje problema usmjeravanja heterogene flote vozila s vremenskim prozorima (*HVRPTW*) na stvarnim lokacijama u BiH i benchmark instancama.

## Struktura projekta
- `data/bih_mala/` – Sarajevo (centralno skladište + 25 marketa)
- `data/bih_velika/` – BiH (centralno skladište + 110 marketa)
- `data/benchmark/` – 6 benchmark instanci i originalni Solomon `.txt` fajlovi (`original/`)
- `src/utils/` – priprema podataka, matrica udaljenosti/vremena i benchmark instanci
- `src/algoritmi/` – evaluator, Pohlepni + 2-opt, Simulirano kaljenje i poređenje (`uporedi_algoritme.py`)
- `src/app/aplikacija.py` – demo aplikacija (`Streamlit` + `Folium` + `Matplotlib`)
- `docs/` – CSV rezultati poređenja
- `DNEVNIK.md` – dnevnik odluka
- `AI_IZJAVA.md` – izjava o upotrebi AI alata

## Pokretanje

1. Instalacija biblioteka:
   ```bash
   pip install -r requirements.txt
   ```

2. Pokretanje poređenja algoritama (podaci i matrice su već sačuvani u `data/`):
   ```bash
   python src/algoritmi/uporedi_algoritme.py
   ```

3. Pokretanje demo aplikacije:
   ```bash
   python -m streamlit run src/app/aplikacija.py
   ```

## Podaci i format fajlova
- **Izvor i datum prikupljanja:** Stvarne lokacije marketa u BiH preuzete putem Photon API-ja (`photon.komoot.io`) dana `16. 11. 2026.` (`src/utils/prikupi_lokacije.py`). Benchmark instance su originalni Solomon (1987) `.txt` fajlovi (`data/benchmark/original/`).
- **Udaljenosti i vremena:** Haversine formula × `1.3` uz prosječnu brzinu `50 km/h` (sačuvano u `udaljenosti_km.npy` i `vremena_min.npy`).
- **`marketi_hvrptw.csv`:** `id`, `tip`, `naziv`, `lat`, `lon`, `grad`, `ulica`, `potraznja_kg`, `tw_od_min`, `tw_do_min`, `servis_min`, `pristup_sleper` (`1` = može veliki kamion, `0` = samo mali).
- **`vozila.csv`:** `tip_vozila`, `kapacitet_kg`, `fiksni_trosak_km`, `cijena_po_km`, `broj_dostupnih`, `zahtijeva_pristup_sleper`.

## Provjera udaljenosti (Haversine × 1.3 vs. stvarna cesta)

Za 5 stvarnih relacija od centralnog skladišta Rajlovac (`43.8685, 18.3168`) upoređene su vazdušna udaljenost, procjena modela (`Haversine × 1.3`) i stvarna udaljenost autom s mape:

| Relacija | Vazdušna (km) | Procjena modela × 1.3 (km) | Stvarno autom (km) | Razlika (km) | Odnos stvarno / vazdušna |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Rajlovac → Bingo, Franca Lehara (ID 1) | 7.26 | 9.44 | 15.0 | +5.56 | 2.07× |
| Rajlovac → Bingo, Dženetića čikma (ID 3) | 8.62 | 11.20 | 17.0 | +5.80 | 1.97× |
| Rajlovac → Bingo, Salke Lagumdžije (ID 17) | 4.84 | 6.29 | 12.0 | +5.71 | 2.48× |
| Rajlovac → Bingo City Center (ID 19) | 3.56 | 4.63 | 10.0 | +5.37 | 2.81× |
| Rajlovac → Bingo Centar Istočno Sarajevo (ID 20) | 6.13 | 7.97 | 13.0 | +5.03 | 2.12× |

**Zaključak:** Na kraćim gradskim relacijama iz Rajlovca faktor `1.3` potcjenjuje stvarnu cestovnu udaljenost za oko **5–6 km** (stvarni odnos je otprilike `2.0×–2.8×` zbog obilaznica, petlji i jednosmjernih ulica). Ovo je ograničenje modela koje se može poboljšati korištenjem stvarnog routing servisa (npr. OSRM) ili većeg gradskog faktora.