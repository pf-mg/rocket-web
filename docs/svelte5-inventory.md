# Inventário de componentes Svelte (tabela completa)

Gerado por `node scripts/svelte-inventory.mjs --record` em 2026-12-10. Lista os arquivos pendentes, migrados e os que usam bibliotecas Svelte de terceiros. Arquivos sem sintaxe legada e sem biblioteca de terceiros ficam fora da tabela, mas estão no JSON.

Arquivos varridos em `src/`: 336 (295 `.svelte`). Estado: 0 pendentes, 277 migrados, 59 sem sintaxe legada.

| Sintaxe legada | Ocorrências | Arquivos |
| --- | ---: | ---: |
| `export let` | 0 | 0 |
| `export let (module)` | 0 | 0 |
| `$:` | 0 | 0 |
| `on:` | 0 | 0 |
| `<slot` | 0 | 0 |
| `slot=` | 0 | 0 |
| `createEventDispatcher` | 0 | 0 |
| `beforeUpdate` | 0 | 0 |
| `afterUpdate` | 0 | 0 |
| `new Component()` | 0 | 0 |
| `$$props` | 0 | 0 |
| `$$restProps` | 0 | 0 |
| `$$slots` | 0 | 0 |

| Diretório | Arquivos | Pendentes | Migrados | Sem sintaxe legada | Ocorrências de sintaxe legada |
| --- | ---: | ---: | ---: | ---: | ---: |
| `src` | 2 | 0 | 0 | 2 | 0 |
| `src/lib` | 2 | 0 | 0 | 2 | 0 |
| `src/lib/apis` | 20 | 0 | 0 | 20 | 0 |
| `src/lib/components` | 5 | 0 | 5 | 0 | 0 |
| `src/lib/components/admin` | 34 | 0 | 34 | 0 | 0 |
| `src/lib/components/app` | 1 | 0 | 1 | 0 | 0 |
| `src/lib/components/chat` | 62 | 0 | 62 | 0 | 0 |
| `src/lib/components/common` | 40 | 0 | 38 | 2 | 0 |
| `src/lib/components/icons` | 84 | 0 | 84 | 0 | 0 |
| `src/lib/components/layout` | 16 | 0 | 16 | 0 | 0 |
| `src/lib/components/playground` | 5 | 0 | 5 | 0 | 0 |
| `src/lib/components/workspace` | 19 | 0 | 19 | 0 | 0 |
| `src/lib/i18n` | 2 | 0 | 0 | 2 | 0 |
| `src/lib/stores` | 1 | 0 | 0 | 1 | 0 |
| `src/lib/types` | 1 | 0 | 0 | 1 | 0 |
| `src/lib/utils` | 11 | 0 | 0 | 11 | 0 |
| `src/routes` | 2 | 0 | 1 | 1 | 0 |
| `src/routes/(app)` | 25 | 0 | 9 | 16 | 0 |
| `src/routes/auth` | 1 | 0 | 1 | 0 | 0 |
| `src/routes/error` | 1 | 0 | 1 | 0 | 0 |
| `src/routes/s` | 1 | 0 | 1 | 0 | 0 |
| `src/routes/watch` | 1 | 0 | 0 | 1 | 0 |

Bibliotecas Svelte de terceiros (arquivos que importam):

| Biblioteca | Arquivos |
| --- | ---: |
| `svelte-sonner` | 88 |
| `@xyflow/svelte` | 4 |
| `bits-ui` | 4 |
| `paneforge` | 3 |

## Por arquivo

