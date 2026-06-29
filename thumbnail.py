#!/usr/bin/env python3
"""YouTube Thumbnail Generator.

Erzeugt YouTube-Thumbnails ueber das OpenAI-Bildmodell (gpt-image-2).

Ablauf (siehe Flow-Diagramm):
    CLI topic + flags
        -> .env laden (OPENAI_API_KEY)
        -> Referenzbilder vorhanden? (02_vorlagen/ich + 02_vorlagen/stil)
             Ja  -> images.edit  (Foto von dir + Stilvorlage + Style-Preamble + Master)
             Nein-> images.generate
        -> PNG-Bytes
        -> Cover-Crop auf 16:9
        -> speichern als 01_fertig/YYYYMMDD-HHMMSS-<slug>-N.png

Beispiele:
    python thumbnail.py "Claude Code kostenlos nutzen"
    python thumbnail.py "n8n Automatisierung" --n 3 --size 1920x1080
    python thumbnail.py "MCP Server bauen" --me 02_vorlagen/ich --style 02_vorlagen/stil
"""

from __future__ import annotations

import argparse
import base64
import io
import re
import sys
from datetime import datetime
from pathlib import Path

# gpt-image-2 akzeptiert beliebige Groessen, die diese Constraints erfuellen:
#   - laengste Kante <= 3840 px
#   - beide Kanten Vielfache von 16
#   - Seitenverhaeltnis hoechstens 3:1
#   - Gesamtpixel zwischen 655_360 und 8_294_400
# 2048x1152 (16:9, dein Diagramm-Wunsch) ist nativ moeglich -> kein Crop noetig.
GEN_MAX_EDGE = 3840
GEN_MIN_PIXELS = 655_360
GEN_MAX_PIXELS = 8_294_400

REFERENCE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}

SCRIPT_DIR = Path(__file__).resolve().parent
PROMPTS_DIR = SCRIPT_DIR / "prompts"


# --------------------------------------------------------------------------- #
# Helfer
# --------------------------------------------------------------------------- #
def slugify(topic: str) -> str:
    """Topic -> dateinamen-tauglicher Slug (lowercase, Sonderzeichen -> '-')."""
    slug = topic.strip().lower()
    # Deutsche Umlaute transliterieren, damit der Dateiname sauber bleibt.
    for src, dst in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss")):
        slug = slug.replace(src, dst)
    slug = re.sub(r"[^a-z0-9]+", "-", slug)
    slug = slug.strip("-")
    return slug or "thumbnail"


def read_prompt_file(name: str) -> str:
    """Liest eine Prompt-Datei aus prompts/; leerer String, falls nicht vorhanden."""
    path = PROMPTS_DIR / name
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8").strip()


def _range_label(start: int, count: int) -> str:
    """'1', oder '1–3' fuer eine zusammenhaengende Bildnummern-Spanne."""
    end = start + count - 1
    return f"{start}" if count == 1 else f"{start}–{end}"


def build_reference_block(me_count: int, style_count: int, asset_count: int = 0) -> str:
    """Erklaert dem Modell, welche der uebergebenen Referenzbilder 'ich', 'Stil' bzw. 'Asset' sind.

    Die Bilder werden in fester Reihenfolge gesendet: zuerst die 'ich'-Bilder, dann die
    'stil'-Bilder, dann die 'assets'-Bilder. Der Block sagt dem Modell, dass Identitaet aus
    den ersten bewahrt, nur der Look aus den mittleren uebernommen und die letzten
    (Logos/Icons) originalgetreu platziert werden sollen.
    """
    if me_count == 0 and style_count == 0 and asset_count == 0:
        return ""

    lines = ["## REFERENCE IMAGES — how to use them"]
    if me_count:
        nums = _range_label(1, me_count)
        lines.append(
            f"* Reference image(s) {nums} show the REAL PERSON for this thumbnail. "
            "Keep this person's face, likeness and identity faithful and recognizable — "
            "do NOT replace, age, beautify or restyle the face. Feature this person as the subject."
        )
    if style_count:
        nums = _range_label(me_count + 1, style_count)
        lines.append(
            f"* Reference image(s) {nums} are STYLE TEMPLATES only. Borrow their visual style "
            "(layout, composition, color grading, lighting, typography treatment, overall look) — "
            "but do NOT copy their people, faces, objects, logos or text content."
        )
    if asset_count:
        nums = _range_label(me_count + style_count + 1, asset_count)
        lines.append(
            f"* Reference image(s) {nums} are EXACT ASSETS (logos / icons / brand marks). "
            "Place them faithfully into the composition — keep their exact shape, proportions "
            "and colors; do NOT redraw, recolor, restyle or add text to them."
        )
    return "\n".join(lines)


