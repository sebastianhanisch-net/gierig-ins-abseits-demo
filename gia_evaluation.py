"""Verdikte als reine Funktionen (Art, Text). Art ist eine der Streamlit-Meldungen success, info, warning.

Die Verdikte bekommen Zahlen, keine Seeds: so prüft der Test Schwellen und jede Zahl im Text direkt."""

from gia_mdp import FIXPUNKT, GLEICHSTAND, LINKS, NAMEN, PENDELT, RECHTS

SUCCESS, INFO, WARNING = "success", "info", "warning"


TAUSENDER = "\u202f"   # schmales geschütztes Leerzeichen


def zahl(x: float, stellen: int = 2) -> str:
    """Deutsche Schreibweise: Komma als Dezimalzeichen, Tausender mit schmalem Leerzeichen, Minuszeichen statt Bindestrich."""
    text = f"{x:,.{stellen}f}".replace(",", TAUSENDER).replace(".", ",")
    if text.lstrip("-").strip("0, ") == "":
        text = text.lstrip("-")
    return text.replace("-", "−")


def vorzeichen(x: float, stellen: int = 2) -> str:
    text = zahl(x, stellen)
    return text if text.startswith("−") or x == 0 else "+" + text


def anteil(k: int, n: int, stellen: int = 1) -> str:
    return f"{zahl(100 * k / n, stellen)} %" if n else "–"


def bessere(guete_links: float, guete_rechts: float):
    """LINKS, RECHTS oder None (gleich gut)."""
    if guete_links == guete_rechts:
        return None
    return LINKS if guete_links > guete_rechts else RECHTS


def verdict_ablauf(start: int, ende: str, endpolitik, andere_endpolitik, guete_links: float, guete_rechts: float):
    """E1: Wohin führt gierig vom gewählten Start? `andere_endpolitik` ist der Fixpunkt vom anderen Start (None, wenn keiner)."""
    guete = (guete_links, guete_rechts)
    if ende == GLEICHSTAND:
        return INFO, "**Gleichstand:** Beide Schätzwerte sind gleich, gierig kann nicht entscheiden. Der Ablauf bleibt hier stehen."
    if ende == PENDELT:
        return WARNING, (
            f"**Pendeln:** Vom Start {NAMEN[start]} wechselt die gierige Politik zwischen links und rechts hin und her und kommt nie zur Ruhe "
            f"(wahrer Wert links {zahl(guete_links)}, rechts {zahl(guete_rechts)})."
        )
    assert ende == FIXPUNKT
    if andere_endpolitik is not None and andere_endpolitik != endpolitik:
        return INFO, (
            f"**Zwei Fixpunkte:** Start {NAMEN[start]} bleibt bei {NAMEN[endpolitik]} (wahrer Wert {zahl(guete[endpolitik])}), vom anderen Start "
            f"bliebe es bei {NAMEN[andere_endpolitik]} (wahrer Wert {zahl(guete[andere_endpolitik])}). Wo man beginnt, dort bleibt man."
        )
    gut = bessere(guete_links, guete_rechts)
    if gut is None:
        return INFO, f"**Gleich gut:** Beide Politiken sind {zahl(guete_links)} wert; die gierige Politik bleibt bei {NAMEN[endpolitik]}."
    auch = " Auch vom anderen Start führt gierig dorthin." if andere_endpolitik == endpolitik else ""
    ab = f"Vom Start {NAMEN[start]} führt gierig zu **{NAMEN[endpolitik]}** und bleibt dort"
    if endpolitik != gut:
        return WARNING, (
            f"**Ins Abseits:** {ab} (wahrer Wert {zahl(guete[endpolitik])}), obwohl {NAMEN[gut]} {zahl(guete[gut])} brächte.{auch}"
        )
    return SUCCESS, (
        f"**Gierig findet die bessere Politik:** {ab} (wahrer Wert {zahl(guete[endpolitik])} statt {zahl(guete[1 - endpolitik])}).{auch}"
    )


