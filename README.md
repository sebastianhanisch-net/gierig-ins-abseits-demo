# Gierig ins Abseits – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-gierig-ins-abseits-demo.streamlit.app/)**

Teil der Reihe „Lernen mit Merkmalen“ in den „Konzepten“ für die Website „Sebastian Hanisch – Operations Research und Machine Learning“. Die Reihe fragt, was mit dem Lernen passiert, wenn statt eines Tabellenfachs je Zustand Gewichte über Merkmalen gelernt werden. In „Wohin TD läuft“ geht es nur ums Bewerten einer festen Politik; hier kommt das Verbessern dazu: Aus den Schätzwerten wird gierig eine neue Politik. In „Steuern mit Näherung“ wird dann schon beim Lernen gesteuert.

## Warum dieses Problem

Eine bekannte Gefahr der Näherung ist, dass die Werte davonlaufen. Es gibt eine zweite, unauffälligere: Die Werte bleiben beschränkt, die Gewichte passen so gut wie möglich zu den Werten, und trotzdem kann gieriges Handeln zur schlechteren Politik führen. Der Effekt ist bekannt (Young und Sutton 2020); diese Demo zeigt ihn an einer kleinen Welt, rechnet ihn nach und zählt, wie oft er bei Zufallsinstanzen auftritt.

## Modell

* **Welt** (Aufbau nach Young und Sutton 2020; die Belohnungen der Fälle „Ins Abseits“ und „Pendeln“ sind die ihrer Beispiele 1c und 1a, die von „Zwei Fixpunkte“ selbst gewählt): In A geht man links (über B nach D) oder rechts (über C nach E), dann ist der Weg fest. Die Belohnungen B→D = a, D→Ende = b, C→E = c, E→Ende = d, aus A heraus 0, γ = 1.
* **Merkmale:** B und E teilen ein Gewicht, C und D teilen eines, A hat ein eigenes. Gegenprobe: ein Gewicht je Zustand (Tabelle).
* **Bewerten:** die Gewichte sind die gewichteten kleinsten Quadrate zu den wahren Werten, gewichtet mit den Besuchen der Politik (keine Stichproben, kein Bootstrapping). Bei Gruppenmerkmalen ist das je Gruppe das gewichtete Mittel.
* **Verbessern:** ein Schritt Vorausschau mit bekanntem Modell; rechts, wenn der Schätzwert von C höher ist als der von B.
* **Weich bewerten:** bewertet wird die ε-gierige Politik (Vorgabe ε = 0,01), also rechts mit ρ = ε/2 oder ρ = 1 − ε/2, damit jeder Zustand besucht wird.
* **Drei Fälle** (nur die Belohnungen auf den Pfaden ändern sich, (a, b, c, d)): „Ins Abseits“ (1, −1, −1, 3), „Pendeln“ (−1, 1, −1, 3), „Zwei Fixpunkte“ (1, 0, 1, 2).

Formeln stehen im Expander 📐 der App: mit ρ als Wahrscheinlichkeit für rechts ist der Schätzwert-Unterschied rechts minus links Δ(ρ) = ρ·c − (1 − ρ)·a; b und d kürzen sich heraus.

## Befunde (gemessen, keine Behauptungen)

Alle Aussagen der oberen Tabelle gelten für die Welt mit fünf Zuständen, die genannten Belohnungen und ε = 0,01, wo nicht anders gesagt.

| Frage | Befund | Test |
|---|---|---|
| Wohin führt gierig im Fall „Ins Abseits“? | Von beiden Startpolitiken führt gierig zu links (wahrer Wert 0), obwohl rechts 2 wert ist. Der Schätzwert links ist für jedes ρ um 1 höher als rechts. | `test_claims.py`, `test_mdp.py` |
| Fall „Pendeln“ | Die gierige Politik wechselt von links nach rechts und zurück; bei ρ = 0,5 ist gierig unentschieden. | `test_claims.py` |
| Fall „Zwei Fixpunkte“ | Beide Politiken bleiben bei sich; wahrer Wert links 1, rechts 3. | `test_claims.py` |
| Gegenprobe Tabelle | Mit einem Gewicht je Zustand landet gierig in allen drei Fällen von beiden Starts in der besseren Politik. | `test_mdp.py` |
| Hilft weicher handeln? | Im Fall „Ins Abseits“ nein: Δ(ρ) = −1 für jedes ρ, also auch für ε = 1. | `test_claims.py` |
| Wann bleibt links, wann rechts bei sich? | Für a, c ≠ 0 und hinreichend kleines ε: links bleibt genau dann bei sich, wenn a > 0, rechts genau dann, wenn c > 0. Bei ganzzahligen a und c von −3 bis 3, beide ungleich 0, gilt das auch mit ε = 0,01. | `test_mdp.py`, `test_oracle_gierig_ins_abseits.py` |
| Feld der Belohnungen | Im Raster a, c von −3 bis 3 (b = −1, d = 3, 49 Felder) liegen 13 auf „Gleichstand“ (a = 0 oder c = 0), 9 auf „zwei Fixpunkte“, 9 auf „pendelt“; 3 auf „endet in der schlechteren Politik“ und 15 auf „endet in einer besten Politik“ (davon 3 mit gleich guten Politiken). | `test_claims.py` |