| Arquivo | Estado | Legado | Bibliotecas |
| --- | --- | ---: | --- |
| `src/lib/components/AddConnectionModal.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/AddFilesPlaceholder.svelte` | migrado | 0 |  |
| `src/lib/components/admin/Evaluations.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/admin/Evaluations/FeedbackMenu.svelte` | migrado | 0 |  |
| `src/lib/components/admin/Evaluations/Feedbacks.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/admin/Evaluations/Leaderboard.svelte` | migrado | 0 |  |
| `src/lib/components/admin/Settings.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/admin/Settings/Audio.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/admin/Settings/Connections.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/admin/Settings/Connections/OpenAIConnection.svelte` | migrado | 0 |  |
| `src/lib/components/admin/Settings/Database.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/admin/Settings/Documents.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/admin/Settings/Evaluations.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/admin/Settings/Evaluations/ArenaModelModal.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/admin/Settings/Evaluations/Model.svelte` | migrado | 0 |  |
| `src/lib/components/admin/Settings/General.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/admin/Settings/Images.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/admin/Settings/Interface.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/admin/Settings/Models.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/admin/Settings/Models/ConfigureModelsModal.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/admin/Settings/Models/ModelList.svelte` | migrado | 0 |  |
| `src/lib/components/admin/Settings/Models/ModelMenu.svelte` | migrado | 0 |  |
| `src/lib/components/admin/Settings/Pipelines.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/admin/Settings/WebSearch.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/admin/Users.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/admin/Users/Groups.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/admin/Users/Groups/AddGroupModal.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/admin/Users/Groups/Display.svelte` | migrado | 0 |  |
| `src/lib/components/admin/Users/Groups/EditGroupModal.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/admin/Users/Groups/GroupItem.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/admin/Users/Groups/Permissions.svelte` | migrado | 0 |  |
| `src/lib/components/admin/Users/Groups/Users.svelte` | migrado | 0 |  |
| `src/lib/components/admin/Users/UserList.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/admin/Users/UserList/AddUserModal.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/admin/Users/UserList/EditUserModal.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/admin/Users/UserList/UserChatsModal.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/app/AppSidebar.svelte` | migrado | 0 |  |
| `src/lib/components/ChangelogModal.svelte` | migrado | 0 |  |
| `src/lib/components/chat/Artifacts.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/chat/Chat.svelte` | migrado | 0 | paneforge, svelte-sonner |
| `src/lib/components/chat/ChatControls.svelte` | migrado | 0 | @xyflow/svelte, paneforge |
| `src/lib/components/chat/ChatPlaceholder.svelte` | migrado | 0 |  |
| `src/lib/components/chat/ContentRenderer/FloatingButtons.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/chat/Controls/Controls.svelte` | migrado | 0 |  |
| `src/lib/components/chat/MessageInput.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/chat/MessageInput/CallOverlay.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/chat/MessageInput/CallOverlay/VideoInputMenu.svelte` | migrado | 0 |  |
| `src/lib/components/chat/MessageInput/Commands.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/chat/MessageInput/Commands/Knowledge.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/chat/MessageInput/Commands/Models.svelte` | migrado | 0 |  |
| `src/lib/components/chat/MessageInput/Commands/Prompts.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/chat/MessageInput/FilesOverlay.svelte` | migrado | 0 |  |
| `src/lib/components/chat/MessageInput/InputMenu.svelte` | migrado | 0 |  |
| `src/lib/components/chat/MessageInput/VoiceRecording.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/chat/Messages.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/chat/Messages/Citations.svelte` | migrado | 0 |  |
| `src/lib/components/chat/Messages/CitationsModal.svelte` | migrado | 0 |  |
| `src/lib/components/chat/Messages/CodeBlock.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/chat/Messages/ContentRenderer.svelte` | migrado | 0 |  |
| `src/lib/components/chat/Messages/Error.svelte` | migrado | 0 |  |
| `src/lib/components/chat/Messages/Markdown.svelte` | migrado | 0 |  |
| `src/lib/components/chat/Messages/Markdown/AlertRenderer.svelte` | migrado | 0 |  |
| `src/lib/components/chat/Messages/Markdown/KatexRenderer.svelte` | migrado | 0 |  |
| `src/lib/components/chat/Messages/Markdown/MarkdownInlineTokens.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/chat/Messages/Markdown/MarkdownTokens.svelte` | migrado | 0 |  |
| `src/lib/components/chat/Messages/Markdown/Source.svelte` | migrado | 0 |  |
| `src/lib/components/chat/Messages/Message.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/chat/Messages/MultiResponseMessages.svelte` | migrado | 0 |  |
| `src/lib/components/chat/Messages/Name.svelte` | migrado | 0 |  |
| `src/lib/components/chat/Messages/ProfileImage.svelte` | migrado | 0 |  |
| `src/lib/components/chat/Messages/RateComment.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/chat/Messages/ResponseMessage.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/chat/Messages/ResponseMessage/WebSearchResults.svelte` | migrado | 0 |  |
| `src/lib/components/chat/Messages/Skeleton.svelte` | migrado | 0 |  |
| `src/lib/components/chat/Messages/UserMessage.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/chat/ModelSelector.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/chat/ModelSelector/Selector.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/chat/Navbar.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/chat/Overview.svelte` | migrado | 0 | @xyflow/svelte |
| `src/lib/components/chat/Overview/Flow.svelte` | migrado | 0 | @xyflow/svelte |
| `src/lib/components/chat/Overview/Node.svelte` | migrado | 0 | @xyflow/svelte |
| `src/lib/components/chat/Placeholder.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/chat/Settings/About.svelte` | migrado | 0 |  |
| `src/lib/components/chat/Settings/Account.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/chat/Settings/Account/UpdatePassword.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/chat/Settings/Advanced/AdvancedParams.svelte` | migrado | 0 |  |
| `src/lib/components/chat/Settings/Audio.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/chat/Settings/Chats.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/chat/Settings/General.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/chat/Settings/Interface.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/chat/Settings/Personalization.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/chat/Settings/Personalization/AddMemoryModal.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/chat/Settings/Personalization/EditMemoryModal.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/chat/Settings/Personalization/ManageModal.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/chat/SettingsModal.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/chat/ShareChatModal.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/chat/ShortcutsModal.svelte` | migrado | 0 |  |
| `src/lib/components/chat/Suggestions.svelte` | migrado | 0 |  |
| `src/lib/components/chat/TagChatModal.svelte` | migrado | 0 |  |
| `src/lib/components/chat/Tags.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/common/Badge.svelte` | migrado | 0 |  |
| `src/lib/components/common/Banner.svelte` | migrado | 0 |  |
| `src/lib/components/common/bits/index.ts` | sem sintaxe legada | 0 | bits-ui |
| `src/lib/components/common/bits/MenuContent.svelte` | migrado | 0 | bits-ui |
| `src/lib/components/common/bits/MenuRoot.svelte` | migrado | 0 | bits-ui |
| `src/lib/components/common/bits/MenuSubContent.svelte` | migrado | 0 | bits-ui |
| `src/lib/components/common/Checkbox.svelte` | migrado | 0 |  |
| `src/lib/components/common/CodeEditor.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/common/Collapsible.svelte` | migrado | 0 |  |
| `src/lib/components/common/ConfirmDialog.svelte` | migrado | 0 |  |
| `src/lib/components/common/DragGhost.svelte` | migrado | 0 |  |
| `src/lib/components/common/Drawer.svelte` | migrado | 0 |  |
| `src/lib/components/common/Dropdown.svelte` | migrado | 0 |  |
| `src/lib/components/common/FileItem.svelte` | migrado | 0 |  |
| `src/lib/components/common/FileItemModal.svelte` | migrado | 0 |  |
| `src/lib/components/common/Folder.svelte` | migrado | 0 |  |
| `src/lib/components/common/Image.svelte` | migrado | 0 |  |
| `src/lib/components/common/ImagePreview.svelte` | migrado | 0 |  |
| `src/lib/components/common/Loader.svelte` | migrado | 0 |  |
| `src/lib/components/common/Marquee.svelte` | migrado | 0 |  |
| `src/lib/components/common/Modal.svelte` | migrado | 0 |  |
| `src/lib/components/common/OrgLogo.svelte` | migrado | 0 |  |
| `src/lib/components/common/Overlay.svelte` | migrado | 0 |  |
| `src/lib/components/common/Pagination.svelte` | migrado | 0 |  |
| `src/lib/components/common/RichTextInput.svelte` | migrado | 0 |  |
| `src/lib/components/common/Selector.svelte` | migrado | 0 |  |
| `src/lib/components/common/SensitiveInput.svelte` | migrado | 0 |  |
| `src/lib/components/common/Sidebar.svelte` | migrado | 0 |  |
| `src/lib/components/common/SlideShow.svelte` | migrado | 0 |  |
| `src/lib/components/common/Spinner.svelte` | migrado | 0 |  |
| `src/lib/components/common/SVGPanZoom.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/common/Switch.svelte` | migrado | 0 |  |
| `src/lib/components/common/Tags.svelte` | migrado | 0 |  |
| `src/lib/components/common/Tags/TagInput.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/common/Tags/TagList.svelte` | migrado | 0 |  |
| `src/lib/components/common/Textarea.svelte` | migrado | 0 |  |
| `src/lib/components/common/Tooltip.svelte` | migrado | 0 |  |
| `src/lib/components/common/Valves.svelte` | migrado | 0 |  |
| `src/lib/components/common/WebCredit.svelte` | migrado | 0 |  |
| `src/lib/components/icons/AdjustmentsHorizontal.svelte` | migrado | 0 |  |
| `src/lib/components/icons/ArchiveBox.svelte` | migrado | 0 |  |
| `src/lib/components/icons/ArrowDownTray.svelte` | migrado | 0 |  |
| `src/lib/components/icons/ArrowLeft.svelte` | migrado | 0 |  |
| `src/lib/components/icons/ArrowPath.svelte` | migrado | 0 |  |
| `src/lib/components/icons/ArrowRight.svelte` | migrado | 0 |  |
| `src/lib/components/icons/ArrowRightCircle.svelte` | migrado | 0 |  |
| `src/lib/components/icons/ArrowsPointingOut.svelte` | migrado | 0 |  |
| `src/lib/components/icons/ArrowUpCircle.svelte` | migrado | 0 |  |
| `src/lib/components/icons/BarsArrowUp.svelte` | migrado | 0 |  |
| `src/lib/components/icons/Bolt.svelte` | migrado | 0 |  |
| `src/lib/components/icons/Bookmark.svelte` | migrado | 0 |  |
| `src/lib/components/icons/BookmarkSlash.svelte` | migrado | 0 |  |
| `src/lib/components/icons/BookOpen.svelte` | migrado | 0 |  |
| `src/lib/components/icons/CameraSolid.svelte` | migrado | 0 |  |
| `src/lib/components/icons/ChartBar.svelte` | migrado | 0 |  |
| `src/lib/components/icons/ChatBubble.svelte` | migrado | 0 |  |
| `src/lib/components/icons/ChatBubbleOval.svelte` | migrado | 0 |  |
| `src/lib/components/icons/ChatBubbleOvalEllipsis.svelte` | migrado | 0 |  |
| `src/lib/components/icons/ChatBubbles.svelte` | migrado | 0 |  |
| `src/lib/components/icons/Check.svelte` | migrado | 0 |  |
| `src/lib/components/icons/ChevronDown.svelte` | migrado | 0 |  |
| `src/lib/components/icons/ChevronLeft.svelte` | migrado | 0 |  |
| `src/lib/components/icons/ChevronRight.svelte` | migrado | 0 |  |
| `src/lib/components/icons/ChevronUp.svelte` | migrado | 0 |  |
| `src/lib/components/icons/ChevronUpDown.svelte` | migrado | 0 |  |
| `src/lib/components/icons/Clipboard.svelte` | migrado | 0 |  |
| `src/lib/components/icons/CloudArrowUp.svelte` | migrado | 0 |  |
| `src/lib/components/icons/Cog6.svelte` | migrado | 0 |  |
| `src/lib/components/icons/Cog6Solid.svelte` | migrado | 0 |  |
| `src/lib/components/icons/CommandLine.svelte` | migrado | 0 |  |
| `src/lib/components/icons/CommandLineSolid.svelte` | migrado | 0 |  |
| `src/lib/components/icons/Cube.svelte` | migrado | 0 |  |
| `src/lib/components/icons/Document.svelte` | migrado | 0 |  |
| `src/lib/components/icons/DocumentArrowDown.svelte` | migrado | 0 |  |
| `src/lib/components/icons/DocumentArrowUpSolid.svelte` | migrado | 0 |  |
| `src/lib/components/icons/DocumentChartBar.svelte` | migrado | 0 |  |
| `src/lib/components/icons/DocumentDuplicate.svelte` | migrado | 0 |  |
| `src/lib/components/icons/Download.svelte` | migrado | 0 |  |
| `src/lib/components/icons/EllipsisHorizontal.svelte` | migrado | 0 |  |
| `src/lib/components/icons/EllipsisVertical.svelte` | migrado | 0 |  |
| `src/lib/components/icons/Eye.svelte` | migrado | 0 |  |
| `src/lib/components/icons/EyeSlash.svelte` | migrado | 0 |  |
| `src/lib/components/icons/FaceSmile.svelte` | migrado | 0 |  |
| `src/lib/components/icons/FloppyDisk.svelte` | migrado | 0 |  |
| `src/lib/components/icons/FolderOpen.svelte` | migrado | 0 |  |
| `src/lib/components/icons/GarbageBin.svelte` | migrado | 0 |  |
| `src/lib/components/icons/GlobeAlt.svelte` | migrado | 0 |  |
| `src/lib/components/icons/GlobeAltSolid.svelte` | migrado | 0 |  |
| `src/lib/components/icons/Headphone.svelte` | migrado | 0 |  |
| `src/lib/components/icons/Heart.svelte` | migrado | 0 |  |
| `src/lib/components/icons/Home.svelte` | migrado | 0 |  |
| `src/lib/components/icons/Info.svelte` | migrado | 0 |  |
| `src/lib/components/icons/Keyboard.svelte` | migrado | 0 |  |
| `src/lib/components/icons/Lifebuoy.svelte` | migrado | 0 |  |
| `src/lib/components/icons/LightBlub.svelte` | migrado | 0 |  |
| `src/lib/components/icons/Link.svelte` | migrado | 0 |  |
| `src/lib/components/icons/LockClosed.svelte` | migrado | 0 |  |
| `src/lib/components/icons/MagnifyingGlass.svelte` | migrado | 0 |  |
| `src/lib/components/icons/Map.svelte` | migrado | 0 |  |
| `src/lib/components/icons/MenuLines.svelte` | migrado | 0 |  |
| `src/lib/components/icons/Merge.svelte` | migrado | 0 |  |
| `src/lib/components/icons/Mic.svelte` | migrado | 0 |  |
| `src/lib/components/icons/Minus.svelte` | migrado | 0 |  |
| `src/lib/components/icons/Pencil.svelte` | migrado | 0 |  |
| `src/lib/components/icons/PencilSolid.svelte` | migrado | 0 |  |
| `src/lib/components/icons/PencilSquare.svelte` | migrado | 0 |  |
| `src/lib/components/icons/Photo.svelte` | migrado | 0 |  |
| `src/lib/components/icons/PhotoSolid.svelte` | migrado | 0 |  |
| `src/lib/components/icons/Plus.svelte` | migrado | 0 |  |
| `src/lib/components/icons/QuestionMarkCircle.svelte` | migrado | 0 |  |
| `src/lib/components/icons/Reset.svelte` | migrado | 0 |  |
| `src/lib/components/icons/Search.svelte` | migrado | 0 |  |
| `src/lib/components/icons/Share.svelte` | migrado | 0 |  |
| `src/lib/components/icons/Sparkles.svelte` | migrado | 0 |  |
| `src/lib/components/icons/SparklesSolid.svelte` | migrado | 0 |  |
| `src/lib/components/icons/Star.svelte` | migrado | 0 |  |
| `src/lib/components/icons/User.svelte` | migrado | 0 |  |
| `src/lib/components/icons/UserCircleSolid.svelte` | migrado | 0 |  |
| `src/lib/components/icons/UserPlusSolid.svelte` | migrado | 0 |  |
| `src/lib/components/icons/UsersSolid.svelte` | migrado | 0 |  |
| `src/lib/components/icons/Wrench.svelte` | migrado | 0 |  |
| `src/lib/components/icons/WrenchSolid.svelte` | migrado | 0 |  |
| `src/lib/components/icons/XMark.svelte` | migrado | 0 |  |
| `src/lib/components/layout/Help.svelte` | migrado | 0 |  |
| `src/lib/components/layout/Help/HelpMenu.svelte` | migrado | 0 |  |
| `src/lib/components/layout/Navbar.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/layout/Navbar/Menu.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/layout/OrgBrandBar.svelte` | migrado | 0 |  |
| `src/lib/components/layout/Overlay/AccountPending.svelte` | migrado | 0 |  |
| `src/lib/components/layout/Sidebar.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/layout/Sidebar/ArchivedChatsModal.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/layout/Sidebar/ChatItem.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/layout/Sidebar/ChatMenu.svelte` | migrado | 0 |  |
| `src/lib/components/layout/Sidebar/Folders.svelte` | migrado | 0 |  |
| `src/lib/components/layout/Sidebar/Folders/FolderMenu.svelte` | migrado | 0 |  |
| `src/lib/components/layout/Sidebar/RecursiveFolder.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/layout/Sidebar/SearchInput.svelte` | migrado | 0 |  |
| `src/lib/components/layout/Sidebar/UserMenu.svelte` | migrado | 0 |  |
| `src/lib/components/layout/UpdateInfoToast.svelte` | migrado | 0 |  |
| `src/lib/components/NotificationToast.svelte` | migrado | 0 |  |
| `src/lib/components/OnBoarding.svelte` | migrado | 0 |  |
| `src/lib/components/playground/Chat.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/playground/Chat/Message.svelte` | migrado | 0 |  |
| `src/lib/components/playground/Chat/Messages.svelte` | migrado | 0 |  |
| `src/lib/components/playground/Completions.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/playground/Notes.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/workspace/common/AccessControl.svelte` | migrado | 0 |  |
| `src/lib/components/workspace/common/AccessControlModal.svelte` | migrado | 0 |  |
| `src/lib/components/workspace/common/ManifestModal.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/workspace/Knowledge.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/workspace/Knowledge/CreateKnowledgeBase.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/workspace/Knowledge/ItemMenu.svelte` | migrado | 0 |  |
| `src/lib/components/workspace/Knowledge/KnowledgeBase.svelte` | migrado | 0 | paneforge, svelte-sonner |
| `src/lib/components/workspace/Knowledge/KnowledgeBase/AddContentMenu.svelte` | migrado | 0 |  |
| `src/lib/components/workspace/Knowledge/KnowledgeBase/AddTextContentModal.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/workspace/Knowledge/KnowledgeBase/Files.svelte` | migrado | 0 |  |
| `src/lib/components/workspace/Models.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/workspace/Models/Capabilities.svelte` | migrado | 0 |  |
| `src/lib/components/workspace/Models/Knowledge.svelte` | migrado | 0 |  |
| `src/lib/components/workspace/Models/Knowledge/Selector.svelte` | migrado | 0 |  |
| `src/lib/components/workspace/Models/ModelEditor.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/workspace/Models/ModelMenu.svelte` | migrado | 0 |  |
| `src/lib/components/workspace/Prompts.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/workspace/Prompts/PromptEditor.svelte` | migrado | 0 | svelte-sonner |
| `src/lib/components/workspace/Prompts/PromptMenu.svelte` | migrado | 0 |  |
| `src/routes/(app)/+layout.svelte` | migrado | 0 | svelte-sonner |
| `src/routes/(app)/admin/+layout.svelte` | migrado | 0 |  |
| `src/routes/(app)/home/+layout.svelte` | migrado | 0 |  |
| `src/routes/(app)/playground/+layout.svelte` | migrado | 0 |  |
| `src/routes/(app)/workspace/+layout.svelte` | migrado | 0 |  |
| `src/routes/(app)/workspace/models/create/+page.svelte` | migrado | 0 | svelte-sonner |
| `src/routes/(app)/workspace/models/edit/+page.svelte` | migrado | 0 | svelte-sonner |
| `src/routes/(app)/workspace/prompts/create/+page.svelte` | migrado | 0 | svelte-sonner |
| `src/routes/(app)/workspace/prompts/edit/+page.svelte` | migrado | 0 | svelte-sonner |
| `src/routes/+layout.svelte` | migrado | 0 | svelte-sonner |
| `src/routes/auth/+page.svelte` | migrado | 0 | svelte-sonner |
| `src/routes/error/+page.svelte` | migrado | 0 |  |
| `src/routes/s/[id]/+page.svelte` | migrado | 0 | svelte-sonner |