def _wahl(delta: float):
    """Gierige Wahl zum Abstand rechts minus links: LINKS, RECHTS oder None."""
    if abs(delta) < 1e-12:
        return None
    return RECHTS if delta > 0 else LINKS


def verdict_weich(delta0: float, delta1: float, delta_links: float, delta_rechts: float, eps: float, gut):
    """E2: Abstand (rechts minus links) bei ρ = 0 und ρ = 1, bei den beiden ε-gierigen Politiken (ρ = ε/2 und 1 − ε/2); `gut` = bessere Politik."""
    wahl_l, wahl_r = _wahl(delta_links), _wahl(delta_rechts)
    paar = (
        f"Mit ε = {zahl(eps)} wählt gierig nach der links gewählten Politik {_name(wahl_l)}, nach der rechts gewählten {_name(wahl_r)}."
    )
    if abs(delta0 - delta1) < 1e-12:
        if _wahl(delta0) is None:
            return INFO, "**Gleichstand:** Der Abstand ist für jedes ρ null, gierig kann nie entscheiden."
        w = _wahl(delta0)
        art = SUCCESS if w == gut else WARNING if gut is not None else INFO
        return art, (
            f"**Weicher handeln ändert nichts:** Der Abstand ist für jedes ρ gleich {vorzeichen(delta0)}, gierig wählt immer {_name(w)}. {paar}"
        )
    if delta0 * delta1 > 0:
        w = _wahl(delta0)
        art = SUCCESS if w == gut else WARNING if gut is not None else INFO
        return art, (
            f"**Weicher handeln ändert den Abstand, nicht die Wahl:** Der Abstand läuft von {vorzeichen(delta0)} (ρ = 0) nach {vorzeichen(delta1)} "
            f"(ρ = 1) und wechselt nie das Vorzeichen; gierig wählt immer {_name(w)}. {paar}"
        )
    if delta0 == 0 or delta1 == 0:
        return INFO, f"**Gleichstand am Rand:** Bei ρ = {0 if delta0 == 0 else 1} ist der Abstand null. {paar}"
    rho = delta0 / (delta0 - delta1)
    if wahl_l is None and wahl_r is None:
        return INFO, (
            f"**Gleichstand:** Mit ε = {zahl(eps)} liegen beide ε-gierigen Politiken genau auf der Schwelle ρ = {zahl(rho)}; "
            f"gierig ist nach beiden unentschieden."
        )
    if delta0 > 0:
        return WARNING, (
            f"**Fixpunkt nur als Mischung:** Unter ρ = {zahl(rho)} wählt gierig rechts, darüber links; bei ρ = {zahl(rho)} ist gierig unentschieden. "
            f"Nur eine Mischung genau dort wäre mit sich selbst verträglich; eine ε-gierige Politik liegt nur bei "
            f"ε = {zahl(2 * min(rho, 1 - rho))} genau dort. {paar}"
        )
    return INFO, (
        f"**Zwei Fixpunkte und eine Schwelle:** Unter ρ = {zahl(rho)} wählt gierig links, darüber rechts; wer unterhalb liegt, bleibt links, "
        f"wer oberhalb liegt, rechts. {paar}"
    )


def _name(w):
    return "unentschieden" if w is None else NAMEN[w]


