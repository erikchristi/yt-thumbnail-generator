# SETUP – Einrichtung mit Claude Code

> **So startest du:** Öffne diesen Ordner mit **Claude Code** und sag einfach:
> **„führe SETUP aus"**.
> Claude arbeitet dann die Schritte unten mit dir durch – venv, Installation,
> API-Key, Brand-Guidelines und ein erster Testlauf.

Du kannst die Schritte natürlich auch von Hand machen (siehe `README.md`).

---

## Anweisungen für Claude (Schritt für Schritt abarbeiten)

**Ziel:** Den frisch geklonten Ordner startklar machen und ein erstes Test-Thumbnail
erzeugen. Arbeite die Schritte der Reihe nach ab, zeige dem User jeweils das Ergebnis
und frag nach, wenn etwas fehlschlägt. **Den API-Key niemals in Logs, Commits oder
Ausgaben schreiben.**

### 1. Python prüfen
- `python --version` ausführen. Erwartet wird **Python ≥ 3.10**.
- Fehlt Python oder ist es zu alt: dem User sagen, dass er Python von
  <https://www.python.org/downloads/> installieren soll, dann hier weitermachen.

### 2. Virtuelle Umgebung anlegen + aktivieren
- Falls noch kein `.venv/` existiert: `python -m venv .venv`
- Aktivieren:
  - **Windows / PowerShell:** `.\.venv\Scripts\Activate.ps1`
  - **macOS / Linux / bash:** `source .venv/bin/activate`

### 3. Abhängigkeiten installieren
- `pip install -r requirements.txt`
  (installiert `openai`, `python-dotenv`, `pillow`).

### 4. API-Key hinterlegen
- Prüfen, ob bereits eine `.env` existiert. **Falls nicht:** aus der Vorlage anlegen
  (`copy .env.example .env` bzw. `cp .env.example .env`).
- Den User nach seinem **OpenAI API-Key** fragen (beginnt mit `sk-...`) und ihn als
  `OPENAI_API_KEY=...` in die `.env` eintragen.
- **Wichtig:** Den Key-Wert nicht ausgeben, nicht loggen, nicht committen. `.env` ist
  bereits in `.gitignore`.
- Hinweis an den User: Einen Key gibt es unter
  <https://platform.openai.com/api-keys>; die Bilderzeugung kostet pro Bild.

### 5. Brand-Guidelines abfragen
- Datei `prompts/brand.md` öffnen. Sie definiert den Marken-Look, der vor jedes Topic
  gehängt wird. Die mitgelieferte Version enthält **Beispiel-Werte** – frag den User nach
  **seiner eigenen Marke** und **ersetze** die Beispiele damit:
  - **Markenfarben:** Hook-/Highlight-Farbe (z.B. ein kräftiger Akzent), Hintergrund-/
    Grundfarben, Textfarbe.
  - **Hintergrund-Look:** wie soll der Hintergrund aussehen (z.B. schlicht dunkel, Verlauf,
    Textur, Farbfläche)? Bewusst offen – das ist Geschmackssache pro Kanal.
  - **Schrift-Gefühl:** z.B. bold/condensed, rund, technisch, seriös.
  - **Tonalität & Zielgruppe:** z.B. seriös vs. hype; an wen richtet sich der Kanal.
  - **No-Gos:** Dinge, die nie im Thumbnail auftauchen sollen.
- **Optional – adaptiver Look mit/ohne Foto:** `prompts/brand.md` kann zwei markierte
  Absätze enthalten (`## WITH_PERSON` / `## WITHOUT_PERSON`). Wenn ein Foto genutzt wird,
  greift der erste, sonst der zweite – praktisch, um z.B. den Hintergrund je nach Foto
  unterschiedlich zu gestalten. Ohne diese Marker gilt der ganze Text immer.
- Antworten in `prompts/brand.md` eintragen. Will der User nichts ändern, bleibt die
  mitgelieferte Version stehen.

### 6. Eigene Bilder hinterlegen (optional)
- Foto(s) von sich → `02_vorlagen/ich/` (Gesicht wird bewahrt).
- Style-Template → `02_vorlagen/stil/` (nur der Look wird übernommen).
- Logos/Icons, die originalgetreu erscheinen sollen → `02_vorlagen/assets/`
  (per `--assets` aktivieren).
- Für den allerersten Test ist das **nicht** nötig (Schritt 7 nutzt `--no-me`).

### 7. Testlauf
- `python thumbnail.py "Mein erstes Thumbnail" --no-me`
- Das Ergebnis landet in `01_fertig/` als PNG. Dem User den Dateipfad nennen und das
  Bild zeigen.
- Schlägt der API-Aufruf fehl, die Fehlermeldung mit dem User durchgehen (häufig:
  Key fehlt/ungültig, oder `gpt-image-2` im Account nicht freigeschaltet → dann
  `--model gpt-image-1` testen).

### 8. Fertig
- Kurz zusammenfassen, dass alles läuft. Für den Alltag auf **`THUMBNAIL.md`** verweisen:
  dort kann der User einfach „mach mir ein Thumbnail zu *<Thema>*" sagen und wird durch die
  richtigen Rückfragen geführt.
- Für alle Flags (`--scene`, `--note`, `--assets`, `--n`, `--size`, …) und das Anpassen der
  `prompts/`-Dateien auf `README.md` verweisen.
