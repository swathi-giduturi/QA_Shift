"""Generate the bundled defect-triage datasets for the classic ML service (content/ml/).

    uv run python scripts/make_ml_data.py

The data is synthetic but shaped like a real bug tracker export: short defect titles in English,
Spanish and German for five product areas, structured fields filled in by the reporter, and a
severity label set by a triage lead. The same script always writes the same files (fixed seeds),
so the numbers in docs/API.md stay valid. Re-run it only on purpose: the lessons quote results
computed from these files.

Files written:
- defects.jsonl       400 labelled rows (June-August 2026), the training pipeline's input
- holdout.jsonl       120 labelled rows from September, same population, never used in training
- batch_stable.jsonl  150 rows from October, same population (labels added later by triage)
- batch_drift.jsonl   150 rows from October after the Spain and Germany launch (language shift)
- batch_dirty.jsonl   40 rows with planted data-quality problems, for the validation report
- annotations.jsonl   90 rows labelled independently by two annotators, for labelling quality
"""

from __future__ import annotations

import json
import math
import random
from datetime import date, timedelta
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "content" / "ml"

COMPONENTS = ["checkout", "login", "search", "reports", "mobile-app"]
REPORTERS = ["customer", "internal_qa", "monitoring"]

BROWSERS = ["Safari", "Firefox", "Chrome", "Edge"]
DEVICES = ["Android 14", "iPhone 15", "Pixel 8", "iPad", "Galaxy S23"]

