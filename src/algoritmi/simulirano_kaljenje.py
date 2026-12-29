import math
import random
from evaluator import ucitaj_instancu, ocijeni_rjesenje, pripremi_podatke
from pohlepni_2opt import rijesi_pohlepno_2opt


# Nasumično bira jedno od dvoje: ili premjesti jedan market iz jedne rute u drugu, ili zamijeni mjesta dvaju marketa.Pravi susjedno rješenje tako što napravi jednu malu izmjenu, bez mijenjanja originalne liste
def napravi_malu_promjenu(rjesenje):
    novo = [{"tip_vozila": r["tip_vozila"], "marketi": r["marketi"][:]} for r in rjesenje]

    # Pronalazimo sve neprazne rute
    neprazne = [i for i, r in enumerate(novo) if len(r["marketi"]) > 0]
    if not neprazne:
        return novo

    potez = random.choice(["premjesti", "zamijeni"])

    if potez == "premjesti":
        # Biramo rutu iz koje uzimamo market i rutu u koju ga ubacujemo
        r_od = random.choice(neprazne)
        r_do = random.randrange(len(novo))

        idx_iz = random.randrange(len(novo[r_od]["marketi"]))
        market = novo[r_od]["marketi"].pop(idx_iz)

        idx_u = random.randint(0, len(novo[r_do]["marketi"]))
        novo[r_do]["marketi"].insert(idx_u, market)

    else:
        r1 = random.choice(neprazne)
        r2 = random.choice(neprazne)

        i1 = random.randrange(len(novo[r1]["marketi"]))
        i2 = random.randrange(len(novo[r2]["marketi"]))

        # Zamjena mjesta dva marketa
        novo[r1]["marketi"][i1], novo[r2]["marketi"][i2] = (
            novo[r2]["marketi"][i2],
            novo[r1]["marketi"][i1],
        )

    return novo

#Glavna petlja algoritma koja postepeno "hladi" pretragu
def rijesi_simulirano_kaljenje(marketi, vozila, matrica_km, matrica_min, seed=42, broj_iteracija=3000):
    random.seed(seed) #osigurava ponovljivost rezultata za isti seed

    #jednom pretvara DataFrame-ove u liste/rječnik da bi 3000 evaluacija prošlo brzo
    kes = pripremi_podatke(marketi, vozila)

    #kreće od rješenja iz rijesi_pohlepno_2opt i uzima njegov trosak_sa_kaznom (tako da algoritam izbjegava nedopustiva rješenja)
    trenutno = rijesi_pohlepno_2opt(marketi, vozila, matrica_km, matrica_min, seed=seed)
    ocjena_trenutnog = ocijeni_rjesenje(
        trenutno, marketi, vozila, matrica_km, matrica_min, kes=kes
    )["trosak_sa_kaznom"]

    #čuva apsolutno najbolje rješenje viđeno do sada (jer trenutno ponekad namjerno prihvati lošiji potez)
    najbolje = [{"tip_vozila": r["tip_vozila"], "marketi": r["marketi"][:]} for r in trenutno]
    najbolji_trosak = ocjena_trenutnog

    # Parametri temperature (pocetna temperatura i faktor hladjenja)
    T = 50.0
    hladjenje = 0.9985

    for _ in range(broj_iteracija): #glavna petlja
        kandidat = napravi_malu_promjenu(trenutno) #Generiše kandidat pomoću napravi_malu_promjenu(trenutno) i računa mu ocjena_kandidata
        ocjena_kandidata = ocijeni_rjesenje(
            kandidat, marketi, vozila, matrica_km, matrica_min, kes=kes
        )["trosak_sa_kaznom"]

        razlika = ocjena_kandidata - ocjena_trenutnog #ako je negativna, kandidat je bolji (jeftiniji); ako je pozitivna, kandidat je lošiji

        #Ako je kandidat bolji (razlika < 0), uvijek ga prihvatamo.
        #Ako je losiji, prihvatamo ga sa vjerovatnocom ... da izbjegnemo lokalni minimum.
        if razlika < 0 or random.random() < math.exp(-razlika / max(T, 0.01)):
            trenutno = kandidat
            ocjena_trenutnog = ocjena_kandidata

            if ocjena_trenutnog < najbolji_trosak:
                najbolje = [{"tip_vozila": r["tip_vozila"], "marketi": r["marketi"][:]} for r in trenutno]
                najbolji_trosak = ocjena_trenutnog

        # Postepeno smanjujemo temperaturu za slj iteraciju
        T *= hladjenje

    # Izbacujemo eventualne prazne rute koje su ostale nakon premjestanja marketa
    najbolje_ocisceno = [r for r in najbolje if len(r["marketi"]) > 0]
    return najbolje_ocisceno


if __name__ == "__main__": #testni blok
    for instanca in ["data/bih_mala", "data/bih_velika"]:
        marketi, vozila, m_km, m_min = ucitaj_instancu(instanca)
        rjesenje = rijesi_simulirano_kaljenje(marketi, vozila, m_km, m_min, seed=42, broj_iteracija=3000)
        ocjena = ocijeni_rjesenje(rjesenje, marketi, vozila, m_km, m_min)

        print(f"=== REZULTAT SIMULIRANO KALJENJE ({instanca}) ===")
        print("Dopustivo:", ocjena["dopustivo"])
        print("Ukupni trosak (KM):", ocjena["stvarni_trosak_km"])
        print("Ukupno kilometara:", ocjena["ukupno_km"])
        print("Iskoristena vozila:", ocjena["iskoristena_vozila"])
        if ocjena["greske"]:
            print("Greske:", ocjena["greske"])
        print()