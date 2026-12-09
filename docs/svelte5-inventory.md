# Inventário de componentes Svelte (tabela completa)

Gerado por `node scripts/svelte-inventory.mjs --record` em 2026-12-09. Lista os arquivos pendentes, migrados e os que usam bibliotecas Svelte de terceiros. Arquivos sem sintaxe legada e sem biblioteca de terceiros ficam fora da tabela, mas estão no JSON.

Arquivos varridos em `src/`: 330 (293 `.svelte`). Estado: 147 pendentes, 124 migrados, 59 sem sintaxe legada.

| Sintaxe legada | Ocorrências | Arquivos |
| --- | ---: | ---: |
| `export let` | 425 | 112 |
| `export let (module)` | 0 | 0 |
| `$:` | 95 | 62 |
| `on:` | 580 | 116 |
| `<slot` | 25 | 23 |
| `slot=` | 21 | 19 |
| `createEventDispatcher` | 119 | 60 |
| `beforeUpdate` | 0 | 0 |
| `afterUpdate` | 0 | 0 |
| `new Component()` | 0 | 0 |
| `$$props` | 0 | 0 |
| `$$restProps` | 0 | 0 |
| `$$slots` | 0 | 0 |

| Diretório | Arquivos | Pendentes | Migrados | Sem sintaxe legada | Ocorrências de sintaxe legada |
| --- | ---: | ---: | ---: | ---: | ---: |
| `src` | 1 | 0 | 0 | 1 | 0 |
| `src/lib` | 2 | 0 | 0 | 2 | 0 |
| `src/lib/apis` | 20 | 0 | 0 | 20 | 0 |
| `src/lib/components` | 5 | 5 | 0 | 0 | 29 |
| `src/lib/components/admin` | 34 | 34 | 0 | 0 | 230 |
| `src/lib/components/app` | 1 | 1 | 0 | 0 | 2 |
| `src/lib/components/chat` | 62 | 59 | 3 | 0 | 663 |
| `src/lib/components/common` | 38 | 0 | 37 | 1 | 0 |
| `src/lib/components/icons` | 84 | 0 | 84 | 0 | 0 |
| `src/lib/components/layout` | 15 | 15 | 0 | 0 | 161 |
| `src/lib/components/playground` | 5 | 5 | 0 | 0 | 23 |
| `src/lib/components/workspace` | 19 | 19 | 0 | 0 | 131 |
| `src/lib/i18n` | 1 | 0 | 0 | 1 | 0 |
| `src/lib/stores` | 1 | 0 | 0 | 1 | 0 |
| `src/lib/types` | 1 | 0 | 0 | 1 | 0 |
| `src/lib/utils` | 10 | 0 | 0 | 10 | 0 |
| `src/routes` | 2 | 1 | 0 | 1 | 2 |
| `src/routes/(app)` | 25 | 5 | 0 | 20 | 12 |
| `src/routes/auth` | 1 | 1 | 0 | 0 | 8 |
| `src/routes/error` | 1 | 1 | 0 | 0 | 1 |
| `src/routes/s` | 1 | 1 | 0 | 0 | 3 |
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
| `src/lib/components/AddConnectionModal.svelte` | pendente | 12 | svelte-sonner |
| `src/lib/components/AddFilesPlaceholder.svelte` | pendente | 3 |  |
| `src/lib/components/admin/Evaluations.svelte` | pendente | 2 | svelte-sonner |
| `src/lib/components/admin/Evaluations/FeedbackMenu.svelte` | pendente | 4 |  |
| `src/lib/components/admin/Evaluations/Feedbacks.svelte` | pendente | 5 | svelte-sonner |
| `src/lib/components/admin/Evaluations/Leaderboard.svelte` | pendente | 1 |  |
| `src/lib/components/admin/Settings.svelte` | pendente | 15 | svelte-sonner |
| `src/lib/components/admin/Settings/Audio.svelte` | pendente | 6 | svelte-sonner |
| `src/lib/components/admin/Settings/Connections.svelte` | pendente | 4 | svelte-sonner |
| `src/lib/components/admin/Settings/Connections/OpenAIConnection.svelte` | pendente | 7 |  |
| `src/lib/components/admin/Settings/Database.svelte` | pendente | 7 | svelte-sonner |
| `src/lib/components/admin/Settings/Documents.svelte` | pendente | 9 | svelte-sonner |
| `src/lib/components/admin/Settings/Evaluations.svelte` | pendente | 7 | svelte-sonner |
| `src/lib/components/admin/Settings/Evaluations/ArenaModelModal.svelte` | pendente | 15 | svelte-sonner |
| `src/lib/components/admin/Settings/Evaluations/Model.svelte` | pendente | 6 |  |
| `src/lib/components/admin/Settings/General.svelte` | pendente | 4 | svelte-sonner |
| `src/lib/components/admin/Settings/Images.svelte` | pendente | 8 | svelte-sonner |
| `src/lib/components/admin/Settings/Interface.svelte` | pendente | 7 | svelte-sonner |
| `src/lib/components/admin/Settings/Models.svelte` | pendente | 8 | svelte-sonner |
| `src/lib/components/admin/Settings/Models/ConfigureModelsModal.svelte` | pendente | 11 | svelte-sonner |
| `src/lib/components/admin/Settings/Models/ModelList.svelte` | pendente | 3 |  |
| `src/lib/components/admin/Settings/Models/ModelMenu.svelte` | pendente | 7 |  |
| `src/lib/components/admin/Settings/Pipelines.svelte` | pendente | 9 | svelte-sonner |
| `src/lib/components/admin/Settings/WebSearch.svelte` | pendente | 2 | svelte-sonner |
| `src/lib/components/admin/Users.svelte` | pendente | 3 | svelte-sonner |
| `src/lib/components/admin/Users/Groups.svelte` | pendente | 5 | svelte-sonner |
| `src/lib/components/admin/Users/Groups/AddGroupModal.svelte` | pendente | 4 | svelte-sonner |
| `src/lib/components/admin/Users/Groups/Display.svelte` | pendente | 3 |  |
| `src/lib/components/admin/Users/Groups/EditGroupModal.svelte` | pendente | 19 | svelte-sonner |
| `src/lib/components/admin/Users/Groups/GroupItem.svelte` | pendente | 4 | svelte-sonner |
| `src/lib/components/admin/Users/Groups/Permissions.svelte` | pendente | 2 |  |
| `src/lib/components/admin/Users/Groups/Users.svelte` | pendente | 3 |  |
| `src/lib/components/admin/Users/UserList.svelte` | pendente | 15 | svelte-sonner |
| `src/lib/components/admin/Users/UserList/AddUserModal.svelte` | pendente | 9 | svelte-sonner |
| `src/lib/components/admin/Users/UserList/EditUserModal.svelte` | pendente | 7 | svelte-sonner |
| `src/lib/components/admin/Users/UserList/UserChatsModal.svelte` | pendente | 9 | svelte-sonner |
| `src/lib/components/app/AppSidebar.svelte` | pendente | 2 |  |
| `src/lib/components/ChangelogModal.svelte` | pendente | 3 |  |
| `src/lib/components/chat/Artifacts.svelte` | pendente | 12 | svelte-sonner |
| `src/lib/components/chat/Chat.svelte` | pendente | 9 | paneforge, svelte-sonner |
| `src/lib/components/chat/ChatControls.svelte` | pendente | 17 | @xyflow/svelte, paneforge |
| `src/lib/components/chat/ChatPlaceholder.svelte` | pendente | 8 |  |
| `src/lib/components/chat/ContentRenderer/FloatingButtons.svelte` | pendente | 9 | svelte-sonner |
| `src/lib/components/chat/Controls/Controls.svelte` | pendente | 9 |  |
| `src/lib/components/chat/MessageInput.svelte` | pendente | 28 | svelte-sonner |
| `src/lib/components/chat/MessageInput/CallOverlay.svelte` | pendente | 15 | svelte-sonner |
| `src/lib/components/chat/MessageInput/CallOverlay/VideoInputMenu.svelte` | pendente | 6 |  |
| `src/lib/components/chat/MessageInput/Commands.svelte` | pendente | 11 | svelte-sonner |
| `src/lib/components/chat/MessageInput/Commands/Knowledge.svelte` | pendente | 10 | svelte-sonner |
| `src/lib/components/chat/MessageInput/Commands/Models.svelte` | pendente | 8 |  |
| `src/lib/components/chat/MessageInput/Commands/Prompts.svelte` | pendente | 8 | svelte-sonner |
| `src/lib/components/chat/MessageInput/FilesOverlay.svelte` | pendente | 2 |  |
| `src/lib/components/chat/MessageInput/InputMenu.svelte` | pendente | 10 |  |
| `src/lib/components/chat/MessageInput/VoiceRecording.svelte` | pendente | 8 | svelte-sonner |
| `src/lib/components/chat/Messages.svelte` | pendente | 22 | svelte-sonner |
| `src/lib/components/chat/Messages/Citations.svelte` | pendente | 8 |  |
| `src/lib/components/chat/Messages/CitationsModal.svelte` | pendente | 6 |  |
| `src/lib/components/chat/Messages/CodeBlock.svelte` | pendente | 19 | svelte-sonner |
| `src/lib/components/chat/Messages/ContentRenderer.svelte` | pendente | 14 |  |
| `src/lib/components/chat/Messages/Error.svelte` | pendente | 1 |  |
| `src/lib/components/chat/Messages/Markdown.svelte` | pendente | 12 |  |
| `src/lib/components/chat/Messages/Markdown/AlertRenderer.svelte` | pendente | 6 |  |
| `src/lib/components/chat/Messages/Markdown/KatexRenderer.svelte` | pendente | 2 |  |
| `src/lib/components/chat/Messages/Markdown/MarkdownInlineTokens.svelte` | pendente | 4 | svelte-sonner |
| `src/lib/components/chat/Messages/Markdown/MarkdownTokens.svelte` | pendente | 13 |  |
| `src/lib/components/chat/Messages/Markdown/Source.svelte` | pendente | 5 |  |
| `src/lib/components/chat/Messages/Message.svelte` | pendente | 23 | svelte-sonner |
| `src/lib/components/chat/Messages/MultiResponseMessages.svelte` | pendente | 22 |  |
| `src/lib/components/chat/Messages/Name.svelte` | pendente | 1 |  |
| `src/lib/components/chat/Messages/ProfileImage.svelte` | pendente | 2 |  |
| `src/lib/components/chat/Messages/RateComment.svelte` | pendente | 10 | svelte-sonner |
| `src/lib/components/chat/Messages/ResponseMessage.svelte` | pendente | 49 | svelte-sonner |
| `src/lib/components/chat/Messages/ResponseMessage/WebSearchResults.svelte` | pendente | 3 |  |
| `src/lib/components/chat/Messages/Skeleton.svelte` | pendente | 1 |  |
| `src/lib/components/chat/Messages/UserMessage.svelte` | pendente | 32 | svelte-sonner |
| `src/lib/components/chat/ModelSelector.svelte` | pendente | 7 | svelte-sonner |
| `src/lib/components/chat/ModelSelector/Selector.svelte` | pendente | 21 | svelte-sonner |
| `src/lib/components/chat/Navbar.svelte` | pendente | 11 | svelte-sonner |
| `src/lib/components/chat/Overview.svelte` | migrado | 0 | @xyflow/svelte |
| `src/lib/components/chat/Overview/Flow.svelte` | migrado | 0 | @xyflow/svelte |
| `src/lib/components/chat/Overview/Node.svelte` | migrado | 0 | @xyflow/svelte |
| `src/lib/components/chat/Placeholder.svelte` | pendente | 19 | svelte-sonner |
| `src/lib/components/chat/Settings/About.svelte` | pendente | 2 |  |
| `src/lib/components/chat/Settings/Account.svelte` | pendente | 13 | svelte-sonner |
| `src/lib/components/chat/Settings/Account/UpdatePassword.svelte` | pendente | 2 | svelte-sonner |
| `src/lib/components/chat/Settings/Advanced/AdvancedParams.svelte` | pendente | 31 |  |
| `src/lib/components/chat/Settings/Audio.svelte` | pendente | 6 | svelte-sonner |
| `src/lib/components/chat/Settings/Chats.svelte` | pendente | 12 | svelte-sonner |
| `src/lib/components/chat/Settings/General.svelte` | pendente | 11 | svelte-sonner |
| `src/lib/components/chat/Settings/Interface.svelte` | pendente | 34 | svelte-sonner |
| `src/lib/components/chat/Settings/Personalization.svelte` | pendente | 5 | svelte-sonner |
| `src/lib/components/chat/Settings/Personalization/AddMemoryModal.svelte` | pendente | 5 | svelte-sonner |
| `src/lib/components/chat/Settings/Personalization/EditMemoryModal.svelte` | pendente | 7 | svelte-sonner |
| `src/lib/components/chat/Settings/Personalization/ManageModal.svelte` | pendente | 11 | svelte-sonner |
| `src/lib/components/chat/SettingsModal.svelte` | pendente | 16 | svelte-sonner |
| `src/lib/components/chat/ShareChatModal.svelte` | pendente | 7 | svelte-sonner |
| `src/lib/components/chat/ShortcutsModal.svelte` | pendente | 2 |  |
| `src/lib/components/chat/Suggestions.svelte` | pendente | 9 |  |
| `src/lib/components/chat/TagChatModal.svelte` | pendente | 4 |  |
| `src/lib/components/chat/Tags.svelte` | pendente | 3 | svelte-sonner |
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
| `src/lib/components/layout/Help.svelte` | pendente | 1 |  |
| `src/lib/components/layout/Help/HelpMenu.svelte` | pendente | 5 |  |
| `src/lib/components/layout/Navbar.svelte` | pendente | 11 | svelte-sonner |
| `src/lib/components/layout/Navbar/Menu.svelte` | pendente | 7 | svelte-sonner |
| `src/lib/components/layout/Overlay/AccountPending.svelte` | pendente | 2 |  |
| `src/lib/components/layout/Sidebar.svelte` | pendente | 19 | svelte-sonner |
| `src/lib/components/layout/Sidebar/ArchivedChatsModal.svelte` | pendente | 9 | svelte-sonner |
| `src/lib/components/layout/Sidebar/ChatItem.svelte` | pendente | 24 | svelte-sonner |
| `src/lib/components/layout/Sidebar/ChatMenu.svelte` | pendente | 15 |  |
| `src/lib/components/layout/Sidebar/Folders.svelte` | pendente | 7 |  |
| `src/lib/components/layout/Sidebar/Folders/FolderMenu.svelte` | pendente | 4 |  |
| `src/lib/components/layout/Sidebar/RecursiveFolder.svelte` | pendente | 25 | svelte-sonner |
| `src/lib/components/layout/Sidebar/SearchInput.svelte` | pendente | 16 |  |
| `src/lib/components/layout/Sidebar/UserMenu.svelte` | pendente | 12 |  |
| `src/lib/components/layout/UpdateInfoToast.svelte` | pendente | 4 |  |
| `src/lib/components/NotificationToast.svelte` | pendente | 6 |  |
| `src/lib/components/OnBoarding.svelte` | pendente | 5 |  |
| `src/lib/components/playground/Chat.svelte` | pendente | 11 | svelte-sonner |
| `src/lib/components/playground/Chat/Message.svelte` | pendente | 6 |  |
| `src/lib/components/playground/Chat/Messages.svelte` | pendente | 1 |  |
| `src/lib/components/playground/Completions.svelte` | pendente | 2 | svelte-sonner |
| `src/lib/components/playground/Notes.svelte` | pendente | 3 | svelte-sonner |
| `src/lib/components/workspace/common/AccessControl.svelte` | pendente | 10 |  |
| `src/lib/components/workspace/common/AccessControlModal.svelte` | pendente | 6 |  |
| `src/lib/components/workspace/common/ManifestModal.svelte` | pendente | 6 | svelte-sonner |
| `src/lib/components/workspace/Knowledge.svelte` | pendente | 5 | svelte-sonner |
| `src/lib/components/workspace/Knowledge/CreateKnowledgeBase.svelte` | pendente | 2 | svelte-sonner |
| `src/lib/components/workspace/Knowledge/ItemMenu.svelte` | pendente | 6 |  |
| `src/lib/components/workspace/Knowledge/KnowledgeBase.svelte` | pendente | 17 | paneforge, svelte-sonner |
| `src/lib/components/workspace/Knowledge/KnowledgeBase/AddContentMenu.svelte` | pendente | 5 |  |
| `src/lib/components/workspace/Knowledge/KnowledgeBase/AddTextContentModal.svelte` | pendente | 8 | svelte-sonner |
| `src/lib/components/workspace/Knowledge/KnowledgeBase/Files.svelte` | pendente | 5 |  |
| `src/lib/components/workspace/Models.svelte` | pendente | 5 | svelte-sonner |
| `src/lib/components/workspace/Models/Capabilities.svelte` | pendente | 1 |  |
| `src/lib/components/workspace/Models/Knowledge.svelte` | pendente | 3 |  |
| `src/lib/components/workspace/Models/Knowledge/Selector.svelte` | pendente | 6 |  |
| `src/lib/components/workspace/Models/ModelEditor.svelte` | pendente | 19 | svelte-sonner |
| `src/lib/components/workspace/Models/ModelMenu.svelte` | pendente | 10 |  |
| `src/lib/components/workspace/Prompts.svelte` | pendente | 4 | svelte-sonner |
| `src/lib/components/workspace/Prompts/PromptEditor.svelte` | pendente | 6 | svelte-sonner |
| `src/lib/components/workspace/Prompts/PromptMenu.svelte` | pendente | 7 |  |
| `src/routes/(app)/+layout.svelte` | pendente | 4 | svelte-sonner |
| `src/routes/(app)/admin/+layout.svelte` | pendente | 2 |  |
| `src/routes/(app)/home/+layout.svelte` | pendente | 2 |  |
| `src/routes/(app)/playground/+layout.svelte` | pendente | 2 |  |
| `src/routes/(app)/workspace/+layout.svelte` | pendente | 2 |  |
| `src/routes/(app)/workspace/models/create/+page.svelte` | sem sintaxe legada | 0 | svelte-sonner |
| `src/routes/(app)/workspace/models/edit/+page.svelte` | sem sintaxe legada | 0 | svelte-sonner |
| `src/routes/(app)/workspace/prompts/create/+page.svelte` | sem sintaxe legada | 0 | svelte-sonner |
| `src/routes/(app)/workspace/prompts/edit/+page.svelte` | sem sintaxe legada | 0 | svelte-sonner |
| `src/routes/+layout.svelte` | pendente | 2 | svelte-sonner |
| `src/routes/auth/+page.svelte` | pendente | 8 | svelte-sonner |
| `src/routes/error/+page.svelte` | pendente | 1 |  |
| `src/routes/s/[id]/+page.svelte` | pendente | 3 | svelte-sonner |