# Titles per (language, severity, component). {b} is a browser, {d} a device, {n} a number.
TITLES: dict[str, dict[str, dict[str, list[str]]]] = {
    "en": {
        "high": {
            "checkout": ["Payment fails with error 500 at checkout", "Order charged twice after refresh",
                         "Checkout crashes when applying a coupon", "Card payments declined for all customers",
                         "Cart total wrong, customers overcharged", "Cannot complete purchase on {b}",
                         "Payment page hangs and orders are lost"],
            "login": ["Users cannot log in after password reset", "Login returns 500 for all users",
                      "Session expires right after sign in", "SSO login loop blocks access",
                      "Account locked after one failed attempt", "Two-factor code never arrives, users locked out",
                      "Login crashes on {b}"],
            "search": ["Search returns no results for any query", "Search page crashes on special characters",
                       "Search index missing all new products", "Search API times out under normal load",
                       "Search shows other customers' saved items", "Search down after deploy"],
            "reports": ["Monthly report shows other customers' data", "Report export loses rows above {n}",
                        "Revenue report totals wrong after refund", "Scheduled reports not sent since Monday",
                        "Dashboard crashes when opening sales report", "Report data lost after migration"],
            "mobile-app": ["App crashes on launch on {d}", "App freezes when uploading a photo",
                           "Push notifications sent to the wrong user", "Data lost after app update",
                           "Offline orders never sync", "App crashes when opening cart on {d}"],
        },
        "low": {
            "checkout": ["Typo in checkout button label", "Coupon field misaligned on {b}",
                         "Checkout footer colour slightly wrong", "Tooltip on delivery date is unclear",
                         "Shipping icon slightly blurry", "Extra space before currency symbol"],
            "login": ["Login page logo blurry on {d}", "Forgot password link underlined twice",
                      "Placeholder text cut off in email field", "Remember me checkbox misaligned",
                      "Typo in login error message", "Login button colour inconsistent with style guide"],
            "search": ["Search suggestions slow to appear sometimes", "Search box placeholder text unclear",
                       "Sort dropdown label has inconsistent casing", "Highlight colour in results too light",
                       "Typo in no results message", "Search icon slightly misaligned on {b}"],
            "reports": ["Chart legend overlaps title in report", "Report date format inconsistent",
                        "Export button tooltip missing", "Column header misaligned in PDF export",
                        "Typo in report page title", "Report table font slightly too small"],
            "mobile-app": ["Splash screen logo slightly off centre", "Dark mode text colour too light",
                           "Settings icon misaligned on {d}", "Typo in onboarding screen",
                           "Animation stutters on tab switch", "Badge count font too small on {d}"],
        },
    },
    "es": {
        "high": {
            "checkout": ["El pago falla con error 500 al finalizar la compra", "Pedido cobrado dos veces",
                         "La caja se bloquea al aplicar un cupón", "Pagos con tarjeta rechazados para todos"],
            "login": ["Los usuarios no pueden iniciar sesión", "El inicio de sesión devuelve error 500",
                      "La sesión caduca justo después de entrar", "Cuenta bloqueada tras un intento fallido"],
            "search": ["La búsqueda no devuelve resultados", "La página de búsqueda se bloquea",
                       "Faltan todos los productos nuevos en la búsqueda", "La búsqueda muestra datos de otros clientes"],
            "reports": ["El informe mensual muestra datos de otros clientes", "La exportación pierde filas",
                        "Totales de ingresos incorrectos en el informe", "Datos del informe perdidos tras la migración"],
            "mobile-app": ["La aplicación se cierra al iniciar en {d}", "La aplicación se congela al subir una foto",
                           "Datos perdidos tras actualizar la aplicación", "Los pedidos sin conexión nunca se sincronizan"],
        },
        "low": {
            "checkout": ["Error tipográfico en el botón de pago", "Campo de cupón desalineado en {b}",
                         "Color del pie de página ligeramente distinto", "Icono de envío un poco borroso"],
            "login": ["Logotipo borroso en la página de acceso", "Texto de ejemplo cortado en el campo de correo",
                      "Casilla recordarme desalineada", "Error tipográfico en el mensaje de acceso"],
            "search": ["Las sugerencias tardan en aparecer a veces", "Texto del buscador poco claro",
                       "Color de resaltado demasiado claro", "Error tipográfico en el mensaje sin resultados"],
            "reports": ["La leyenda del gráfico tapa el título", "Formato de fecha inconsistente en el informe",
                        "Falta la ayuda del botón exportar", "Encabezado de columna desalineado en el PDF"],
            "mobile-app": ["Logotipo de inicio un poco descentrado", "Texto demasiado claro en modo oscuro",
                           "Icono de ajustes desalineado en {d}", "Error tipográfico en la bienvenida"],
        },
    },
    "de": {
        "high": {
            "checkout": ["Zahlung schlägt an der Kasse mit Fehler 500 fehl", "Bestellung doppelt abgebucht",
                         "Kasse stürzt beim Einlösen eines Gutscheins ab", "Kartenzahlungen für alle Kunden abgelehnt"],
            "login": ["Benutzer können sich nicht anmelden", "Anmeldung liefert Fehler 500",
                      "Sitzung läuft direkt nach der Anmeldung ab", "Konto nach einem Fehlversuch gesperrt"],
            "search": ["Suche liefert keine Ergebnisse", "Suchseite stürzt bei Sonderzeichen ab",
                       "Neue Produkte fehlen komplett im Suchindex", "Suche zeigt Daten anderer Kunden"],
            "reports": ["Monatsbericht zeigt Daten anderer Kunden", "Berichtsexport verliert Zeilen",
                        "Umsatzsummen im Bericht falsch", "Berichtsdaten nach Migration verloren"],
            "mobile-app": ["App stürzt beim Start auf {d} ab", "App friert beim Hochladen eines Fotos ein",
                           "Daten nach App-Update verloren", "Offline-Bestellungen werden nie synchronisiert"],
        },
        "low": {
            "checkout": ["Tippfehler auf der Bezahlen-Schaltfläche", "Gutscheinfeld verschoben in {b}",
                         "Farbe der Fußzeile leicht falsch", "Versandsymbol etwas unscharf"],
            "login": ["Logo auf der Anmeldeseite unscharf", "Platzhaltertext im E-Mail-Feld abgeschnitten",
                      "Kontrollkästchen angemeldet bleiben verschoben", "Tippfehler in der Anmeldemeldung"],
            "search": ["Suchvorschläge erscheinen manchmal langsam", "Platzhalter im Suchfeld unklar",
                       "Hervorhebungsfarbe zu hell", "Tippfehler in der Meldung keine Treffer"],
            "reports": ["Diagrammlegende überdeckt den Titel", "Datumsformat im Bericht uneinheitlich",
                        "Tooltip der Exportschaltfläche fehlt", "Spaltenüberschrift im PDF verschoben"],
            "mobile-app": ["Startbildschirm-Logo leicht versetzt", "Text im Dunkelmodus zu hell",
                           "Einstellungssymbol verschoben auf {d}", "Tippfehler im Willkommensbildschirm"],
        },
    },
}