def select_person_variant(filename: str, has_me: bool) -> str:
    """Prompt-Datei laden und den zur Foto-Situation passenden Absatz auswaehlen.

    Die Datei kann einen gemeinsamen Kopf und zwei markierte Absaetze enthalten
    ('## WITH_PERSON' / '## WITHOUT_PERSON'). Je nach has_me wird nur einer davon
    angehaengt, der jeweils andere weggelassen. Fehlen die Marker, wird der komplette
    Text unveraendert verwendet (abwaertskompatibel).
    """
    text = read_prompt_file(filename)
    if not text:
        return ""

    marker = "## WITH_PERSON"
    other = "## WITHOUT_PERSON"
    if marker not in text or other not in text:
        # Keine Marker -> kompletten Text unveraendert verwenden.
        return text

    head, rest = text.split(marker, 1)
    with_part, without_part = rest.split(other, 1)
    chosen = with_part if has_me else without_part
    return f"{head.strip()}\n\n{chosen.strip()}"


def build_scene_block(has_me: bool) -> str:
    """Scene-Block (prompts/scene_block.md) je nach Foto-Situation auswaehlen."""
    return select_person_variant("scene_block.md", has_me)


def build_brand_block(has_me: bool) -> str:
    """Brand-Block je nach Foto-Situation auswaehlen.

    Bevorzugt die persoenliche `prompts/brand.md`; fehlt sie (frischer Clone, da privat
    gehalten), wird `prompts/brand.example.md` als Fallback genutzt, damit das Tool
    out-of-the-box laeuft. Mit Foto: dezenter Marken-Hintergrund; ohne Foto: kraeftiger
    Look. Ohne WITH_PERSON/WITHOUT_PERSON-Marker wird der ganze Text verwendet.
    """
    name = "brand.md" if (PROMPTS_DIR / "brand.md").exists() else "brand.example.md"
    return select_person_variant(name, has_me)


def build_note_block(note: str) -> str:
    """Freie Regie-Anweisung (Pose, Geste, Blick, Hintergrund) als eigener Prompt-Block.

    Bewusst getrennt von der Headline-Logik: Diese Anweisung steuert nur die Bildgestaltung
    und darf NICHT als Thumbnail-Text gerendert werden.
    """
    note = note.strip()
    if not note:
        return ""
    return (
        "## DIRECTION — extra art direction\n"
        f"* Apply this instruction to the scene: {note}\n"
        "* This is a direction for posing/gesture/composition only — "
        "do NOT render it as visible text on the thumbnail."
    )


def build_prompt(
    topic: str,
    use_master: bool,
    me_count: int = 0,
    style_count: int = 0,
    asset_count: int = 0,
    scene: bool = False,
    note: str = "",
) -> str:
    """Style-Preamble + Brand + (optional) Masterprompt + Referenz-Block + Scene + Note + Topic zusammenbauen."""
    parts = [read_prompt_file("style_preamble.md")]
    # Brand-Guidelines direkt nach dem Style-Block; adaptiv je nach Foto-Situation.
    # Leere/fehlende Datei -> no-op (select_person_variant liefert "").
    parts.append(build_brand_block(has_me=me_count > 0))
    if use_master:
        parts.append(read_prompt_file("master_prompt.md"))
    ref_block = build_reference_block(me_count, style_count, asset_count)
    if ref_block:
        parts.append(ref_block)
    if scene:
        scene_block = build_scene_block(has_me=me_count > 0)
        if scene_block:
            parts.append(scene_block)
    note_block = build_note_block(note)
    if note_block:
        parts.append(note_block)
    parts.append(f"<TOPIC>: {topic.strip()}")
    return "\n\n".join(p for p in parts if p)


