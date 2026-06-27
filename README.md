# YouTube Thumbnail System

CLI-Tool, das YouTube-Thumbnails über das OpenAI-Bildmodell (`gpt-image-2`) erzeugt.
Es setzt einen festen **visuellen Style-Block** + deine **Brand-Guidelines** + deinen
erprobten **Masterprompt** (Headline-Minimierung & Hierarchie) vor jedes Topic und folgt
diesem Ablauf:

```
CLI topic + flags
   -> .env laden (OPENAI_API_KEY)
   -> Referenzbilder vorhanden?  (02_vorlagen/ich + /stil + /assets via --assets)
        Ja   -> images.edit   (dein Foto + Stilvorlage + Assets + Style + Brand + Master)
        Nein -> images.generate
   -> PNG-Bytes (nativ 2048x1152; Cover-Crop nur als Fallback)
   -> 01_fertig/YYYYMMDD-HHMMSS-<slug>-N.png
```

## Referenzbilder: du + Stilvorlage + Assets

Du kannst drei verschiedene Arten von Referenzbildern kombinieren:

- **`02_vorlagen/ich/`**: ein oder mehrere **Fotos von dir**. Deine Identität/dein Gesicht
  wird treu bewahrt; du erscheinst als Subjekt im Thumbnail.
- **`02_vorlagen/stil/`**: ein oder mehrere **Template-/Stilvorlagen**. Davon wird **nur der
  Look** übernommen (Layout, Farben, Beleuchtung, Typo-Stil), aber keine Personen, Logos oder Texte.
- **`02_vorlagen/assets/`**: **Logos, Icons, Maskottchen**, die **originalgetreu** ins
  Thumbnail sollen (Form/Farbe bleiben erhalten). Wird nur mit dem Flag `--assets` genutzt.

Lege einfach die Bilder in die jeweiligen Ordner. Sobald Fotos (`ich`), Stilvorlagen (`stil`)
oder (bei gesetztem `--assets`) Assets vorhanden sind, läuft der `images.edit`-Pfad.
Ist nichts davon vorhanden, wird ohne Referenz generiert.

## Setup

**Schnellster Weg, mit Claude Code:** Öffne diesen Ordner mit Claude Code und sag
**„führe SETUP aus"**. Claude richtet venv, Abhängigkeiten, API-Key und deine
Brand-Guidelines ein und macht einen Testlauf. Details: [`SETUP.md`](SETUP.md).

**Manuell:**

```powershell
# 1. virtuelle Umgebung anlegen + aktivieren
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Abhängigkeiten installieren
pip install -r requirements.txt

# 3. API-Key hinterlegen
copy .env.example .env
#    -> .env öffnen und OPENAI_API_KEY eintragen
```

