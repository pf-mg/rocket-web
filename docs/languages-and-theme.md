# Languages and theme

## Languages

Rocket Web speaks four languages, the same four as Rocket Desktop and the Pleiades panel:

| Tag     | Name shown         | Flag          |
| ------- | ------------------ | ------------- |
| `en-US` | English            | United States |
| `pt-BR` | Português (Brasil) | Brazil        |
| `es-ES` | Español (Spain)    | Spain         |
| `zh-CN` | 中文 (简体)        | China         |

- The locale catalogs are in `src/lib/i18n/locales/`: only these four directories, plus `languages.json`. A test (`tests/frontend/locales-parity.property.test.mjs`) fails if another directory exists, if a language lacks a key of `en-US` or has an extra one, or if a translation changes the `{{placeholders}}` of its `en-US` key.
- The fallback language is `en-US`. It is used when no language of the browser matches one of the four, and for a key that a catalog lacks.
- Traditional Chinese (`zh-TW`) was removed with the other languages. A browser in `zh-TW`, `zh-Hant` or `zh-HK` gets `zh-CN`, because the match is by language subtag (`pt-PT` gives `pt-BR`, `en-GB` gives `en-US`, `es-MX` gives `es-ES`).

### How the language is chosen

The rules are in `src/lib/i18n/resolve.ts` (pure functions) and `src/lib/i18n/language.ts` (storage and store).

1. If the browser holds a stored choice (`localStorage.locale`) that is one of the four, it is used.
2. Otherwise the first entry of `navigator.languages` that matches one of the four.
3. Otherwise `en-US`.

A choice is stored **only when it differs from what the system would give**. Choosing the language the system already gives deletes the stored value, so the interface follows the system again the next time it starts. A stored value that is not one of the four (for example `ja` from an earlier version) is deleted at start. If storage is blocked, the choice stays in memory for the session.

The effective language also sets the `lang` attribute of the page and the locale of the dates and numbers the interface prints.

The server variable `DEFAULT_LOCALE` no longer sets the language the interface starts in. The browser decides.

### The language selector

The selector sits on the right side of both headers (the new-chat header and the chat header). It shows a flag image (`static/flags/us.svg`, `br.svg`, `es.svg`, `cn.svg`, drawn as plain SVG, no emoji) and the text code (`EN-US`, `PT-BR`, `ES-ES`, `ZH-CN`). The settings dialog row uses the same store, so both always agree.

## Theme

- The switch to the left of the language selector moves between light and dark.
- With no stored theme, the page follows `prefers-color-scheme` and changes with it, without a reload.
- Moving the switch to the theme the system already has deletes `localStorage.theme`; moving it to the other one stores `light` or `dark`. A stored `system` counts as no choice.
- The extra themes of the settings dialog stay there. `dark`, `oled-dark`, `her` and `rose-pine` count as dark, and `light` and `rose-pine-dawn` as light. Moving the switch from one of them selects plain dark or plain light.
- The inline script in `src/app.html` applies the same rule before the first paint, so there is no flash. `tests/frontend/theme-switch.test.mjs` runs the script against a fake document and compares it with `themePlan()` in `src/lib/utils/theme.ts`.

## The Auto model

The model whose identifier is `auto` is shown as **Auto**, in the four languages. The identifier is not changed. Every place that prints a model name goes through `modelLabel()` (`src/lib/utils/modelLabel.ts`); `tests/frontend/model-label.test.mjs` scans the Svelte files and fails if one prints `model.name` without it (the allow list names the two files that only handle the name as data).

## The logo

The new-chat page shows the Rocket logo (`static/brand/rocket-logo-light.svg` on a light page, `rocket-logo-dark.svg` on a dark page, chosen by the effective theme) with the text alternative "Rocket".

## Translations

The Spanish and Chinese texts of the keys the fork added were produced by machine and have not been reviewed by a native speaker. They are listed in [translation-review.md](translation-review.md). Do not call them final before that review.

## Updating the base version

The fork does not merge later Open WebUI code (see "Fork and base version" in [Operations](operations.md)). If the base is ever imported again with `scripts/import-base-version.sh`, delete every locale directory except `en-US`, `pt-BR`, `es-ES` and `zh-CN`, and rewrite `languages.json` with the four languages. The locale test fails until this is done.