### Wie oft passiert das bei Zufallsinstanzen?

Erzeuger: n Zustände in fester Reihenfolge, zwei Aktionen, Nachfolger immer weiter hinten (oder Ende), Belohnungen ganzzahlig −2 bis 2, γ = 1, jeder Zustand zufällig in einer von g Gruppen. Bewertet mit ε = 0,1, Zufalls-Seed 1, 100 000 Ziehungen je Zelle. Gezählt werden nur Instanzen, die keine Tabelle sind, keine zwei gleichen Aktionen haben, ohne Gleichstand bei irgendeiner Politik auskommen und verschieden gute Politiken haben.

Für n = 4 und g = 3: 59 798 Instanzen gezählt.

| Ausgang (alle 16 Startpolitiken) | Instanzen |
|---|---|
| alle enden in derselben besten Politik | 53 565 |
| alle enden in derselben Politik, weder beste noch schlechteste | 1 771 |
| alle enden in der schlechtesten Politik | 57 (0,10 %) |
| ... davon, obwohl passende Gruppenwerte eine beste Politik gäben | 54 |
| verschiedene Fixpunkte je nach Start (ohne Pendeln) | 3 005 |
| bei mindestens einem Start pendelt die Politik | 1 400 |

Die Häufigkeit gilt nur für diesen Erzeuger. Die kleinen Anteile hängen merklich an der Ziehung: bei n = 6 und g = 4 sind es mit Zufalls-Seed 1 0,02 % und mit Zufalls-Seed 2 0,04 %. Die Zellen mit anderen n und g stehen in der App (Experiment 4) und in `gia_haeufigkeit.json`:

| n | g | gezählt | alle in derselben besten | alle in der schlechtesten | davon trotz passender Werte | pendelt | schlechteste, Zufalls-Seed 2 |
|---|---|---|---|---|---|---|---|
| 3 | 2 | 65 335 | 91,4 % | 123 (0,19 %) | 116 | 1,6 % | 0,19 % |
| 3 | 3 | 51 127 | 92,0 % | 94 (0,18 %) | 86 | 1,5 % | 0,15 % |
| 3 | 4 | 41 084 | 92,1 % | 69 (0,17 %) | 64 | 1,6 % | 0,15 % |
| 4 | 2 | 58 895 | 86,7 % | 83 (0,14 %) | 74 | 2,8 % | 0,16 % |
| 4 | 3 | 59 798 | 89,6 % | 57 (0,10 %) | 54 | 2,3 % | 0,12 % |
| 4 | 4 | 54 533 | 90,9 % | 36 (0,07 %) | 35 | 2,1 % | 0,08 % |
| 5 | 2 | 53 805 | 82,4 % | 53 (0,10 %) | 49 | 4,1 % | 0,11 % |
| 5 | 3 | 55 581 | 85,6 % | 41 (0,07 %) | 38 | 3,8 % | 0,08 % |
| 5 | 4 | 56 178 | 88,0 % | 32 (0,06 %) | 30 | 3,3 % | 0,05 % |
| 6 | 2 | 48 835 | 78,4 % | 29 (0,06 %) | 27 | 5,2 % | 0,08 % |
| 6 | 3 | 51 322 | 81,6 % | 30 (0,06 %) | 28 | 5,1 % | 0,07 % |
| 6 | 4 | 52 353 | 84,6 % | 12 (0,02 %) | 11 | 4,4 % | 0,04 % |

