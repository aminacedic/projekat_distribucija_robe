## 16. 11. 2026.
1. KORAK: Prikupljanje i generisanje stvarnih podataka (1 manja 1 veca instanca) (3. tacka) (file: prikupi_lokacije.py)

**Razmatrano:** Ne koristimo rucno kopiranje s Google Mapsa vec Overpass API (OpenStreetMap) jer je to besplatni servis gdje za 10 sekundi dobijemo 100% stvarne i tacne lokacije marketa u BiH gdje kada bi rucno ovo radili oduzelo bi nam cijeli dan i postoji vjerovatnoca da bismo napravili gresku dakle ovo je samo "precica".

**Sta je probano, a nije radilo?**
1. **Izostanak `User-Agent` zaglavlja:** Prvi HTTP zahtjev prema Overpass API-ju odbijen je greškom `406 Client Error: Not Acceptable` jer server blokira upite bez identifikacije klijenta.

2. **Pretraga po nazivu administrativne oblasti:** Upit `area["name"="Kanton Sarajevo"]` vratio je `0` rezultata zbog drugačijeg načina označavanja administrativnih granica u OpenStreetMap bazi.

3. **Teški prostorni upiti (poligoni zgrada `way` + državni poligon `ISO3166-1="BA"`):** Pretraga cijele BiH po državnom poligonu i obrisima zgrada preopterećivala je javni server i dovodila do pucanja konekcije.

4. **Preopterećenost glavnog Overpass servera i mirrora (`ReadTimeout` i `504 Gateway Time-out`):** Čak i nakon prelaska na prostorni radijus (`around:15000`) i pretragu samo po tačkama (`node`), glavni server `overpass-api.de` je prekidao vezu nakon 60 sekundi (`Read timed out`), a zamjenski server `maps.mail.ru` je vraćao `504 Gateway Time-out`.

 **Konačno rješenje i odluka:** Umjesto direktnog Overpass QL upita, prešlo se na **Photon API (`photon.komoot.io`)** koji pretražuje indeksiranu OpenStreetMap bazu po nazivima trgovačkih lanaca (Bingo, Konzum, Amko, Robot, Mercator, Tropic) uz filtriranje po kodu države (`BA`) i koordinatnom okviru. Uklonjeni su duplikati zaokruživanjem koordinata na 4 decimale, a dobijeni podaci su spremljeni u `data/bih_mala/lokacije.csv` i `data/bih_velika/lokacije.csv`.

## 30.11.2026. 
2. KORAK: Generisanje HVRPTW parametara i matrica udaljenosti (file: `pripremi_podatke.py`)

**Cilj:** Obogaćivanje prikupljenih lokacija stvarnim logističkim ograničenjima (potražnja u kg, vremenski prozori prijema robe, trajanje istovara i ograničenje pristupa za velike kamione), definisanje heterogene flote vozila (`vozila.csv`), te proračun matrica udaljenosti (km) i vremena vožnje (min) za obje instance.

**Šta je probano, a nije radilo:**
**Vanjski OSRM API za cestovne matrice i složena podjela u blokove:** Prvobitno je razmatrano korištenje javnog OSRM servisa uz dijeljenje velike matrice (111x111) u manje blokove zbog ograničenja dužine URL-a. Međutim, zbog prethodnih problema sa nestabilnošću i timeoutima javnih servera (Overpass), kao i nepotrebne složenosti koda, odustalo se od oslanjanja na vanjski mrežni servis u fazi pripreme podataka.

**Konačno rješenje i odluka:** Implementirana je jednostavna i brza skripta `src/utils/pripremi_podatke.py` sa fiksnim generatorom slučajnih brojeva (`seed = 42` za Sarajevo, `seed = 100` za BiH). Za proračun matrica udaljenosti (`udaljenosti_km.npy`) i vremena vožnje (`vremena_min.npy`) odabrana je Haversine formula pomnožena sa realnim cestovnim faktorom krivudavosti `1.3` za puteve u BiH i prosječnom brzinom dostavnog vozila od `50 km/h`. Definisana su dva tipa vozila (dostavni kamion 3.5t i šleper 12t) i generisani kompletni podaci (`marketi_hvrptw.csv`, `vozila.csv`) za manju instancu (25.693 kg) i veću instancu (164.383 kg).

## 30.11.2026. 
3. KORAK: Implementacija evaluatora i dva AI algoritma (fajlovi: `evaluator.py`, `pohlepni_2opt.py`, `simulirano_kaljenje.py`)

**Cilj:** Izrada zajedničke funkcije za provjeru svih HVRPTW ograničenja i proračun troška, te implementacija i testiranje dva algoritma za optimizaciju ruta: konstruktivne heuristike (Pohlepni algoritam + 2-opt) i metaheuristike iz predavanja (Simulirano kaljenje).

