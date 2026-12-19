# Optimizacija distribucije robe u BiH (HVRPTW)

Projekat iz predmeta **Uvod u vještačku inteligenciju** – rješavanje problema usmjeravanja heterogene flote vozila s vremenskim prozorima (*HVRPTW*) na stvarnim lokacijama u BiH i benchmark instancama.

## Struktura projekta
- `data/bih_mala/` – Sarajevo (centralno skladište + 25 marketa)
- `data/bih_velika/` – BiH (centralno skladište + 110 marketa)
- `data/benchmark/` – 6 benchmark instanci (Solomon 1987, Liu & Shen 1999)
- `src/utils/` – priprema podataka, matrica udaljenosti/vremena i benchmark instanci
- `src/algoritmi/` – evaluator, Pohlepni + 2-opt, Simulirano kaljenje i poređenje (`uporedi_algoritme.py`)
- `src/app/aplikacija.py` – demo aplikacija (`Streamlit` + `Folium`)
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
   cd src/algoritmi
   python uporedi_algoritme.py
   cd ../..
   ```

3. Pokretanje demo aplikacije:
   ```bash
   python -m streamlit run src/app/aplikacija.py
   ```