„Derselben“ zählt: Enden die Starts in verschiedenen, gleich guten Politiken, steht die Instanz nicht in dieser Spalte. Bei n = 4 und g = 3 haben 298 der 3 005 Instanzen mit verschiedenen Fixpunkten an allen denselben Wert, 291 davon den besten; nach Wert gezählt enden also 53 856 (90,1 %) von jedem Start in einer besten Politik.

Andere Erkundung (n = 4, g = 3, sonst wie oben): mit ε = 0,01 enden 57 von 59 789 Instanzen in der schlechtesten Politik, mit ε = 0,3 enden 58 von 59 798 Instanzen in der schlechtesten Politik.

**Ein Beispiel aus dem Erzeuger** (n = 4, g = 3, Instanz Nummer 93 899): Von allen 16 Startpolitiken führt gierig in die schlechteste Politik (wahrer Wert 0), obwohl die beste 2 wert ist; das gilt für ε = 0,01, 0,1, 0,3 und 1. Mit einem Gewicht je Zustand endet jeder Start in der besten.

## Befunde und Korrekturen gegenüber dem Plan

* **Die Vorzeichenregel ist eine Grenzfall-Regel.** Für ε > 0 ist die Bedingung für „links bleibt links“ (1 − ε/2)·a > (ε/2)·c. Bei a = 0 ist sie zum Beispiel für c < 0 erfüllt, links bleibt also bei sich, obwohl a nicht positiv ist. Die Demo nennt a = 0 oder c = 0 deshalb „Gleichstand“ (ohne Erkundung ist dann eine der beiden Politiken unentschieden, bei a = c = 0 beide) und sagt dazu, was mit ε = 0,01 passiert.
* **Gegenprobe Tabelle im Erzeuger:** In der Welt mit fünf Zuständen findet die Tabelle die bessere Politik. Im Erzeuger endet sie bei ε = 0,1 in keiner gezählten Instanz bei einer schlechteren Politik; bei ε = 0,3 dagegen in 207 von 59 798 Instanzen ohne Gleichstand (n = 4, g = 3), weil dann die weiche Politik bewertet wird. Bei ε = 0,1 tritt bei 278 von 59 798 Instanzen (n = 4, g = 3) bei irgendeiner Politik ein Gleichstand auf, diese sind nicht mitgezählt (in 59 520 enden alle Starts in einer besten Politik).
* **Passende Gruppenwerte, zwei Rechenwege:** Die Vormessung suchte sie im Raster von −8 bis 8; die Demo entscheidet exakt über Differenzbedingungen. Bei n = 4 und g = 3 stimmen beide Wege für alle 57 Instanzen überein (54 ja, 3 nein), bei n = 3 und g = 4 (mehr Gruppen als Zustände) für alle 69 (64 ja, 5 nein).
* Die übrigen Zahlen der Vormessung (59 798, 57, 54, 1 400, 3 005) sind bestätigt. Die in der Vormessung genannte Rechnung auf einer stetigen Fläche ist nicht Teil dieser Demo.

## Ehrliche Grenzen

* Die fünf Zustände sind handverlesen: nur in A wird entschieden. Die Gruppen sind absichtlich ungünstig (B mit E, C mit D).
* Bewertet wird ohne Stichproben und mit bekanntem Modell. Was Rauschen, fehlende Daten oder ein unbekanntes Modell ändern, ist hier nicht gemessen.
* Die Häufigkeit gilt nur für den beschriebenen Erzeuger (kurze Ketten ohne Zyklen, ein Zufallszug der Gruppen); sie sagt nichts darüber, wie oft das in Anwendungen vorkommt.
* Bewertet wird ε-gierig, verbessert wird immer hart gierig. Gedämpfte Aktualisierungen, andere weiche Politikwahlen (Softmax) und Politiksuche sind nicht gemessen.

## Abgrenzung