def load_reference_images(path: Path) -> list[Path]:
    """Unterstuetzte Bilddateien aus einem Ordner ODER eine einzelne Bilddatei sammeln.

    Akzeptiert sowohl einen Ordner (alle enthaltenen Bilder, sortiert) als auch einen
    direkten Pfad zu einer einzelnen Bilddatei.
    """
    if not path.exists():
        return []
    if path.is_file():
        return [path] if path.suffix.lower() in REFERENCE_EXTS else []
    return [
        p
        for p in sorted(path.iterdir())
        if p.is_file() and p.suffix.lower() in REFERENCE_EXTS
    ]


def parse_size(value: str) -> tuple[int, int]:
    """'1280x720' -> (1280, 720)."""
    match = re.fullmatch(r"\s*(\d+)\s*[xX]\s*(\d+)\s*", value)
    if not match:
        raise argparse.ArgumentTypeError(
            f"Ungueltiges Format '{value}'. Erwartet WxH, z.B. 1280x720."
        )
    return int(match.group(1)), int(match.group(2))


def is_natively_generatable(size: tuple[int, int]) -> bool:
    """True, wenn gpt-image-2 diese Groesse direkt erzeugen kann (siehe Constraints oben)."""
    w, h = size
    if w % 16 or h % 16:
        return False
    if max(w, h) > GEN_MAX_EDGE:
        return False
    if max(w, h) / min(w, h) > 3:
        return False
    pixels = w * h
    return GEN_MIN_PIXELS <= pixels <= GEN_MAX_PIXELS


def to_16x9(png_bytes: bytes, size: tuple[int, int]) -> bytes:
    """Cover-Crop (zentriert) + Resize auf das Zielformat, Ausgabe als PNG."""
    from PIL import Image

    target_w, target_h = size
    img = Image.open(io.BytesIO(png_bytes)).convert("RGB")
    src_w, src_h = img.size

    target_ratio = target_w / target_h
    src_ratio = src_w / src_h

    # Zentriertes Cover-Crop: das Bild fuellt das Ziel, Ueberstand wird beschnitten.
    if src_ratio > target_ratio:
        # Quelle zu breit -> Breite beschneiden.
        new_w = int(round(src_h * target_ratio))
        left = (src_w - new_w) // 2
        img = img.crop((left, 0, left + new_w, src_h))
    elif src_ratio < target_ratio:
        # Quelle zu hoch -> Hoehe beschneiden.
        new_h = int(round(src_w / target_ratio))
        top = (src_h - new_h) // 2
        img = img.crop((0, top, src_w, top + new_h))

    img = img.resize((target_w, target_h), Image.LANCZOS)
    out = io.BytesIO()
    img.save(out, format="PNG")
    return out.getvalue()


def save_png(data: bytes, output_dir: Path, slug: str, index: int, stamp: str) -> Path:
    """PNG nach output_dir/YYYYMMDD-HHMMSS-<slug>-N.png schreiben."""
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / f"{stamp}-{slug}-{index}.png"
    path.write_bytes(data)
    return path


def extract_png_bytes(item) -> bytes:
    """PNG-Bytes aus einem Response-Datenobjekt holen (b64_json bevorzugt)."""
    b64 = getattr(item, "b64_json", None)
    if b64:
        return base64.b64decode(b64)
    url = getattr(item, "url", None)
    if url:
        raise RuntimeError(
            "API lieferte eine URL statt base64. gpt-image gibt normalerweise b64_json zurueck."
        )
    raise RuntimeError("Antwort enthielt keine Bilddaten (weder b64_json noch url).")


