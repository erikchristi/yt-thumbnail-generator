# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Was das ist

CLI-Tool (`thumbnail.py`), das YouTube-Thumbnails über OpenAI `gpt-image-2` erzeugt.
Ein Aufruf = ein Bild (nicht-interaktiv). Die gesamte Bildsteuerung passiert über einen
zusammengesetzten Prompt + optionale Referenzbilder.

## Befehle

```powershell
# Setup (einmalig)
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env   # dann OPENAI_API_KEY eintragen

# Thumbnail erzeugen (Beispiele)
python thumbnail.py "Topic"                      # Foto (falls vorhanden) + Headline
python thumbnail.py "Topic" --no-me              # ohne Foto, reiner generate-Pfad
python thumbnail.py "Topic" --scene              # Elemente aus dem Topic ableiten
python thumbnail.py "Topic" --assets             # Logos/Icons aus 02_vorlagen/assets originalgetreu
python thumbnail.py "Topic" --note "Regie..."    # freie Komposition/Pose (nie als Text gerendert)
python thumbnail.py --help

# Unit-Tests (es gibt KEIN Test-Framework; Tests sind eigenständige assert-Skripte)
python pfad/zu/test_xyz.py    # importiert thumbnail als Modul, prüft die build_*-Helfer
```

`--size` ist standardmäßig `2048x1152` (nativ erzeugbar). Nicht-native Größen (z.B.
`1920x1080`, `1080` ist kein Vielfaches von 16) werden in `2048x1152` generiert und per
Pillow-Cover-Crop (`to_16x9`) auf das Zielformat gebracht — siehe `is_natively_generatable`.

## Architektur

**Kern-Idee:** Die Bildqualität steckt im Prompt, nicht im Code. `build_prompt()` setzt den
finalen Prompt aus mehreren editierbaren `prompts/*.md`-Dateien zusammen, in dieser Reihenfolge:

```
style_preamble.md  (generischer Look: 16:9, Lesbarkeit, Premium)
+ brand.md         (Marke: Farben/Hintergrund/Typo — adaptiv, s.u.)
+ master_prompt.md (Headline-Minimierung, 2–4 Wörter, Hierarchie)
+ Referenz-Block   (erklärt dem Modell die Rolle der mitgesendeten Bilder)
+ Scene-Block      (nur bei --scene)
+ Note-Block       (nur bei --note)
+ <TOPIC>: ...
```

**Drei Referenz-Bildtypen** (Ordner unter `02_vorlagen/`), in fester Sende-Reihenfolge
**ich → stil → assets**. `build_reference_block(me, style, asset)` nummeriert sie passend
durch und sagt dem Modell pro Gruppe, was zu tun ist (Gesicht bewahren / nur Look übernehmen /
originalgetreu platzieren). Liegt mindestens ein Referenzbild vor → `images.edit`, sonst
`images.generate`.

**Adaptives Marker-Muster:** `brand.md` und `scene_block.md` können je einen gemeinsamen Kopf
plus zwei Absätze `## WITH_PERSON` / `## WITHOUT_PERSON` enthalten. `select_person_variant()`
wählt anhand `has_me` (= `me_count > 0`) den passenden Absatz; fehlen die Marker, wird der
ganze Text genutzt (abwärtskompatibel). `build_brand_block` und `build_scene_block` sind dünne
Wrapper darüber — wenn du ein weiteres foto-abhängiges Prompt-Stück brauchst, denselben Helfer
wiederverwenden, kein neues Splitting bauen.

**Konvention:** Neue Funktionalität wird als opt-in-Flag + Text in einer `prompts/*.md`-Datei
umgesetzt, nicht hart im Code. So bleibt der Look ohne Code-Änderung tunebar.

## Wichtige Konventionen

- **`prompts/brand.md` ist persönlich/markenspezifisch** — wer dieses Tool nutzt, trägt seine
  eigene Marke ein. Generische Doku-Dateien (`README.md`, `SETUP.md`, `style_preamble.md`)
  müssen **markenneutral** bleiben (keine festen Markenfarben/-Hintergründe darin).
- **`02_vorlagen/{ich,stil,assets}/*` und `.env` sind privat** (per `.gitignore`); ebenso der
  lokale `brand-guidelines/`-Ordner (privates Kit). Vor jedem `git add`/Push prüfen, dass
  `git ls-files` keine privaten Bilder/Secrets enthält.
- **`SETUP.md` und `THUMBNAIL.md` sind Claude-Skills**, keine reinen Doku-Dateien: Sie
  enthalten Schritt-für-Schritt-Anweisungen, die Claude bei „führe SETUP aus" bzw. „mach mir
  ein Thumbnail" abarbeitet (Setup interaktiv durchführen; vor der Generierung die richtigen
  Rückfragen stellen und daraus den `thumbnail.py`-Befehl bauen).
- **Modell-Override:** `--model gpt-image-1`, falls `gpt-image-2` im Account nicht
  freigeschaltet ist.