# Vague titles that carry no severity signal: the label then depends on the structured fields.
NEUTRAL: dict[str, list[str]] = {
    "en": ["Unexpected behaviour on {c} page", "Error message shown on {c}", "{C} not working as expected",
           "Problem with {c} reported by customer", "{C} issue after latest release"],
    "es": ["Comportamiento inesperado en {c}", "Mensaje de error en {c}", "{C} no funciona como se espera"],
    "de": ["Unerwartetes Verhalten bei {c}", "Fehlermeldung bei {c}", "{C} funktioniert nicht wie erwartet"],
}

HIGH_RATE = 0.36


def lognormal_int(rng: random.Random, median: float, sigma: float, cap: int = 2_000_000) -> int:
    return max(0, min(cap, int(round(median * math.exp(rng.gauss(0, sigma))))))


def make_title(rng: random.Random, lang: str, sev: str, comp: str, neutral_rate: float) -> str:
    if rng.random() < neutral_rate:
        t = rng.choice(NEUTRAL[lang])
    else:
        t = rng.choice(TITLES[lang][sev][comp])
    return (t.replace("{b}", rng.choice(BROWSERS)).replace("{d}", rng.choice(DEVICES))
             .replace("{n}", str(rng.choice([1000, 5000, 10000])))
             .replace("{c}", comp).replace("{C}", comp.capitalize()))


def make_rows(rng: random.Random, n: int, start: date, days: int, prefix: str,
              lang_mix: dict[str, float], noise: float = 0.03, dup_rate: float = 0.04,
              neutral_rate: float = 0.12, with_sla: bool = True) -> list[dict]:
    rows: list[dict] = []
    langs, weights = zip(*lang_mix.items())
    i = 0
    while len(rows) < n:
        if rows and rng.random() < dup_rate:  # the same defect filed again by someone else
            src = rng.choice(rows)
            row = {**src, "id": f"{prefix}-{len(rows) + 1:04d}",
                   "reporter_type": rng.choice(REPORTERS),
                   "created_at": (start + timedelta(days=rng.randrange(days))).isoformat()}
            rows.append(row)
            continue
        i += 1
        lang = rng.choices(langs, weights)[0]
        comp = rng.choice(COMPONENTS)
        sev = "high" if rng.random() < HIGH_RATE + (0.06 if comp in ("checkout", "login") else 0) else "low"
        reporter = rng.choices(REPORTERS, [0.5, 0.35, 0.15])[0]
        crash = rng.random() < (0.35 if sev == "high" else 0.12)
        users = lognormal_int(rng, 300 if sev == "high" else 60, 1.5)
        missing_p = 0.35 if reporter == "customer" else 0.05
        label = sev
        if rng.random() < noise:  # triage mistakes: the label disagrees with the evidence
            label = "low" if sev == "high" else "high"
        row = {
            "id": f"{prefix}-{len(rows) + 1:04d}",
            "title": make_title(rng, lang, sev, comp, neutral_rate),
            "component": comp,
            "language": lang,
            "reporter_type": reporter,
            "crash": crash,
            "steps_count": rng.randint(1, 9),
            "affected_users": None if rng.random() < missing_p else users,
            "created_at": (start + timedelta(days=rng.randrange(days))).isoformat(),
            "severity": label,
        }
        if with_sla:  # set by the triage lead after the severity is decided
            row["sla_hours"] = rng.choice([4, 8]) if label == "high" else rng.choice([48, 72, 120])
        rows.append(row)
    rows.sort(key=lambda r: (r["created_at"], r["id"]))
    for k, r in enumerate(rows, 1):
        r["id"] = f"{prefix}-{k:04d}"
    return rows