**Šta je probano, a nije radilo:**
1. **Nedovoljna flota na velikoj državnoj instanci (`15` malih + `12` velikih kamiona):** Prilikom prvog pokretanja `pohlepni_2opt.py` na instanci `bih_velika` (110 marketa širom BiH), algoritam je potrošio svih 27 raspoloživih vozila, a 9 marketa je ostalo neobiđeno (`Dopustivo: False`), jer mali kamioni koji polaze iz Sarajeva u udaljene gradove zbog vremena vožnje stignu obići samo 1–2 marketa unutar njihovih vremenskih prozora.
2. **Praćenje `__pycache__` i `venv` foldera u Gitu:** Nakon prvog uvoza modula (`import evaluator`), Python je automatski kreirao folder `__pycache__`, pa je bilo potrebno dopuniti `.gitignore` fajl.

**Konačno rješenje i odluka:**
- U `pripremi_podatke.py` povećana je dostupna flota za veliku državnu instancu na `30` malih i `20` velikih kamiona, čime je osigurano da za obje instance postoji dopustivo rješenje.
- U `.gitignore` su dodani `__pycache__/` i `venv/`.
- Implementirani su `evaluator.py` (sa funkcijom kazne od `10.000 KM` po prekršenom ograničenju), `pohlepni_2opt.py` i `simulirano_kaljenje.py` (sa operatorima premještanja i zamjene marketa). Oba algoritma su dala dopustiva rješenja: na maloj instanci Simulirano kaljenje je smanjilo trošak sa `931.14 KM` na `716.91 KM`, a na velikoj sa `6379.88 KM` na `5780.08 KM`.

## 18.12.2026. 
4. KORAK: Benchmark testiranje i usporedba algoritama (fajlovi: `pripremi_benchmark.py`, `uporedi_algoritme.py`)

**Cilj:** Priprema 6 standardnih benchmark instanci iz literature (Solomon 1987 za homogenu flotu i Liu & Shen 1999 za heterogenu flotu, kroz `C`, `R` i `RC` rasporede) te statistička usporedba oba algoritma kroz 10 različitih seedova.

**Šta je probano, a nije radilo:**
  - Pri prvom generiranju instanci s uskim vremenskim prozorima (`kraj_dana = 240.0` min), za udaljene kupce u `solomon_C101` i `solomon_R101` vozila nisu stizala obaviti istovar i vratiti se u depot prije kraja dana, pa nijedan seed nije dao dopustivo rješenje (`NaN`).

**Konačno rješenje i odluka:**
  - U `pripremi_benchmark.py` vremenski horizont za uske prozore proširen je na `400.0` min (`najranije` ograničeno na `65%` horizonta), čime je osigurana dopustivost svih instanci.
  - Izvršena je usporedba kroz 10 seedova i spremljene su tablice `docs/rezultati_bih.csv` i `docs/rezultati_benchmark.csv`. Simulirano kaljenje je nadmašilo Pohlepni + 2-opt na svim instancama (na `BiH_Mala_Sarajevo` prosjek `712.29 KM` vs `895.43 KM`; na `BiH_Velika_Drzava` prosjek `6161.20 KM` vs `6466.06 KM`; na `solomon_R101` odstupanje od literature iznosi svega `5.23%`).

## 18.12.2026. 
5. KORAK: Izrada interaktivne demo aplikacije s mapom (fajlovi: `src/app/aplikacija.py`)

**Cilj:** Izrada jednostavne web aplikacije za vizualni prikaz ruta na karti, provjeru dopustivosti i testiranje dodavanja novih lokacija u postojeću instancu.

**Šta je probano, a nije radilo:**
  - Direktno pokretanje naredbe `streamlit run ...` u PowerShellu nije radilo jer Pythonov `Scripts` folder nije u sistemskom `PATH`-u, a pri prvom pokretanju Streamlit je tražio unos e-mail adrese u terminalu.

**Konačno rješenje i odluka:**
  - Aplikacija je pokrenuta naredbom `python -m streamlit run src/app/aplikacija.py` (uz preskakanje e-mail upita pritiskom na `Enter`).
  - Implementiran je pregledan interfejs (`Streamlit` + `Folium`) koji omogućava odabir instance (`BiH_Mala` i `BiH_Velika`), odabir algoritma (`Simulirano kaljenje` i `Pohlepni + 2-opt`), dodavanje novog testnog marketa sa automatskim proračunom Haversine udaljenosti, te prikaz obojenih ruta na karti i detaljne tabele rasporeda po vozilima.

## 19. 12. 2026. - Zamjena sintetičkih benchmark instanci originalnim Solomon fajlovima

**Problem:** Stare benchmark instance bile su sintetički generisane (`random.Random`), pa poređenje s BKS iz literature nije bilo tačno (`solomon_C101` je imao odstupanje `222.49%`). U ranijem unosu dnevnika pisalo je `5.23%` za `solomon_R101`, a u CSV-u `8.50%`.

**Odluka i rješenje:** Preuzeti su originalni Solomon `.txt` fajlovi (`C101`, `R101`, `RC101`, `C201`, `R201`, `RC201`) u `data/benchmark/original/`. `pripremi_benchmark.py` sada čita depo i prvih 25 kupaca s Euklidskom udaljenošću (`1 jedinica = 1 min`), bez ograničenja pristupa i s kolonama usklađenim s `evaluator.py`.