* [Die Lücke in den Logdaten](https://sebastianhanisch-abdeckungsluecke-demo.streamlit.app/) handelt von nie beobachteten Daten; hier fehlt nichts, die Merkmale sind zu grob geteilt.
* [Policy Gradient / REINFORCE](https://sebastianhanisch-policy-gradient-demo.streamlit.app/) verschiebt die Politik direkt. Nach Young und Sutton (Abschnitt 4) zeigt ein Politikgradient mit vollen Rückgaben bei passend abnehmender Schrittweite weder Pendeln noch eine abstoßende beste Politik; lokale Optima sind trotzdem möglich. Hier nicht nachgemessen.

## Verifikation

- **Handwerte:** Werte, Gruppenmittel, gierige Wahl, die drei Fälle und die Vorzeichenregel über ein Raster (`test_mdp.py`).
- **Orakel:** anderer Rechenweg, das volle Übergangsmodell, Werte und Besuche aus linearen Gleichungssystemen, Gewichte aus den Normalgleichungen in exakten Brüchen, Abläufe per Vollaufzählung (`test_oracle_gierig_ins_abseits.py`). Für den Erzeuger eine Schleife je Instanz mit Kleinste-Quadrate-Lösung und reinem Python-SplitMix64, als Stichprobe (die ersten 800, 1 200, 300 und 150 Ziehungen der Zellen n/g = 3/2, 4/3, 5/3 und 6/4), sowie eine Rastersuche für die passenden Gruppenwerte in den Zellen 4/3 und 3/4 (`test_oracle_haeufigkeit.py`).
- **Zahlen dieser README:** `test_claims.py`; die große Tabelle wird gegen `gia_haeufigkeit.json` und dort gegen neu gerechnete Zellen geprüft, die übrigen Zellen prüft `python tools/baue_haeufigkeit.py --check`. `--check` rechnet mit demselben Code: er prüft, ob Datei und Code zusammenpassen, nicht ob der Code stimmt.
- **Oberfläche:** AppTest (Standard, jedes Preset, jeder Knopf, jeder Regler an seinen Grenzen, Permalink, PDF), Layout, Footer, Laufzeit-Importe, Zufallsquelle, `modul_frisch`.
- Zusammen 146 Tests (`pytest --collect-only -q tests`).

## Dateistruktur

| Datei | Zweck |
|---|---|
| `app.py` | Streamlit-App mit vier Experimenten |
| `gia_mdp.py` | Die Welt mit fünf Zuständen: Werte, Gewichte, gieriger Ablauf, Klassen |
| `gia_haeufigkeit.py` | Erzeuger, vektorisierte Aufzählung aller Politiken, das Beispiel 93 899 |
| `gia_haeufigkeit.json` | Eingefrorene Häufigkeiten aus `tools/baue_haeufigkeit.py` |
| `gia_evaluation.py` | Verdikte als reine Funktionen |
| `gia_visualization.py` | Plotly-Abbildungen (Achsen gesperrt) |
| `gia_constants.py`, `gia_presets.py`, `gia_layout.py` | Fälle, Farben, Presets, Permalink, fester Kopf |
| `gia_pdf_export.py` | PDF-Zusammenfassung (fpdf2), erst auf Klick |
| `gia_rng.py` | SplitMix64 (wortgleiche Kopie der Linienquelle) |
| `modul_frisch.py` | Hilfsmodule nach einem Update neu laden |
| `tools/baue_haeufigkeit.py` | Erzeugt und prüft die Häufigkeiten |
| `tests/` | Siehe Verifikation |
| `requirements.txt`, `requirements-dev.txt`, `.github/workflows/tests.yml`, `.streamlit/config.toml` | Laufzeit, Tests, CI (Python 3.12) |

## Bewusst nicht enthalten

* Stetige Zustandsräume, LSPI, Politiksuche, Lernen mit Stichproben und Exploration beim Fahren: je eigene Fragen.
* Ein Regler für beliebige Gruppierungen: die zwei Gruppenpaare sind der Gegenstand des Beispiels.
* Aussagen darüber, wie häufig der Effekt in Anwendungen ist.

## Literatur

* Young, K., Sutton, R. S. (2020), arXiv 2010.15268. Nur über ein Hilfsmodell gelesen (Abschnitte 2 bis 5). Die Belohnungen der Fälle „Ins Abseits“ und „Pendeln“ ergeben die dort für die Beispiele 1c und 1a angegebenen Näherungswerte (Gewicht für B und E: 3ρ; für C und D: 3ρ − 1 bzw. 1 + ρ); „Zwei Fixpunkte“ ist selbst gewählt.
* Frühere Arbeiten zum Pendeln, nach dem Zitat dort: Gordon (1996), Bertsekas (2011). Nicht selbst gelesen.

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py --server.port 9715
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, Plotly, NumPy und fpdf2.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
