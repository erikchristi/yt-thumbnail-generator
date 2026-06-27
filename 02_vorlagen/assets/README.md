# 02_vorlagen/assets – Logos, Icons, Maskottchen

Optional: lege hier **Logos, Icons oder Maskottchen** ab, die **originalgetreu** ins
Thumbnail sollen (z.B. dein Kanal-Logo, ein Tool-Logo).

- Formate: `.png`, `.jpg`, `.jpeg`, `.webp` – **transparente PNGs bevorzugt**.
- Diese Assets werden so platziert, dass **Form, Proportionen und Farben erhalten** bleiben –
  sie werden nicht umgezeichnet oder umgefärbt.
- Aktivieren über das Flag **`--assets`** (Default-Ordner: dieser hier).

```powershell
python thumbnail.py "MCP Server bauen" --assets
```

> Diese Dateien werden **nicht** ins Git-Repo committet (siehe `.gitignore`).
