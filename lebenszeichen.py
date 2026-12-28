"""Tägliches Lebenszeichen per Telegram, Montag bis Donnerstag nach US-Börsenschluss.

Damit Stille von einem Ausfall zu unterscheiden ist: kommt auch dann, wenn es nichts Neues gibt
oder die Börse zu war. Freitags übernimmt die Wochenübersicht. Der Text stammt aus reports/kurz.md
(letzter voller Lauf); dazu das Datum der letzten Video-Auswertung (läuft auf dem Büro-PC).

Vorschau lokal (sendet nichts):  .venv/Scripts/python lebenszeichen.py
"""

import json
import sys
from datetime import date, datetime
from pathlib import Path

BASIS = Path(__file__).parent
AB_STUNDE = 22           # Berlin; der US-Lauf um 16:10 New York liegt nach 22 Uhr
VIDEO_WARNUNG_TAGE = 2   # ab so vielen Tagen ohne Video-Auswertung kommt ein Hinweis


def us_handelstag(heute):
    """True/False, ob die US-Börse heute gehandelt hat; None, wenn die Abfrage scheitert."""
    try:
        import yfinance as yf
        from monitor import session
        h = yf.Ticker("^GSPC", session=session()).history(period="5d")
        return h.index[-1].date() == heute if len(h) else None
    except Exception:
        return None


def video_zeile(heute, ordner=BASIS / "recherche"):
    tage = sorted(p.name[:10] for p in ordner.glob("20*_videos.md"))
    if not tage:
        return None
    letzter = date.fromisoformat(tage[-1])
    alt = (heute - letzter).days
    if alt >= VIDEO_WARNUNG_TAGE:
        return f"Achtung: letzte Video-Auswertung am {letzter:%d.%m.}, vor {alt} Tagen. Entweder gab es keine neuen Videos oder der Büro-PC war aus."
    return f"Letzte Video-Auswertung: {letzter:%d.%m.}"


def text(kurz, heute, handelstag=True):
    zeilen = kurz.replace("**", "").splitlines()
    z = [f"Monitor läuft ({heute:%d.%m.%Y})", ""]
    if handelstag is False:
        z.append("US-Börse heute geschlossen, Kurse vom letzten Handelstag.")
    z += [x for x in zeilen if x.startswith(("Markt:", "Stimmung:", "Depot:"))]
    wichtig = []
    if "Wichtig heute:" in zeilen:
        for x in zeilen[zeilen.index("Wichtig heute:") + 1:]:
            if not x.startswith("- "):
                break
            wichtig.append(x)
    if not wichtig or wichtig == ["- nichts"]:
        z += ["", "Keine neuen wichtigen Signale heute."]
    else:
        z += ["", f"Wichtige Signale heute ({len(wichtig)}):"] + wichtig[:8]
        if len(wichtig) > 8:
            z.append(f"- und {len(wichtig) - 8} weitere, siehe Dashboard")
    video = video_zeile(heute)
    return "\n".join(z + (["", video] if video else []))


def faellig(state, jetzt):
    """Montag bis Donnerstag ab 22 Uhr, einmal pro Tag."""
    return jetzt.weekday() < 4 and jetzt.hour >= AB_STUNDE and state.get("_lebenszeichen") != jetzt.date().isoformat()


def pruefe_und_sende(kurz_pfad, state_pfad, jetzt=None):
    jetzt = jetzt or datetime.now()
    state = json.loads(state_pfad.read_text(encoding="utf-8")) if state_pfad.exists() else {}
    if not faellig(state, jetzt):
        return False
    import telegram
    heute = jetzt.date()
    telegram.senden(text(kurz_pfad.read_text(encoding="utf-8"), heute, us_handelstag(heute)))
    state["_lebenszeichen"] = heute.isoformat()
    state_pfad.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")
    return True


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print(text((BASIS / "reports" / "kurz.md").read_text(encoding="utf-8"), date.today(), us_handelstag(date.today())))
