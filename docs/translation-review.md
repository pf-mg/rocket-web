# Translation review

The Spanish (Spain, `es-ES`) and Simplified Chinese (`zh-CN`) strings listed below were produced by machine translation. A native speaker has not reviewed them. Do not call them final until that review is done.

Rocket Web supports four languages: `en-US`, `pt-BR`, `es-ES` and `zh-CN`. The other Open WebUI strings in `es-ES` and `zh-CN` come from upstream translators.

## Keys added by the Rocket fork

Each key below is present in both `es-ES` and `zh-CN`:

- "API Key deleted."
- "API Key regenerated."
- "Created"
- "Delete API key?"
- "Expires"
- "Failed to delete API Key."
- "Last used"
- "Never"
- "Regenerate API key?"
- "Save your API key"
- "The current key stops working immediately. Anything that uses it will fail until you switch to the new key."
- "The current key stops working immediately. Anything that uses it will fail."
- "This key is shown only now and cannot be shown again. Copy it and store it somewhere safe."
- "An embedded page wants to send this message. Send it?"
- "API Key Default Expiry (days)"
- "API key expiry must be a whole number of days from 0 to {{max}}"
- "New keys expire after this many days. Use 0 for no expiry."
- "Based on Open WebUI"
- "Chat options"
- "Next"
- "Previous"
- "Scroll to bottom"
- "Switch camera"
- "Allowed e-mail domains"
- "Invalid e-mail domains"
- "Separate domains with commas. Leave empty to accept any domain. The change applies to the next logins, without a restart."
- "Institutional image"
- "Organization logo"
- "Could not sign in. Please try again."
- "This e-mail does not match the e-mail of your identity provider. Check it and try again."
- "This e-mail is already registered. Sign in with the existing account."
- "Your session expired or the token is invalid. Sign in again."
- "Could not sign in. Check your credentials and try again. If the problem continues, contact the administrator."
- "The e-mail format is invalid. Use a valid address (for example, name@example.com)."
- "The password is incorrect. Check it and try again."
- "Your provider did not send the trusted header. Contact the administrator."
- "You do not have permission to access this resource. Contact the administrator."
- "Install the platform certificate"
- "If your browser warns that the connection is not private, install the platform certificate once and restart the browser."
- "Download the platform certificate"
- "Windows: open the file, choose Install Certificate, select Current User, then place it in Trusted Root Certification Authorities."
- "macOS: open the file with Keychain Access, add it to the login keychain, then set Trust to Always Trust."
- "Linux: copy the file to /usr/local/share/ca-certificates and run sudo update-ca-certificates. In Firefox, import it under Privacy & Security, Certificates."
- "Dark mode"

## Review checklist

- [ ] Spanish (Spain) reviewed
- [ ] Simplified Chinese reviewed

## Import of translations by Kiro agents
The remaining untranslated texts of `es-ES`, `zh-CN` and `pt-BR` were translated by Kiro agents in blocks and imported with a check of placeholders, tags, URLs and code. The import added 71 texts to `es-ES`, 44 to `zh-CN` and 265 to `pt-BR`. A native speaker has not reviewed them.

Two `pt-BR` texts were rejected because they must stay as they are and were kept in English: "archived-chat-export" (file name) and "Rosé Pine Dawn" (theme name). The other texts that still equal English are product names, model parameters and technical words used the same way in the three languages: 26 in `es-ES`, 26 in `zh-CN` and 45 in `pt-BR` (for example "Mirostat", "Top K", "ComfyUI", "Tika", "JSON", "Whisper (Local)").

## Terminology decisions
A consistency pass fixed one term per concept in the translated values, only where the English source contains the term, and never in placeholders, tags, code, URLs or identifiers. It changed 2 values in `es-ES` and 5 in `zh-CN`.

| Term | es-ES | zh-CN | pt-BR |
|---|---|---|---|
| Plugin | `plugin` | 插件 | `plugin` |
| Prompt | `prompt`, `prompts` | 提示词 | `prompt`, `prompts` |
| Artifacts | artefactos | 工件 | artefatos |
| Token (LLM sampling and limits) | `token`, `tokens` | Token | `token`, `tokens` |
| Token (credential) | `token` | 令牌 | `token` |
| Seats | licencias | 席位 | licenças |
| Read, Write | lectura, escritura; leer, escribir | 读取, 写入 for file actions; 写 and 读 stay in prose | leitura, escrita; ler, escrever |

The `es-ES` text uses the inclusive "@" in a few upstream strings ("L@s desarrolladores", "apasionad@s"). This comes from the upstream translators and was not changed.