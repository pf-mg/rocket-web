# Neutral organization branding sample

This folder is a fictional example ("Example Organization") of what Rocket Web accepts as an organization identity. The images are program-generated geometric shapes and represent no real organization. It is the only branding folder allowed in Git.

- `branding.json`: display name, accent colors (with at least 4.5:1 contrast) and slide alternative texts.
- `logo-light.svg` and `logo-dark.svg`: logos for the light and dark themes.
- `slides/`: two 1600x900 images for the welcome screen.

To use it, copy the folder to `org-branding/` at the repository root (`Copy-Item -Recurse docs/org-branding-sample org-branding`), replace images, logos and texts with your organization's, point `ROCKET_ORG_BRANDING_DIR` to the folder (default `./org-branding`) and restart. `org-branding/` is git-ignored; never commit real organization files. Formats, limits and the manifest are described in `docs/org-branding.md`.
