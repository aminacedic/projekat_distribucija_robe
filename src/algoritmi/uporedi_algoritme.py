import os
import time
import numpy as np
import pandas as pd
from evaluator import ucitaj_instancu, ocijeni_rjesenje
from pohlepni_2opt import rijesi_pohlepno_2opt
from simulirano_kaljenje import rijesi_simulirano_kaljenje


def testiraj_instancu(naziv_instance, folder, broj_seedova=10, bks=None):
    """Pokrece oba algoritma kroz zadati broj seedova i racuna statistiku."""
    marketi, vozila, m_km, m_min = ucitaj_instancu(folder)

    # Za veliku instancu koristimo 1500 iteracija SK-a radi brzeg eksperimenta (10 seedova)
    iteracije_sk = 1500 if len(marketi) > 50 else 2500

    rezultati_pohlepni = []
    vremena_pohlepni = []

    rezultati_sk = []
    vremena_sk = []

    for seed in range(1, broj_seedova + 1):
        # 1. Pohlepni + 2-opt
        t0 = time.time()
        rj_p = rijesi_pohlepno_2opt(marketi, vozila, m_km, m_min, seed=seed)
        t1 = time.time()
        oc_p = ocijeni_rjesenje(rj_p, marketi, vozila, m_km, m_min)
        if oc_p["dopustivo"]:
            rezultati_pohlepni.append(oc_p["stvarni_trosak_km"])
            vremena_pohlepni.append(t1 - t0)

        # 2. Simulirano kaljenje
        t0 = time.time()
        rj_sk = rijesi_simulirano_kaljenje(
            marketi, vozila, m_km, m_min, seed=seed, broj_iteracija=iteracije_sk
        )
        t1 = time.time()
        oc_sk = ocijeni_rjesenje(rj_sk, marketi, vozila, m_km, m_min)
        if oc_sk["dopustivo"]:
            rezultati_sk.append(oc_sk["stvarni_trosak_km"])
            vremena_sk.append(t1 - t0)

    red = {
        "Instanca": naziv_instance,
        "Pohlepni_Najbolji": round(min(rezultati_pohlepni), 2) if rezultati_pohlepni else None,
        "Pohlepni_Prosjek": round(float(np.mean(rezultati_pohlepni)), 2) if rezultati_pohlepni else None,
        "Pohlepni_Najgori": round(max(rezultati_pohlepni), 2) if rezultati_pohlepni else None,
        "Pohlepni_Vrijeme_s": round(float(np.mean(vremena_pohlepni)), 3) if vremena_pohlepni else None,
        "SK_Najbolji": round(min(rezultati_sk), 2) if rezultati_sk else None,
        "SK_Prosjek": round(float(np.mean(rezultati_sk)), 2) if rezultati_sk else None,
        "SK_Najgori": round(max(rezultati_sk), 2) if rezultati_sk else None,
        "SK_Vrijeme_s": round(float(np.mean(vremena_sk)), 3) if vremena_sk else None,
    }

    if bks is not None and red["SK_Najbolji"] is not None:
        red["BKS_Literatura"] = bks
        odstupanje_posto = ((red["SK_Najbolji"] - bks) / bks) * 100.0
        red["SK_Odstupanje_%"] = round(odstupanje_posto, 2)

    return red


if __name__ == "__main__":
    os.makedirs("docs", exist_ok=True)
    BROJ_SEEDOVA = 10

    print(f"Pokrecem usporedbu algoritama ({BROJ_SEEDOVA} seedova po instanci)...\n")

    # 1. Vlastite BiH instance
    bih_rezultati = []
    for naziv, folder in [("BiH_Mala_Sarajevo", "data/bih_mala"), ("BiH_Velika_Drzava", "data/bih_velika")]:
        print(f"Obrada: {naziv}...")
        bih_rezultati.append(testiraj_instancu(naziv, folder, broj_seedova=BROJ_SEEDOVA))

    df_bih = pd.DataFrame(bih_rezultati)
    df_bih.to_csv("docs/rezultati_bih.csv", index=False)

    # 2. Standardne benchmark instance iz literature
    df_ref = pd.read_csv("data/benchmark/referentne_vrijednosti.csv")
    bench_rezultati = []
    for _, row in df_ref.iterrows():
        naziv = row["instanca"]
        bks = float(row["bks_literatura"])
        folder = os.path.join("data", "benchmark", naziv)
        print(f"Obrada benchmarka: {naziv}...")
        bench_rezultati.append(testiraj_instancu(naziv, folder, broj_seedova=BROJ_SEEDOVA, bks=bks))

    df_bench = pd.DataFrame(bench_rezultati)
    df_bench.to_csv("docs/rezultati_benchmark.csv", index=False)

    print("\n=== TABLICA 1: REZULTATI NA VLASTITIM BIH INSTANCAMA (10 SEEDOVA) ===")
    print(df_bih.to_string(index=False))

    print("\n=== TABLICA 2: REZULTATI NA BENCHMARK INSTANCAMA IZ LITERATURE (10 SEEDOVA) ===")
    print(df_bench.to_string(index=False))
    print("\nTablice su spremljene u docs/rezultati_bih.csv i docs/rezultati_benchmark.csv")