def verdict_feld(klasse: str, a: float, c: float, eps: float, guete_links: float, guete_rechts: float, endpolitiken: tuple, pendelt: bool):
    """E3: Ausgang bei den Belohnungen a (B→D) und c (C→E) mit geteilten Gewichten; `endpolitiken`/`pendelt` aus der Rechnung mit ε."""
    werte = f"(wahrer Wert links {zahl(guete_links)}, rechts {zahl(guete_rechts)})"
    gut = bessere(guete_links, guete_rechts)
    if klasse == "gleichstand":
        if pendelt:
            folge = "pendelt die gierige Politik"
        elif len(endpolitiken) == 2:
            folge = "bleiben beide Politiken bei sich"
        elif len(endpolitiken) == 1:
            folge = f"enden beide Starts bei {NAMEN[endpolitiken[0]]}"
        else:
            folge = "bleibt es beim Gleichstand"
        if a == 0 and c == 0:
            grund = "Beide Belohnungen sind null. Ohne Erkundung ist gierig nach beiden Politiken unentschieden"
        elif a == 0 or c == 0:
            seite = NAMEN[LINKS] if a == 0 else NAMEN[RECHTS]
            grund = f"Eine Belohnung ist null. Ohne Erkundung ist gierig nach der {seite} gewählten Politik unentschieden"
        else:
            grund = "Bei einer der beiden Politiken ist der Abstand null"
        return INFO, f"**Gleichstand:** a = {zahl(a, 0)}, c = {zahl(c, 0)}: {grund}; mit ε = {zahl(eps)} {folge} {werte}."
    if klasse == "zwei":
        return INFO, f"**Zwei Fixpunkte:** Beide Politiken bleiben bei sich, das Ergebnis hängt am Start {werte}."
    if klasse == "pendeln":
        return WARNING, f"**Pendeln:** Die gierige Politik wechselt zwischen links und rechts und kommt nie zur Ruhe {werte}."
    ziel = endpolitiken[0]
    if gut is None:
        return INFO, f"**Gleich gut:** Alles endet bei {NAMEN[ziel]}, und beide Politiken sind gleich viel wert {werte}."
    if klasse == "abseits":
        return WARNING, f"**Ins Abseits:** Beide Starts enden bei {NAMEN[ziel]}, obwohl {NAMEN[gut]} besser wäre {werte}."
    return SUCCESS, f"**Beste Politik gefunden:** Beide Starts enden bei {NAMEN[ziel]} {werte}."


def verdict_haeufigkeit(zelle: dict, n: int, g: int):
    """E4: Häufigkeiten einer Zelle des Erzeugers (Nenner `gezaehlt`)."""
    m = zelle["gezaehlt"]
    art = WARNING if zelle["schlechteste"] else INFO
    return art, (
        f"**n = {n} Zustände, höchstens g = {g} Gruppen:** von {zahl(m, 0)} gezählten Instanzen enden alle Startpolitiken in derselben besten "
        f"Politik bei {zahl(zelle['beste'], 0)} ({anteil(zelle['beste'], m)}), in der schlechtesten bei {zahl(zelle['schlechteste'], 0)} "
        f"({anteil(zelle['schlechteste'], m, 2)}), davon bei {zahl(zelle['darstellbar'], 0)} trotz passender Gruppenwerte. "
        f"Bei mindestens einem Start pendelt die Politik in {zahl(zelle['pendeln'], 0)} Fällen ({anteil(zelle['pendeln'], m)})."
    )


def verdict_beispiel(ziele: list, guete: list):
    """Das gefundene Beispiel: je Start die Endpolitik (None: keine), dazu die Güte jeder Politik."""
    beste, schlechteste = max(guete), min(guete)
    n = len(ziele)
    if all(z is not None and guete[z] == schlechteste for z in ziele) and schlechteste < beste:
        return WARNING, (
            f"**Alle {n} Startpolitiken enden in der schlechtesten Politik** (wahrer Wert {zahl(schlechteste)}); die beste wäre {zahl(beste)} wert."
        )
    if all(z is not None and guete[z] == beste for z in ziele):
        return SUCCESS, f"**Alle {n} Startpolitiken enden in einer besten Politik** (wahrer Wert {zahl(beste)})."
    werte = sorted({guete[z] for z in ziele if z is not None})
    return INFO, f"**Gemischt:** Die Startpolitiken enden in Politiken mit den wahren Werten {', '.join(zahl(w) for w in werte)}."