# --------------------------------------------------------------------------- #
# Hauptlogik
# --------------------------------------------------------------------------- #
def generate(args: argparse.Namespace) -> int:
    from dotenv import load_dotenv

    # .env aus dem Skriptverzeichnis laden -> OPENAI_API_KEY.
    load_dotenv(SCRIPT_DIR / ".env")
    load_dotenv()  # zusaetzlich Standard-Suche (cwd), schadet nicht.

    import os

    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        print(
            "FEHLER: OPENAI_API_KEY nicht gefunden.\n"
            f"Lege eine .env neben {SCRIPT_DIR / 'thumbnail.py'} an "
            "(siehe .env.example) und trage deinen Key ein.",
            file=sys.stderr,
        )
        return 1

    try:
        from openai import OpenAI
    except ImportError:
        print(
            "FEHLER: Paket 'openai' fehlt. Installiere mit:\n"
            "    pip install -r requirements.txt",
            file=sys.stderr,
        )
        return 1

    client = OpenAI(api_key=api_key)

    def resolve(p: str) -> Path:
        return (SCRIPT_DIR / p) if not Path(p).is_absolute() else Path(p)

    me_dir = resolve(args.me)
    style_dir = resolve(args.style)
    # --assets ist optional: nur aufloesen, wenn gesetzt (sonst args.assets == None).
    asset_dir = resolve(args.assets) if args.assets else None
    output_dir = resolve(args.output)

    # --no-me ignoriert die eigenen Fotos komplett (kein Identitaets-Anchor).
    me_files = [] if args.no_me else load_reference_images(me_dir)
    style_files = load_reference_images(style_dir)
    # Assets (Logos/Icons) nur laden, wenn --assets gesetzt ist.
    asset_files = load_reference_images(asset_dir) if asset_dir else []
    # Reihenfolge ist wichtig: erst 'ich', dann 'stil', dann 'assets' (passend zum Referenz-Block).
    ref_files = me_files + style_files + asset_files

    prompt = build_prompt(
        args.topic,
        use_master=not args.no_master,
        me_count=len(me_files),
        style_count=len(style_files),
        asset_count=len(asset_files),
        scene=args.scene,
        note=args.note or "",
    )

    if args.scene:
        print("Scene-Mode aktiv: leite passende Elemente aus dem Topic ab.")
    if args.note:
        print(f"Regie-Anweisung: {args.note}")

    if ref_files:
        asset_info = f", {len(asset_files)} Asset(s) aus '{asset_dir}'" if asset_dir else ""
        print(
            f"images.edit ({args.model}): "
            f"{len(me_files)} Foto(s) von dir aus '{me_dir}', "
            f"{len(style_files)} Stilvorlage(n) aus '{style_dir}'{asset_info}."
        )
    else:
        print(
            f"Keine Referenzbilder in '{me_dir}' oder '{style_dir}' "
            f"-> images.generate ({args.model})."
        )

    # Groesse bestimmen: kann gpt-image-2 das Zielformat direkt erzeugen?
    target_size = args.size
    if is_natively_generatable(target_size):
        gen_size = f"{target_size[0]}x{target_size[1]}"
        needs_crop = False
    else:
        # Fallback: in 2048x1152 (natives 16:9) generieren, dann auf Zielformat croppen.
        gen_size = "2048x1152"
        needs_crop = True
        print(
            f"Hinweis: {target_size[0]}x{target_size[1]} ist nicht nativ generierbar "
            f"-> generiere {gen_size} und croppe auf Zielformat."
        )

    # --- API-Aufruf ---
    try:
        if ref_files:
            open_files = [open(p, "rb") for p in ref_files]
            try:
                resp = client.images.edit(
                    model=args.model,
                    image=open_files,
                    prompt=prompt,
                    size=gen_size,
                    n=args.n,
                )
            finally:
                for fh in open_files:
                    fh.close()
        else:
            resp = client.images.generate(
                model=args.model,
                prompt=prompt,
                size=gen_size,
                n=args.n,
            )
    except Exception as exc:  # noqa: BLE001 - bewusst breit, um klare Hinweise zu geben.
        msg = str(exc)
        hint = ""
        if "model" in msg.lower() and ("not" in msg.lower() or "exist" in msg.lower() or "found" in msg.lower()):
            hint = (
                "\nHinweis: Pruefe den Modellnamen via --model "
                "(z.B. 'gpt-image-1', falls 'gpt-image-2' in deinem Account nicht freigeschaltet ist)."
            )
        print(f"FEHLER beim API-Aufruf: {msg}{hint}", file=sys.stderr)
        return 1

    # --- Verarbeiten & speichern ---
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    slug = slugify(args.topic)

    saved: list[Path] = []
    for i, item in enumerate(resp.data, start=1):
        try:
            raw = extract_png_bytes(item)
            # Nur nachbearbeiten, wenn das Zielformat nicht nativ erzeugt wurde.
            final = to_16x9(raw, target_size) if needs_crop else raw
            path = save_png(final, output_dir, slug, i, stamp)
            saved.append(path)
        except Exception as exc:  # noqa: BLE001
            print(f"FEHLER bei Bild {i}: {exc}", file=sys.stderr)

    if not saved:
        print("Kein Bild gespeichert.", file=sys.stderr)
        return 1

    print(f"\n{len(saved)} Thumbnail(s) gespeichert ({target_size[0]}x{target_size[1]}):")
    for path in saved:
        print(f"  {path}")
    return 0


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Erzeugt YouTube-Thumbnails ueber OpenAI gpt-image.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("topic", help='Das Topic, z.B. "Claude Code kostenlos nutzen".')
    parser.add_argument(
        "--me",
        default="02_vorlagen/ich",
        help="Ordner mit Foto(s) von dir (default: 02_vorlagen/ich). Gesicht wird bewahrt.",
    )
    parser.add_argument(
        "--no-me",
        action="store_true",
        help="Eigene Fotos ignorieren (kein Identitaets-Anchor) -> reiner generate-Pfad.",
    )
    parser.add_argument(
        "--style",
        default="02_vorlagen/stil",
        help="Ordner mit Stilvorlage(n)/Template(s) (default: 02_vorlagen/stil). Nur Look wird uebernommen.",
    )
    parser.add_argument(
        "--assets",
        nargs="?",
        const="02_vorlagen/assets",
        default=None,
        help="Logos/Icons aus Ordner originalgetreu einbauen (Flag ohne Wert -> 02_vorlagen/assets).",
    )
    parser.add_argument(
        "--output",
        default="01_fertig",
        help="Zielordner fuer fertige Thumbnails (default: 01_fertig).",
    )
    parser.add_argument("--n", type=int, default=1, help="Anzahl Varianten (default: 1).")
    parser.add_argument(
        "--size",
        type=parse_size,
        default="2048x1152",
        help="Zielformat WxH (default: 2048x1152, natives 16:9). Auch z.B. 3840x2160.",
    )
    parser.add_argument(
        "--model",
        default="gpt-image-2",
        help="OpenAI-Bildmodell (default: gpt-image-2).",
    )
    parser.add_argument(
        "--no-master",
        action="store_true",
        help="Masterprompt weglassen (nur Style-Block + Topic).",
    )
    parser.add_argument(
        "--scene",
        action="store_true",
        help="Leitet aus dem Topic automatisch passende visuelle Elemente ab "
        "(Icons/Charaktere/Objekte), z.B. mehrere Agenten bei 'Claude Code Agents'.",
    )
    parser.add_argument(
        "--note",
        default="",
        help='Freie Regie-Anweisung (Pose/Geste/Blick/Hintergrund), z.B. '
        '"ich zeige mit dem Zeigefinger auf die Agenten". Wird NICHT als Text gerendert.',
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    if isinstance(args.size, str):  # default kommt als String an
        args.size = parse_size(args.size)
    if args.n < 1:
        parser.error("--n muss >= 1 sein.")
    return generate(args)


if __name__ == "__main__":
    raise SystemExit(main())
