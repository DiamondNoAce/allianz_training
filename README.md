# Service Training Studio

Hochschulprototyp für Information Systems Engineering – textbasierte Simulation herausfordernder Telefonate im Allianz-Kundenservice. Keine offizielle Allianz-Anwendung.

## 1. Start in VS Code auf macOS

1. ZIP entpacken und den gesamten Ordner `allianz_training` in VS Code öffnen (File → Open Folder).
2. Terminal → New Terminal. Prüfen: `python3 --version` (empfohlen: Python 3.12).
3. Folgende Befehle einzeln ausführen:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
cp .env.example .env
```

4. `.env` im VS-Code-Explorer öffnen. Hinter `BLABLADOR_API_KEY=` den eigenen Token eintragen (kein Leerzeichen). Standardmodell `alias-fast`, API-Adresse `https://api.blablador.fz-juelich.de/v1`. Falls eure Kursvorgabe abweicht, die beiden Werte anpassen. `.env` nicht hochladen, nicht in Git einchecken und nicht weitergeben.
5. VS Code: Cmd+Shift+P → Python: Select Interpreter → `.venv/bin/python` auswählen.
6. Optional den lokalen Logiktest und den echten KI-Verbindungstest ausführen:

```bash
python -m unittest discover -s tests -v
python check_api.py
```

7. Frontend starten:

```bash
python -m streamlit run app.py
```

Im Browser öffnet sich die lokale Oberfläche, standardmäßig http://localhost:8501. Stoppen: Ctrl+C im Terminal. Bei erneutem Öffnen des Projekts zuerst die virtuelle Umgebung aktivieren.

## 2. Dateien und Verantwortlichkeiten

| Datei | Inhalt |
|---|---|
| `app.py` | Streamlit, Kategorie/Case/Erfahrung auswählen, Chat, simulierte Aktenauskunft, Feedback, Wiederholung |
| `agents.py` | Alle sechs Agenten, Task-Prompts, strukturierte Ausgaben, vier Crew-Aufrufe, Blablador-Konfiguration |
| `models.py` | Pydantic-Datenmodelle und Score-Berechnung |
| `cases.py` | Vier Pflichtfälle, Themenkatalog, Leitfaden, freigegebene Trainingsreferenzen |
| `engine.py` | Zustand, Faktenfreigabe, Eskalationsstufen, Nachrichtenlimit, Gesprächsende |
| `check_api.py` | Echter Verbindungstest mit einem kleinen CrewAI-Aufruf |
| `tests/test_engine.py` | Offline-Tests mit simulierten Agentenantworten |
| `.env.example` | Konfiguration ohne Zugangsdaten |
| `requirements.txt` | Abhängigkeiten |

## 3. Agenten und Ausführung

- **Scenario Design Crew:** Agent 6 erstellt ein neues Szenario; vier feste Pflichtfälle umgehen diesen Schritt. Pydantic prüft die Struktur; generierte Fälle sind nicht fachlich freigegeben.
- **Conversation Analysis Crew:** Agent 2 prüft Verlauf, Kriterien, Prozess und Eskalation; Agent 4 gibt nur vorgeschlagene Fakten-IDs zurück. Python prüft ID, Freigabevorschlag, wörtlichen Bezug zur Anfrage, Zugriffsklasse und vorhandene Freigaben. Die semantische Prüfung bleibt KI-gestützt, nicht vollständig deterministisch.
- **Customer Simulation Crew:** Agent 1 antwortet in der Kundenrolle, erhält ausschließlich öffentliche und freigegebene Kundenfakten, nie die ganze Fallakte. Interne Informationen werden bei einer simulierten Aktenabfrage separat angezeigt. Die Kundenantwort kann eine Folgeunterbrechung enthalten.
- **Evaluation & Feedback Crew:** Agent 3 schreibt Feedback, Agent 5 prüft es. Bei Korrekturbedarf wird ein kompletter Überarbeitungslauf ausgeführt. Bei erneutem Fehler wird die Anzeige gesperrt. Python berechnet den Score aus fünf KPIs gleichgewichtet. Ist ein KPI nicht beurteilbar, ist auch der Gesamt-Score nicht beurteilbar.

## 4. Ablauf testen