**Ishod:** Ponovo je pokrenuto poređenje na 10 seedova i osvježen `docs/rezultati_benchmark.csv`. Odstupanja na Solomon instancama su se znatno smanjila (`R101` je pao na `2.65%`, `RC101` na `9.59%`, a `C101` na `58.60%`). Za `HC201/HR201/HRC201` korištene su originalne koordinate uz vlastitu heterogenu test-flotu (3 tipa vozila).

## 19. 12. 2026. – Pošteno poređenje algoritama (isti vremenski budžet)

**Problem:** U ranijem poređenju Pohlepni + 2-opt se pokretao samo jednom (~0.1–2.4 s), dok je Simulirano kaljenje dobijalo znatno više vremena (~7–20 s), pa poređenje nije bilo fer.

**Odluka i rješenje:** U `uporedi_algoritme.py` je uvedeno poređenje s istim vremenom: za svaki seed prvo radi SK, a zatim Pohlepni + 2-opt dobija tačno isti vremenski budžet (multi-start petlja s različitim pod-seedovima) i čuva najbolje dopustivo rješenje.

**Ishod:** Na maloj BiH instanci i svim benchmark instancama SK je ostao bolji i stabilniji. Na velikoj BiH instanci (110 marketa) multi-start Pohlepni + 2-opt je u istom vremenu (~25 s) dao bolji rezultat (`5543.33` vs `5885.41 KM`), jer je 1500 iteracija SK-a premalo za tako velik prostor pretrage.

## 20. 12. 2026. – Dopuna demo aplikacije (`src/app/aplikacija.py`)

**Problem:** Prva verzija aplikacije prikazivala je samo jedan algoritam, bez benchmark instanci u ravni, bez generisanja nove instance i bez vremena dolaska/prozora u tabeli rasporeda.

**Odluka i rješenje:** Dodan je prikaz oba algoritma jedan pored drugog (`st.columns(2)`), prikaz 6 benchmark instanci u 2D ravni (`matplotlib`), jednostavno generisanje nove instance u Sarajevu (broj marketa i broj vozila po tipu), te tabela rasporeda s vremenom dolaska i vremenskim prozorom. Kod je zadržan kratkim i preglednim radi lakšeg objašnjavanja na odbrani.

**Napomena:** zastarjeli `use_container_width=True` zamijenjen sa `width="stretch"`.

## 20. 12. 2026. – Provjera udaljenosti i dopuna dokumentacije

**Nalaz:** Ručnom provjerom 5 ruta iz Rajlovca na mapi utvrđeno je da procjena `Haversine × 1.3` potcjenjuje stvarnu gradsku udaljenost za oko `5–6 km` (stvarni odnos je `1.97×–2.81×`), što je zabilježeno u `README.md` kao ograničenje modela.

**Dokumentacija:** Dopunjeni su `README.md` (komande za pokretanje, opis podataka i tabela udaljenosti) i `AI_IZJAVA.md` (šta je promijenjeno/odbačeno).

## 21.12.2026. - Dodat najgori rezultat u poredjenje algoritama i tabele (kolone Pohlepni_Najgori i SK_Najgori već bile izračunate i ranije poslane u repozitorij)

## 28.12.2026. — Dopune i ispravke

**Popunjen `requirements.txt`:** Dodane sve korištene eksterne biblioteke s tačnim verzijama (`numpy`, `pandas`, `matplotlib`, `streamlit`, `folium`, `streamlit-folium`, `requests`).

**Nova instanca i `KeyError: 15` (`aplikacija.py`):** *„Nova instanca (Sarajevo)“* izdvojena je iz dropdowna pomoću `st.toggle` (umjesto `st.button` jer sam pamti stanje). Dodat `st.session_state["kljuc"]` da se pri promjeni instance ne bi crtale stare rute.

**Ubrzanje eksperimenata (`evaluator.py`, `simulirano_kaljenje.py`):** Umjesto stalnog čitanja pandas tabela i `copy.deepcopy` u petlji, podaci se jednom pripremaju kroz `pripremi_podatke` (`kes`) i rute kopiraju sa `r["marketi"][:]`.

## 29. 12. 2026. – Završne izmjene seminarskog rada, testiranje i generator seed-a

**Generator seed-a (`src/app/aplikacija.py`):** Dodano dugme za nasumični seed preko `st.session_state["seed"]` i `on_click` funkcije (uz ručni unos), te sakrivena `-`/`+` dugmad CSS-om radi čistijeg izgleda.

## 30. 12. 2026. – Cestovne rute umjesto zračnih linija (`src/app/aplikacija.py`)

**Problem:** Rute su se na mapi crtale kao ravne (zračne) linije između marketa umjesto po stvarnim cestama.

**Rješenje:** Dodana je funkcija `dohvati_cestovnu_rutu` (preko OSRM API-ja, uz `@st.cache_data`) koja iscrtava stvarnu geometriju puta, a ako servis nije dostupan, vraća ravne linije.