def dirty_rows(rng: random.Random) -> list[dict]:
    """40 rows: 22 clean, 18 with one planted problem each (listed in the comment per row)."""
    base = make_rows(rng, 30, date(2026, 10, 1), 30, "DQ", {"en": 0.7, "es": 0.15, "de": 0.15},
                     noise=0, dup_rate=0, with_sla=False)
    rows = [dict(r) for r in base[:22]]
    src = base[22:]
    k = 0

    def nxt(**changes) -> dict:
        nonlocal k
        r = dict(src[k % len(src)])
        r["id"] = f"DQ-{23 + k:04d}"
        k += 1
        for key, val in changes.items():
            if val is ...:
                r.pop(key, None)
            else:
                r[key] = val
        return r

    rows += [
        nxt(crash="false"),                    # bool sent as a string
        nxt(crash="yes"),                      # bool sent as a string
        nxt(affected_users="1,200"),           # number with a thousands separator
        nxt(affected_users="about 300"),       # free text in a number field
        nxt(affected_users=-5),                # out of range
        nxt(steps_count=3.5),                  # not an integer
        nxt(component="payments"),             # unknown category
        nxt(language="EN"),                    # wrong case
        nxt(language="fr"),                    # unsupported language
        nxt(title=...),                        # missing required field
        nxt(title="   "),                      # blank title
        nxt(reporter_type=...),                # missing required field
        nxt(severity="critical"),              # label outside the label set
        nxt(severity=None),                    # missing label
        nxt(title="Checkout page " + "very " * 80 + "slow"),  # title over 300 characters
    ]
    rows.append(dict(rows[3]))                 # exact duplicate row
    dup = dict(rows[5])
    dup["title"] = dup["title"] + " (again)"
    rows.append(dup)                           # duplicate id with different content
    rows.append({**rows[0], "id": "DQ-0999", "affected_users": 1_500_000_000})  # out of range
    return rows


def annotation_rows(rng: random.Random) -> list[dict]:
    """90 items with a gold label and two annotators. Annotator B is weak on German titles."""
    base = make_rows(rng, 90, date(2026, 9, 1), 30, "AN", {"en": 0.6, "es": 0.15, "de": 0.25},
                     noise=0, dup_rate=0, with_sla=False)
    out = []
    for r in base:
        gold = r["severity"]
        flip = {"high": "low", "low": "high"}
        a = flip[gold] if rng.random() < 0.06 else gold
        b_err = 0.35 if r["language"] == "de" else 0.08
        b = flip[gold] if rng.random() < b_err else gold
        out.append({"id": r["id"], "title": r["title"], "component": r["component"],
                    "language": r["language"], "annotator_a": a, "annotator_b": b, "gold": gold})
    return out


def write(name: str, rows: list[dict]) -> None:
    path = OUT / name
    with path.open("w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"{path.relative_to(OUT.parent.parent)}: {len(rows)} rows")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    base_mix = {"en": 0.6, "es": 0.2, "de": 0.2}
    write("defects.jsonl", make_rows(random.Random(101), 600, date(2026, 6, 1), 92, "D", base_mix))
    write("holdout.jsonl", make_rows(random.Random(202), 200, date(2026, 9, 1), 30, "H", base_mix,
                                     dup_rate=0.0))
    write("batch_stable.jsonl", make_rows(random.Random(303), 200, date(2026, 10, 1), 31, "S",
                                          base_mix, dup_rate=0.0, with_sla=False))
    write("batch_drift.jsonl", make_rows(random.Random(404), 200, date(2026, 10, 1), 31, "G",
                                         {"en": 0.3, "es": 0.25, "de": 0.45}, dup_rate=0.0,
                                         with_sla=False))
    write("batch_dirty.jsonl", dirty_rows(random.Random(505)))
    write("annotations.jsonl", annotation_rows(random.Random(606)))


if __name__ == "__main__":
    main()
