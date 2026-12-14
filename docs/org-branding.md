# Organization branding

Rocket Web shows the Rocket identity by default. The admin of each organization can add an optional layer (logos, name, accent color and photos) that lives only on the server and never enters the repository. This guide lists the accepted files and limits, how to enable and check them, and what to do when something is ignored.

A neutral sample ("Example Organization") is in `docs/org-branding-sample/`. Copy it as a starting point.

## What the organization can provide

Everything is optional. A missing or invalid item falls back to the Rocket default without an error on screen.

```text
org-branding/
├── logo-light.svg | .png | .webp   logo for the light theme
├── logo-dark.svg  | .png | .webp   logo for the dark theme
├── branding.json                   name, accent colors and alternative texts
└── slides/
    ├── 01-first.jpg                photos for the sign-in screen (JPEG, PNG or WebP)
    └── 02-second.webp
```

### Limits

| Kind | Names and formats | Maximum size | Dimensions |
| --- | --- | --- | --- |
| Raster logo | `logo-light` and `logo-dark` with `.png` or `.webp` | 5 MiB (5242880 bytes) | 32 to 4096 px on each side and up to 16 million pixels. Output fits 1024 × 512, with transparency |
| SVG logo | `logo-light.svg` and `logo-dark.svg` | 256 KiB (262144 bytes) | up to 5000 elements; `width`, `height` and `viewBox` up to 10000 |
| Slides (photos) | `slides/*` as `.jpg`, `.jpeg`, `.png` or `.webp` | 25 MiB (26214400 bytes) per file | up to 60 million pixels. Output fits 1920 × 1200 |
| Number of slides | | at most 10 (the rest are ignored, in alphabetical order) | |
| Manifest | `branding.json` | 64 KiB (65536 bytes) | |
| `display_name` | manifest text | 60 characters | |
| `alt` (each text) | manifest text | 200 characters | |

For each theme the first valid file in the order `.svg`, `.png`, `.webp` wins. The type is checked by content, not by extension: a `.png` that is not PNG is refused. Symbolic links and non-regular files are ignored.

### Manifest `branding.json`

```json
{
  "display_name": "Example Organization",
  "accent_light": "#F0C040",
  "accent_dark": "#1A3A6B",
  "alt": {
    "01-first.jpg": "Description of the image for screen readers"
  }
}
```

- `display_name`: name added to "Rocket" (for example `Rocket · Example Organization`). No markup (`<`, `>`, entities) or control characters.
- `accent_light` and `accent_dark`: `#rrggbb` color per theme. It replaces the Rocket accent (`--rocket-accent`) in that theme, where it is the background of text and the focus ring. It is accepted only with a contrast of at least 4.5:1 (WCAG 2.1) against the theme text color: `#1A1B1E` (light) and `#F5F1E8` (dark). A lower contrast color is dropped and the Rocket accent stays.
- `alt`: maps a file name (slide or logo) to its alternative text. Keys for missing files are ignored. A slide without text uses "Institutional image" (translated in the interface).
- Each field is validated on its own: an invalid field falls back to the default and the others still apply. Malformed JSON, an oversized file or a top level that is not an object makes the whole manifest ignored.

### SVG sanitization

The SVG is never served as received. It is parsed with `defusedxml` and rebuilt from an allowlist of elements and attributes.

- Refused entirely: malformed XML, `DOCTYPE` or entities, a root that is not `<svg>` in the SVG namespace, more than 5000 elements, dimensions above 10000, files above 256 KiB.
- Removed silently: `<script>`, `<foreignObject>`, `<image>`, `<a>`, animations, `on*` attributes, comments, processing instructions and anything outside the allowlist.
- References: `href` and `url()` only to local fragments (`#id`); `@import`, `javascript:`, `expression()` and `behavior` drop the value.
- The SVG is served with a restrictive CSP, `X-Content-Type-Options: nosniff` and `inline`.

Raster photos and logos are decoded by content, rotated by EXIF, re-encoded as WebP and stripped of metadata (location, camera, author).

## Prepare the files

1. Export logos as plain SVG (no external fonts, no embedded images). For PNG or WebP use a transparent background, at least 32 px on the short side and a ratio close to 2:1.
2. Make one version for the light theme and one for the dark theme. If only one exists, the other theme uses the Rocket logo.
3. Use photos without personal data. Name them with a numeric prefix (`01-...`, `02-...`): the order is the case-insensitive alphabetical order of the names.
4. Pick accent colors that pass the 4.5:1 contrast and check them with a contrast tool.
5. Save `branding.json` as UTF-8 and validate the JSON.

## Enable

1. Create the folder and copy the files. The default is `./org-branding` at the project root. To start from the sample: `Copy-Item -Recurse docs/org-branding-sample org-branding`.
2. Point `.env` to the folder (use your own local path):

   ```text
   ROCKET_ORG_BRANDING_DIR=./org-branding
   ```

3. Docker Compose mounts the folder read-only at `/app/org-branding` (`${ROCKET_ORG_BRANDING_DIR:-./org-branding}:/app/org-branding:ro`). Rocket Web never writes to it; the processed cache lives in the data volume.
4. Restart, because the folder is read once per process:
   - production or Compose: `docker compose up -d --force-recreate app`;
   - development: stop and run `scripts/dev.ps1` again.

Without the variable, or with a missing or empty folder, Rocket shows only its own identity.

