## Izjava o korištenju AI alata u izradi projekta

U izradi ovog projekta korišten je AI asistent (Google Gemini) u sljedećim fazama:

1. **Planiranje strukture projekta i formatiranja podataka:** Pomoć pri organizaciji direktorija i definiranju CSV/NPY formata za čuvanje instanci i matrica udaljenosti.

2. **Pisanje i otklanjanje grešaka u kodu:** Pomoć pri implementaciji evaluatora ograničenja (`evaluator.py`), algoritama (`pohlepni_2opt.py`, `simulirano_kaljenje.py`), benchmark skripti i interaktivne demo aplikacije (`aplikacija.py`), kao i rješavanje tehničkih problema (npr. prilagodba kapaciteta flote na velikoj instanci i usklađivanje kolona).

3. **Dokumentacija:** Strukturiranje dnevnika rada (`DNEVNIK.md`) i dokumentacije projekta (`README.md`).

4. **Word dokument:** Strukturiranje seminarskog rada.

## Šta je od predloženog promijenjeno ili odbačeno
- Prvobitne sintetički generisane benchmark instance su odbačene i zamijenjene originalnim Solomon (1987) `.txt` fajlovima radi tačnog poređenja s literaturom.
- Prvobitno poređenje algoritama (gdje je Simulirano kaljenje dobijalo više vremena) je promijenjeno u pošteno poređenje s istim vremenskim budžetom za oba algoritma.
