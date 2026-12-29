import os
import time
import numpy as np
import pandas as pd
from evaluator import ucitaj_instancu, ocijeni_rjesenje
from pohlepni_2opt import rijesi_pohlepno_2opt
from simulirano_kaljenje import rijesi_simulirano_kaljenje

#Pokreće poređenje za jednu instancu problema kroz više ponavljanja (broj_seedova, podrazumijevano 10)
def testiraj_instancu(naziv_instance, folder, broj_seedova=10, bks=None):
    marketi, vozila, m_km, m_min = ucitaj_instancu(folder)

# Za veliku instancu koristimo 1500 iteracija SK-a radi brzeg eksperimenta
    if len(marketi) > 50:
        iteracije_sk = 1500
    else:
        iteracije_sk = 2500

    rezultati_pohlepni = []
    vremena_pohlepni = []
    pokusaji_pohlepni = []

    rezultati_sk = []
    vremena_sk = []

    for seed in range(1, broj_seedova + 1):
        # 1. Simulirano kaljenje (mjeri se vrijeme koje ce biti budzet za oba algoritma)
        t0_sk = time.time()
        rj_sk = rijesi_simulirano_kaljenje(
            marketi, vozila, m_km, m_min, seed=seed, broj_iteracija=iteracije_sk
        )
        trajanje_sk = time.time() - t0_sk

        oc_sk = ocijeni_rjesenje(rj_sk, marketi, vozila, m_km, m_min)
        if oc_sk["dopustivo"]:
            rezultati_sk.append(oc_sk["stvarni_trosak_km"])
            vremena_sk.append(trajanje_sk)

        # 2. Pohlepni + 2-opt dobija ISTI vremenski budzet (multi-start)
        t0_p = time.time()
        najbolji_trosak_p = -1.0
        broj_pokusaja = 0

        while broj_pokusaja == 0 or (time.time() - t0_p) < trajanje_sk:
            pod_seed = seed * 1000 + broj_pokusaja
            rj_p = rijesi_pohlepno_2opt(marketi, vozila, m_km, m_min, seed=pod_seed)
            oc_p = ocijeni_rjesenje(rj_p, marketi, vozila, m_km, m_min)

            if oc_p["dopustivo"]:
                trosak_p = oc_p["stvarni_trosak_km"]
                if najbolji_trosak_p < 0 or trosak_p < najbolji_trosak_p:
                    najbolji_trosak_p = trosak_p

            broj_pokusaja = broj_pokusaja + 1

        trajanje_p = time.time() - t0_p
        if najbolji_trosak_p >= 0:
            rezultati_pohlepni.append(najbolji_trosak_p)
            vremena_pohlepni.append(trajanje_p)
            pokusaji_pohlepni.append(broj_pokusaja)

    red = {
        "Instanca": naziv_instance,
        "Pohlepni_Najbolji": round(min(rezultati_pohlepni), 2) if rezultati_pohlepni else "NEUSPJESNO",
        "Pohlepni_Prosjek": round(float(np.mean(rezultati_pohlepni)), 2) if rezultati_pohlepni else "NEUSPJESNO",
        "Pohlepni_Najgori": round(max(rezultati_pohlepni), 2) if rezultati_pohlepni else "NEUSPJESNO",
        "Pohlepni_Vrijeme_s": round(float(np.mean(vremena_pohlepni)), 2) if vremena_pohlepni else 0.0,
        "Pohlepni_Pokusaja": round(float(np.mean(pokusaji_pohlepni)), 1) if pokusaji_pohlepni else 0.0,
        "SK_Najbolji": round(min(rezultati_sk), 2) if rezultati_sk else "NEUSPJESNO",
        "SK_Prosjek": round(float(np.mean(rezultati_sk)), 2) if rezultati_sk else "NEUSPJESNO",
        "SK_Najgori": round(max(rezultati_sk), 2) if rezultati_sk else "NEUSPJESNO",
        "SK_Vrijeme_s": round(float(np.mean(vremena_sk)), 2) if vremena_sk else 0.0,
    }

    if bks is not None and len(rezultati_sk) > 0:
        red["BKS_Literatura"] = bks
        odstupanje_posto = ((red["SK_Najbolji"] - bks) / bks) * 100.0
        red["SK_Odstupanje_%"] = round(odstupanje_posto, 2)
        
    return red

#glavni blok
if __name__ == "__main__":
    os.makedirs("docs", exist_ok=True)
    BROJ_SEEDOVA = 10

    print(f"Pokrecem posteno poredjenje algoritama ({BROJ_SEEDOVA} seedova, isto vrijeme)...\n")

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

    print("\n=== TABLICA 1: REZULTATI NA VLASTITIM BIH INSTANCAMA (10 SEEDOVA, ISTO VRIJEME) ===")
    print(df_bih.to_string(index=False))

    print("\n=== TABLICA 2: REZULTATI NA BENCHMARK INSTANCAMA (10 SEEDOVA, ISTO VRIJEME) ===")
    print(df_bench.to_string(index=False))
    print("\nTablice su spremljene u docs/rezultati_bih.csv i docs/rezultati_benchmark.csv")