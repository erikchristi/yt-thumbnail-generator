# THUMBNAIL – Thumbnail erstellen mit Claude Code

> **So nutzt du es:** Öffne diesen Ordner mit **Claude Code** und sag z.B.:
> **„mach mir ein Thumbnail zu *<dein Thema>*"**.
> Claude stellt dir ein paar kurze Rückfragen, baut daraus den passenden
> `thumbnail.py`-Befehl und zeigt dir das Ergebnis.

Du kannst `thumbnail.py` auch direkt von Hand aufrufen (siehe `README.md`).

---

## Anweisungen für Claude (Frage-Workflow vor jeder Generierung)

**Ziel:** Aus einem Thema das *richtige* Thumbnail erzeugen – nicht raten. Stelle die
Rückfragen unten **bevor** du generierst, wähle daraus die passenden Flags, baue den Befehl,
führe ihn aus und zeige dem Ergebnisbild. Halte die Rückfragen knapp; wenn der User schon
etwas vorgegeben hat (z.B. „ohne mich"), frag es nicht nochmal.

### Schritt 1 — Thema klären
- Wie lautet das **Thema/Topic**? (wird zur Headline minimiert, 2–4 Wörter)
- Gibt es eine **gewünschte Headline** oder soll das Tool sie aus dem Topic ableiten?

### Schritt 2 — Die entscheidenden Rückfragen
Frage gezielt nach den Punkten, die das Bild am stärksten verändern:

1. **Erscheinst du selbst im Bild?**
   - Ja → dein Foto wird genutzt (Standard, aus `02_vorlagen/ich/`). Bei mehreren Fotos
     wähle gezielt eines per `--me <pfad>`.
   - Nein → Flag **`--no-me`** (reiner Generate-/Element-Look).

2. **Sollen passende Elemente aus dem Thema abgeleitet werden?**
   (z.B. mehrere unterschiedliche Charaktere, Icons, Objekte)
   - Ja → Flag **`--scene`**.
   - Nein → nur Foto + Headline.

3. **Gibt es ein Element, das *exakt so* aussehen muss** (Logo, Maskottchen, bestehende
   Figur)?
   - Ja → der User legt das Bild in `02_vorlagen/assets/` und du nutzt **`--assets`**
     (originalgetreue Platzierung).
   - Nein/frei interpretiert → beschreibe es stattdessen in **`--note`** (das Modell erfindet
     es). **Wichtig:** Das Tool kann nicht selbst im Web suchen – ohne lokale Datei wird ein
     Element immer frei interpretiert.

4. **Konkrete Texte/Namen auf kleinen Elementen?**
   (z.B. Namen unter Agenten, Beschriftung im Fenster)
   - Ja → nenne sie **wörtlich in `--note`** (z.B. `…Icons mit den Namen "Atlas", "Nova"…`).
     Halte sie **kurz und wenige** – Bildmodelle verschreiben sich bei viel Kleintext.
   - Nein → das Modell wählt selbst (oder lässt Text weg).

5. **Besondere Komposition?**
   - Pose/Geste/Blick, Vorder-/Hintergrund-Aufteilung, **VS-/Split-Screen**-Layout,
     „Fenster im Hintergrund, ich davor" → alles in **`--note`** als freie Regie-Anweisung.
     `--note` wird **nie als sichtbarer Text** gerendert.

6. **Mehrere Varianten?**
   - Ja → **`--n <zahl>`** (z.B. `--n 3`), um Auswahl zu haben.

### Schritt 3 — Befehl bauen & ausführen
Setze die Antworten in einen Aufruf um, z.B.:

```powershell
# Mit Foto + abgeleitete Elemente + Regie + 3 Varianten
python thumbnail.py "<Topic>" --scene --note "<Regie/Anordnung/Namen>" --n 3

# Ohne Foto, Element exakt aus 02_vorlagen/assets/
python thumbnail.py "<Topic>" --no-me --assets --note "<Layout>"
```

Erkläre dem User kurz, welche Flags du warum gewählt hast, führe den Befehl aus und **zeige
das erzeugte Bild** aus `01_fertig/`.

### Schritt 4 — Feinschliff
- Passt etwas nicht (Farbe, Anordnung, Text), justiere die **`--note`** oder die
  Marken-Datei `prompts/brand.md` und generiere erneut. Kein Code nötig.
- Für einen dauerhaft anderen Look: `prompts/brand.md` (Marke) oder `prompts/scene_block.md`
  (Element-Regeln) anpassen.

---

## Beispiel-Dialoge

**„Mach mir ein Thumbnail: Claude Agent Swarm"**
→ Rückfragen: ohne dich? (ja) · Elemente ableiten? (ja, `--scene`) · konkrete Namen? (ja:
Atlas, Nova, Echo, Juno) · besonderes Element? (CMD-Fenster).
→ `python thumbnail.py "Claude Agents" --no-me --scene --note "Schwarm vieler kleiner,
unterschiedlicher Claude-Agenten, jeder mit Namen darunter (Atlas, Nova, Echo, Juno); zentrales
geöffnetes CMD-/Terminal-Fenster"`

**„Thumbnail: Hermes Agent ist WILD, ich vorne, Agent im Hintergrund-Fenster"**
→ Rückfragen: mit dir? (ja) · Hermes exakt aus Bild oder frei? (frei interpretiert) · welcher
Hermes? (KI-Tool-Look, kein Gott).
→ `python thumbnail.py "Hermes Agent ist WILD" --note "futuristischer KI-Agent 'Hermes' als
große Figur im Hintergrund-Fenster (Tech/AI-Look); ich groß im Vordergrund"`
