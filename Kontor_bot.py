#!/usr/bin/env python3
"""
Kontor-Bot: verbessert deine Business-KI "Kontor" in kleinen Schritten.

Jeder Lauf:
  1. liest kontor.html (deine Website) und aufgaben.txt (Ideenliste)
  2. bittet Claude um GENAU EINE kleine Verbesserung
  3. sichert die alte Version in backups/
  4. schreibt die neue Version und protokolliert sie in log.md

Start:  python kontor_bot.py
Dauerbetrieb: siehe README.md (cron oder GitHub Actions)
"""
import datetime
import os
import pathlib
import re
import shutil
import sys

import anthropic  # pip install anthropic

HERE = pathlib.Path(__file__).parent
SITE = HERE / "kontor.html"
TASKS = HERE / "aufgaben.txt"
LOG = HERE / "log.md"
BACKUPS = HERE / "backups"
MODEL = "claude-sonnet-4-6"

SYSTEM = """Du bist Entwickler der Chat-Website "Kontor". Kontor ist eine minimalistische
Business-KI (Chat mit Textblasen, eigenes Logo), die Betriebswirtschaft und
Unternehmensgrundlagen erklärt. Ihr Wissen ist direkt in der Seite eingebaut,
sie darf NICHT von einer externen KI-API abhängen.

Regeln:
- Mache pro Lauf genau EINE kleine, sichere Verbesserung (z. B. neue Wissenseinträge
  zu BWL-Themen, bessere Antwortlogik, kleiner Design-Feinschliff).
- Behalte Minimalismus und das Logo bei. Nichts Bestehendes löschen, was funktioniert.
- Die Seite bleibt EINE selbstständige HTML-Datei (CSS und JS inline, keine externen Dienste).
- Antworte in diesem Format und sonst nichts:
ZUSAMMENFASSUNG: <ein Satz, was du geändert hast>
<html_datei>
...komplette neue HTML-Datei...
</html_datei>
"""


def main() -> int:
    if not SITE.exists():
        print("kontor.html fehlt. Lege deine aktuelle Kontor-Seite neben dieses Skript.")
        return 1

    site = SITE.read_text(encoding="utf-8")
    tasks = TASKS.read_text(encoding="utf-8") if TASKS.exists() else "(keine Vorgaben)"
    recent = LOG.read_text(encoding="utf-8")[-3000:] if LOG.exists() else "(noch leer)"

    client = anthropic.Anthropic()  # liest ANTHROPIC_API_KEY aus der Umgebung
    reply = client.messages.create(
        model=MODEL,
        max_tokens=16000,
        system=SYSTEM,
        messages=[{
            "role": "user",
            "content": (
                f"Ideenliste:\n{tasks}\n\n"
                f"Bisheriges Protokoll (Auszug):\n{recent}\n\n"
                f"Aktuelle kontor.html:\n<html_datei>\n{site}\n</html_datei>\n\n"
                "Mach den nächsten kleinen Schritt."
            ),
        }],
    )
    text = "".join(b.text for b in reply.content if b.type == "text")

    m_html = re.search(r"<html_datei>\s*(.*?)\s*</html_datei>", text, re.S)
    m_sum = re.search(r"ZUSAMMENFASSUNG:\s*(.+)", text)
    if not m_html or "</html>" not in m_html.group(1).lower():
        print("Antwort unvollständig, nichts geändert.")
        return 1
    new_site = m_html.group(1)
    if len(new_site) < len(site) * 0.7:
        print("Neue Version wirkt stark gekürzt, nichts geändert (Sicherheitsbremse).")
        return 1

    BACKUPS.mkdir(exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y-%m-%d_%H%M")
    shutil.copy(SITE, BACKUPS / f"kontor_{stamp}.html")
    SITE.write_text(new_site, encoding="utf-8")

    summary = m_sum.group(1).strip() if m_sum else "(ohne Zusammenfassung)"
    with LOG.open("a", encoding="utf-8") as f:
        f.write(f"- {stamp}: {summary}\n")
    print("Fertig:", summary)
    return 0


if __name__ == "__main__":
    sys.exit(main())