> **Hinweis (Kosten):** Du brauchst einen eigenen **OpenAI API-Key**
> (<https://platform.openai.com/api-keys>). Jede Bilderzeugung mit `gpt-image-2` kostet,
> behalte deine OpenAI-Nutzung im Blick.

## Benutzung

**Geführt mit Claude Code:** Sag einfach **„mach mir ein Thumbnail zu *<Thema>*"**. Claude
stellt die richtigen Rückfragen (Foto ja/nein, Elemente, Logos, Namen, Layout) und baut den
passenden Befehl. Details: [`THUMBNAIL.md`](THUMBNAIL.md).

**Direkt per CLI:**

```powershell
# Einfachstes Beispiel (generate-Pfad, falls 02_vorlagen leer ist)
python thumbnail.py "Claude Code kostenlos nutzen"

# Mehrere Varianten + größeres Endformat
python thumbnail.py "n8n Automatisierung" --n 3 --size 1920x1080

# Mit deinem Foto + Stilvorlage: Bilder vorher nach 02_vorlagen/ich/ und /stil/ legen
python thumbnail.py "MCP Server bauen"

# Ohne dein Foto (reiner generate-Pfad, auch wenn Fotos im Ordner liegen)
python thumbnail.py "Claude OPUS vs GLM" --no-me

# Mit Logos/Icons aus 02_vorlagen/assets/ (originalgetreu platziert)
python thumbnail.py "MCP Server bauen" --assets

# Eigene Pfade pro Aufruf
python thumbnail.py "MCP Server bauen" --me pfad/zu/foto.jpg --style pfad/zu/templates

# Nur visueller Style-Block, ohne Masterprompt
python thumbnail.py "AI Agents bauen" --no-master

# Scene-Mode: passende Elemente automatisch aus dem Topic ableiten
python thumbnail.py "Claude Code Agents" --scene

# Regie-Anweisung (Pose/Geste/Blick), wird NICHT als Text gerendert
python thumbnail.py "Claude Code Agents" --scene --note "ich zeige mit dem Zeigefinger auf die Agenten"
```

### Flags

| Flag | Default | Beschreibung |
|------|---------|--------------|
| `topic` | (Pflicht) | Das Roh-Topic, z.B. `"Claude Code kostenlos nutzen"`. |
| `--me DIR` | `02_vorlagen/ich` | Foto(s) von dir. Gesicht wird bewahrt. Leer → kein Identitäts-Anchor. |
| `--no-me` | aus | Eigene Fotos ignorieren (kein Identitäts-Anchor) → reiner generate-Pfad. |
| `--style DIR` | `02_vorlagen/stil` | Stilvorlage(n)/Template(s). Nur der Look wird übernommen. |
| `--assets [DIR]` | aus (`02_vorlagen/assets`) | Logos/Icons originalgetreu einbauen. Flag ohne Wert nutzt den Default-Ordner. |
| `--output DIR` | `01_fertig` | Zielordner für fertige Thumbnails. |
| `--n INT` | `1` | Anzahl Varianten. |
| `--size WxH` | `2048x1152` | Zielformat (nativ z.B. `2048x1152`, `3840x2160`). |
| `--model NAME` | `gpt-image-2` | OpenAI-Bildmodell. Auf `gpt-image-1` ändern, falls nicht freigeschaltet. |
| `--no-master` | aus | Masterprompt weglassen (nur Style-Block + Topic). |
| `--scene` | aus | Leitet passende visuelle Elemente aus dem Topic ab (Icons/Charaktere/Objekte). |
| `--note "..."` | (keiner) | Freie Regie-Anweisung (Pose/Geste/Blick/Hintergrund). Wird nicht als Text gerendert. |

## Prompts anpassen

Du kannst die Texte ohne Code-Änderung tunen:

- [`prompts/brand.md`](prompts/brand.md): deine **Brand-Guidelines** (Markenfarben,
  Hintergrund-Look, Schrift-Feel, Tonalität, No-Gos). Wird vor jedes Topic gehängt für einen
  konsistenten Look. **Trag hier deine eigene Marke ein** (die mitgelieferte Version ist nur
  ein Beispiel). Optional kannst du mit den Markern `## WITH_PERSON` / `## WITHOUT_PERSON`
  einen **adaptiven Look** definieren: ein Absatz greift mit deinem Foto, der andere ohne
  (`--no-me`). Das Setup hilft dir, die Datei an deine Marke anzupassen.
- [`prompts/master_prompt.md`](prompts/master_prompt.md): deine Headline-/Hierarchie-Regeln.
- [`prompts/style_preamble.md`](prompts/style_preamble.md): allgemeiner visueller Stil
  (Komposition, Lesbarkeit, Premium-Look). Markenspezifische Farben gehören in `brand.md`.
- [`prompts/scene_block.md`](prompts/scene_block.md): Regeln für `--scene` (Topic-Verständnis,
  Element-Ableitung, Varianten bei Gruppen-Topics).

## Hinweise

- **Bildgröße:** `gpt-image-2` erzeugt das Standard-Format **`2048x1152`** (natives 16:9)
  direkt, kein Crop nötig. Auch andere native Größen sind möglich (z.B. `3840x2160`, 4K).
  Nur wenn `--size` nicht nativ erzeugbar ist (z.B. `1920x1080`, weil `1080` kein
  Vielfaches von 16 ist), generiert das Tool in `2048x1152` und macht daraus per
  zentriertem Cover-Crop das gewünschte Format.
- **Referenzbilder:** Unterstützt `.png`, `.jpg`, `.jpeg`, `.webp` aus `02_vorlagen/`.
- **Provider:** Läuft direkt gegen OpenAI (nicht OpenRouter); nur so funktioniert der
  `images.edit`-Pfad mit Referenzbildern zuverlässig.
