# Optimizacija distribucije robe u BiH (HVRPTW)

Projekat iz predmeta **Uvod u ai** – rješavanje problema usmjeravanja heterogene flote vozila s vremenskim prozorima (*Heterogeneous Vehicle Routing Problem with Time Windows – HVRPTW*) na stvarnim lokacijama u Bosni i Hercegovini i standardnim benchmark instancama iz literature.

## Struktura projekta
- `data/bih_mala/` – Instanca za područje Sarajeva (centralno skladište + 25 marketa)
- `data/bih_velika/` – Instanca za područje cijele BiH (centralno skladište + 110 marketa)
- `data/benchmark/` – 6 standardnih benchmark instanci iz literature (Solomon 1987 i Liu & Shen 1999)
- `src/utils/pripremi_podatke.py` – Generiranje BiH instanci, matrica udaljenosti (Haversine × 1.3) i vremena
- `src/utils/pripremi_benchmark.py` – Priprema 6 benchmark instanci u zajedničkom formatu
- `src/algoritmi/evaluator.py` – Provjera svih ograničenja i proračun troška (sa funkcijom kazne)
- `src/algoritmi/pohlepni_2opt.py` – Konstruktivna heuristika (Pohlepni algoritam + 2-opt poboljšanje)
- `src/algoritmi/simulirano_kaljenje.py` – Metaheuristika Simulirano kaljenje
- `src/algoritmi/uporedi_algoritme.py` – Statističko poređenje algoritama kroz 10 seedova
- `src/app/aplikacija.py` – Interaktivna web demo aplikacija s kartom ruta (`Streamlit` + `Folium`)
- `docs/` – Spremljene CSV tablice rezultata (`rezultati_bih.csv`, `rezultati_benchmark.csv`)

## Pokretanje
1. Instalacija potrebnih biblioteka:
   ```bash
   pip install -r requirements.txt