1. Kategorie Trauer & Existenz → Pflichtszenario → Training starten.
2. Empathisch begrüßen und nach der Vertragsnummer fragen. Die KI soll nur die angefragte Information nennen.
3. Beispiel: „Ich prüfe intern den Status und die Ursache der Auszahlungsverzögerung.“ Eine passende Aktenauskunft sollte rechts erscheinen. Den Fehler erst nach der Auskunft erläutern und einen konkreten nächsten Schritt/Rückruf anbieten.
4. Alternativ im selben Fall unpassend reagieren und Eskalation auslösen. Stufe 5 beendet automatisch. Nach 100 einzelnen Chatnachrichten (beide Rollen einschließlich Einstieg) wird ebenfalls beendet.
5. Nach Ende sollte das Feedback automatisch entstehen. Bei einem Fehler kann es erneut angefordert werden. Dasselbe Szenario erneut trainieren setzt den Zustand zurück.
6. Neues KI-Szenario auswählen, Thema und Schwierigkeitsgrad einstellen; prüfen, ob der erzeugte Fall anders als der Pflichtfall ist.
7. Für Präsentation: mit einem guten und einem schlechten Gespräch demonstrieren; fachliche Aussagen und Feedback manuell prüfen.

## 5. Entscheidungen, Grenzen und Sicherheit

- Feste Fälle beginnen wie im Prompt mit der Kundennachricht; die Begrüßung erfolgt in der ersten Mitarbeiterantwort. Neue Fälle haben ebenfalls einen Kundeneinstieg.
- Feste Startstufen und Schwierigkeitsgrade sind technische Annahmen (Claudia 3, Thomas 4, Heinrich 2, Markus 2). Schwierigkeit kann für neue Fälle gewählt werden. Feste Fallakten bleiben unverändert.
- Vertragsnummern haben aus Sicherheitsgründen ein TRAIN-Präfix; fehlende Nummern, Platzhalter-Kontaktdaten und das fiktive Geburtsdatum wurden ergänzt. Interne Ursachen, fehlende Dokumente und Vertragsprüfungen liegen als simulierte Aktenauskunft vor und werden nicht als Kundenwissen freigegeben. Der Konfliktfokus wurde passend zu Deeskalation präzisiert. Bei manueller Beendigung wird differenziertes Feedback erstellt.
- Fachinformationen aus eurem Prompt sind Fallannahmen, keine geprüften Rechts- oder Allianz-Vorgaben. Keine Verbindung zu echten Vertrags-/CRM-Systemen, keine Sprach-/VoC-Aufzeichnung, kein Login, keine Datenbank, kein Produktivbetrieb. App-/VoC-Angebote werden nur als Gesprächsinhalte trainiert.
- Keine dauerhafte Speicherung durch die App selbst (nur Streamlit-Session). CrewAI kann eigene Laufzeitdaten/Logs anlegen; KI-Daten werden an Blablador übertragen. Telemetrie wird soweit über Konfiguration möglich deaktiviert. Keine Garantie für Datenschutz, DSGVO-Konformität, Faktenfreigabe, Prompt-Injection-Schutz oder fachliche Qualität. Nur fiktive Daten verwenden. Vor echtem Einsatz menschliche Fachprüfung und Datenschutzprüfung erforderlich.
- Die Python-Syntax und lokalen Engine-Tests wurden geprüft. CrewAI/Streamlit waren in der Erstellungsumgebung nicht installiert; ein echter LLM-Aufruf, UI-Integration und Modellkompatibilität konnten nicht getestet werden. `check_api.py` dient als erster Live-Test. Bei API-Fehlern prüfen: Token, Endpoint, Modell und Paketversionen. Die Versionen sind als kompatible Zielbereiche spezifiziert, nicht als live getesteter Lockfile.
- Offizielle Dokumentation: https://docs.crewai.com/ ; https://docs.streamlit.io/ ; https://sdlaml.pages.jsc.fz-juelich.de/ai/guides/blablador_api_access/

## 6. Verwendete Pakete/Bibliotheken:
Python 3.13.0
CrewAI 1.15.48
Streamlit 1.68.0
Pydantic 2.12.5
python-dotenv 1.2.4