## Check

1. Query the API (no login): `GET /api/v1/rocket/branding`. It returns `display_name`, `accent`, `logos` (`light`, `dark`) and `slides` (each with `url` and `alt`). Without the folder the fields are empty (`null` and an empty list).
2. Read the server log (`docker compose logs app` or the `scripts/dev.ps1` window) for lines starting with `org-branding:`. The line `N slide(s) available` tells how many photos were accepted.
3. Take screenshots and check:
   - [ ] sign-in in the light and dark themes, with the organization logo next to the Rocket logo;
   - [ ] photos behind the sign-in panel, played once, with the dark intro screen on top;
   - [ ] chat welcome screen with the logo and the name added to "Rocket";
   - [ ] accent color in both themes, with readable text;
   - [ ] alternative texts of the images (inspect `alt` in the browser);
   - [ ] About, with the "Powered by Open WebUI" credit visible.

## Behavior

| Situation | Result |
| --- | --- |
| Missing folder, empty variable or empty folder | Rocket identity only, no error or broken image |
| Invalid file | Ignored and logged; valid files still apply |
| Invalid manifest | Invalid fields fall back; an unreadable manifest is ignored entirely |
| Files changed | Applied only after a restart |
| Photos | Played once, about 1 s each, with a cross-fade; on the sign-in screen the last one stays faintly visible |
| Reduced motion (`prefers-reduced-motion`) | One static photo, no change or transition |
| Dark overlay on photos | Keeps a 4.5:1 text contrast |
| Rocket identity | The Rocket logo, the name "Rocket" and the web credit are always visible; the organization is added, never replaces them |

Photos are served by Rocket Web with content-derived names and a one-year browser cache.

## Loader log messages

All messages are in English and start with `org-branding:`.

| Message (pattern) | Level | Meaning and action |
| --- | --- | --- |
| `org-branding: image rejected (<Error>)` | warning | Corrupt, truncated, too many pixels or unsupported format. Export the file again |
| `org-branding: ignored slide <file>` | warning | Slide refused (real type outside JPEG, PNG and WebP, more than 25 MiB or 60 million pixels) |
| `org-branding: ignored logo <file> (<reason>)` | warning | Reasons: `unsupported extension`, `not a regular file`, `file too large`, `unreadable`, `invalid or unsafe SVG`, `content does not match extension`, `dimensions too large`, `not a valid image`, `image rejected (dimensions or corrupt)` |
| `org-branding: <N> slide(s) available (read at start; restart to apply changes)` | info | Number of valid photos. Zero means only the Rocket gradient |
| `org-branding: logos unavailable (<Error>)` | warning | The folder could not be read (permission or path). Check the volume and permissions |
| `org-branding: branding.json ignored (not text)` | warning | The manifest is not text |
| `org-branding: branding.json ignored (larger than 65536 bytes)` | warning | The manifest exceeds 64 KiB |
| `org-branding: branding.json ignored (malformed JSON)` | warning | Invalid JSON. Validate the file |
| `org-branding: branding.json ignored (top level is not an object)` | warning | The JSON must start with `{` |
| `org-branding: branding.json ignored (unreadable)` | warning | Read error |
| `org-branding: branding.json field display_name ignored (invalid text)` | warning | Empty, longer than 60 characters, markup or control characters |
| `org-branding: branding.json field accent_light ignored (not #rrggbb)` | warning | Wrong color format (also `accent_dark`) |
| `org-branding: branding.json field accent_light ignored (contrast below 4.5:1)` | warning | Not enough contrast with the theme text (also `accent_dark`) |
| `org-branding: branding.json field alt ignored (not an object)` | warning | `alt` must be an object |
| `org-branding: branding.json alt entry ignored (unknown file)` | warning | The key matches no slide or logo |
| `org-branding: branding.json alt for <file> ignored (invalid text)` | warning | Empty, longer than 200 characters, markup or control characters |

## Troubleshooting

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| Nothing shows | Variable not set, wrong folder or no restart | Check `ROCKET_ORG_BRANDING_DIR`, the `:ro` volume and restart |
| Logo ignored | `ignored logo` in the log | See the reason in the table above and export again |
| SVG refused (`invalid or unsafe SVG`) | `DOCTYPE`, more than 5000 elements, more than 256 KiB or wrong root | Simplify the SVG and export as plain SVG |
| PNG or WebP refused | Side below 32 px or above 4096 px, more than 16 million pixels or 5 MiB | Adjust dimensions and size |
| Photo missing | `ignored slide` in the log, more than 10 photos or an extension other than `.jpg`, `.jpeg`, `.png`, `.webp` | Keep at most 10 photos and check the format |
| Accent unchanged | `contrast below 4.5:1` or `not #rrggbb` | Pick a color with enough contrast |
| Name missing | `display_name ignored` in the log | Use plain text of up to 60 characters |
| Generic alternative text | The `alt` key is not the exact file name | Use the file name with its extension |
| File changed, nothing happened | Read once per process | Restart the server |

## What never enters Git

`org-branding/` is git-ignored at any level. The neutrality check (`node scripts/check-neutrality.mjs`) fails if any tracked file is inside an `org-branding/` folder, and `tests/unit/test_org_branding_untracked.py` checks the same. The only exception is the neutral sample `docs/org-branding-sample/`. Never put organization photos, logos or names anywhere else in the project, including the change logs.
