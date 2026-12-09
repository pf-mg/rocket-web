# Inventário de componentes Svelte (tabela completa)

Gerado por `node scripts/svelte-inventory.mjs --record` em 2026-12-09. Lista os arquivos pendentes, migrados e os que usam bibliotecas Svelte de terceiros. Arquivos sem sintaxe legada e sem biblioteca de terceiros ficam fora da tabela, mas estão no JSON.

Arquivos varridos em `src/`: 326 (290 `.svelte`). Estado: 268 pendentes, 0 migrados, 58 sem sintaxe legada.

| Sintaxe legada | Ocorrências | Arquivos |
| --- | ---: | ---: |
| `export let` | 724 | 232 |
| `export let (module)` | 0 | 0 |
| `$:` | 114 | 77 |
| `on:` | 748 | 153 |
| `<slot` | 42 | 35 |
| `slot=` | 22 | 20 |
| `createEventDispatcher` | 160 | 81 |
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
| `src/lib/components` | 5 | 5 | 0 | 0 | 31 |
| `src/lib/components/admin` | 34 | 34 | 0 | 0 | 248 |
| `src/lib/components/app` | 1 | 1 | 0 | 0 | 2 |
| `src/lib/components/chat` | 62 | 62 | 0 | 0 | 711 |
| `src/lib/components/common` | 34 | 34 | 0 | 0 | 256 |
| `src/lib/components/icons` | 84 | 84 | 0 | 0 | 155 |
| `src/lib/components/layout` | 15 | 15 | 0 | 0 | 196 |
| `src/lib/components/playground` | 5 | 5 | 0 | 0 | 23 |
| `src/lib/components/workspace` | 19 | 19 | 0 | 0 | 162 |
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
| `bits-ui` | 19 |
| `@xyflow/svelte` | 4 |
| `paneforge` | 3 |
| `svelte-confetti` | 1 |

## Por arquivo

| Arquivo | Estado | Legado | Bibliotecas |
| --- | --- | ---: | --- |
| `src/lib/components/AddConnectionModal.svelte` | pendente | 14 | svelte-sonner |
| `src/lib/components/AddFilesPlaceholder.svelte` | pendente | 3 |  |
| `src/lib/components/admin/Evaluations.svelte` | pendente | 2 | svelte-sonner |
| `src/lib/components/admin/Evaluations/FeedbackMenu.svelte` | pendente | 6 | bits-ui |
| `src/lib/components/admin/Evaluations/Feedbacks.svelte` | pendente | 5 | svelte-sonner |
| `src/lib/components/admin/Evaluations/Leaderboard.svelte` | pendente | 1 |  |
| `src/lib/components/admin/Settings.svelte` | pendente | 15 | svelte-sonner |
| `src/lib/components/admin/Settings/Audio.svelte` | pendente | 6 | svelte-sonner |
| `src/lib/components/admin/Settings/Connections.svelte` | pendente | 5 | svelte-sonner |
| `src/lib/components/admin/Settings/Connections/OpenAIConnection.svelte` | pendente | 8 |  |
| `src/lib/components/admin/Settings/Database.svelte` | pendente | 7 | svelte-sonner |
| `src/lib/components/admin/Settings/Documents.svelte` | pendente | 13 | svelte-sonner |
| `src/lib/components/admin/Settings/Evaluations.svelte` | pendente | 7 | svelte-sonner |
| `src/lib/components/admin/Settings/Evaluations/ArenaModelModal.svelte` | pendente | 16 | svelte-sonner |
| `src/lib/components/admin/Settings/Evaluations/Model.svelte` | pendente | 6 |  |
| `src/lib/components/admin/Settings/General.svelte` | pendente | 4 | svelte-sonner |
| `src/lib/components/admin/Settings/Images.svelte` | pendente | 9 | svelte-sonner |
| `src/lib/components/admin/Settings/Interface.svelte` | pendente | 7 | svelte-sonner |
| `src/lib/components/admin/Settings/Models.svelte` | pendente | 9 | svelte-sonner |
| `src/lib/components/admin/Settings/Models/ConfigureModelsModal.svelte` | pendente | 11 | svelte-sonner |
| `src/lib/components/admin/Settings/Models/ModelList.svelte` | pendente | 3 |  |
| `src/lib/components/admin/Settings/Models/ModelMenu.svelte` | pendente | 10 | bits-ui |
| `src/lib/components/admin/Settings/Pipelines.svelte` | pendente | 9 | svelte-sonner |
| `src/lib/components/admin/Settings/WebSearch.svelte` | pendente | 2 | svelte-sonner |
| `src/lib/components/admin/Users.svelte` | pendente | 3 | svelte-sonner |
| `src/lib/components/admin/Users/Groups.svelte` | pendente | 5 | svelte-sonner |
| `src/lib/components/admin/Users/Groups/AddGroupModal.svelte` | pendente | 4 | svelte-sonner |
| `src/lib/components/admin/Users/Groups/Display.svelte` | pendente | 3 |  |
| `src/lib/components/admin/Users/Groups/EditGroupModal.svelte` | pendente | 20 | svelte-sonner |
| `src/lib/components/admin/Users/Groups/GroupItem.svelte` | pendente | 4 | svelte-sonner |
| `src/lib/components/admin/Users/Groups/Permissions.svelte` | pendente | 2 |  |
| `src/lib/components/admin/Users/Groups/Users.svelte` | pendente | 4 |  |
| `src/lib/components/admin/Users/UserList.svelte` | pendente | 16 | svelte-sonner |
| `src/lib/components/admin/Users/UserList/AddUserModal.svelte` | pendente | 9 | svelte-sonner |
| `src/lib/components/admin/Users/UserList/EditUserModal.svelte` | pendente | 7 | svelte-sonner |
| `src/lib/components/admin/Users/UserList/UserChatsModal.svelte` | pendente | 10 | svelte-sonner |
| `src/lib/components/app/AppSidebar.svelte` | pendente | 2 |  |
| `src/lib/components/ChangelogModal.svelte` | pendente | 3 | svelte-confetti |
| `src/lib/components/chat/Artifacts.svelte` | pendente | 12 | svelte-sonner |
| `src/lib/components/chat/Chat.svelte` | pendente | 11 | paneforge, svelte-sonner |
| `src/lib/components/chat/ChatControls.svelte` | pendente | 22 | @xyflow/svelte, paneforge |
| `src/lib/components/chat/ChatPlaceholder.svelte` | pendente | 8 |  |
| `src/lib/components/chat/ContentRenderer/FloatingButtons.svelte` | pendente | 9 | svelte-sonner |
| `src/lib/components/chat/Controls/Controls.svelte` | pendente | 11 |  |
| `src/lib/components/chat/MessageInput.svelte` | pendente | 31 | svelte-sonner |
| `src/lib/components/chat/MessageInput/CallOverlay.svelte` | pendente | 15 | svelte-sonner |
| `src/lib/components/chat/MessageInput/CallOverlay/VideoInputMenu.svelte` | pendente | 8 | bits-ui |
| `src/lib/components/chat/MessageInput/Commands.svelte` | pendente | 11 | svelte-sonner |
| `src/lib/components/chat/MessageInput/Commands/Knowledge.svelte` | pendente | 10 | svelte-sonner |
| `src/lib/components/chat/MessageInput/Commands/Models.svelte` | pendente | 8 |  |
| `src/lib/components/chat/MessageInput/Commands/Prompts.svelte` | pendente | 8 | svelte-sonner |
| `src/lib/components/chat/MessageInput/FilesOverlay.svelte` | pendente | 2 |  |
| `src/lib/components/chat/MessageInput/InputMenu.svelte` | pendente | 15 | bits-ui |
| `src/lib/components/chat/MessageInput/VoiceRecording.svelte` | pendente | 8 | svelte-sonner |
| `src/lib/components/chat/Messages.svelte` | pendente | 23 | svelte-sonner |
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
| `src/lib/components/chat/Messages/RateComment.svelte` | pendente | 12 | svelte-sonner |
| `src/lib/components/chat/Messages/ResponseMessage.svelte` | pendente | 50 | svelte-sonner |
| `src/lib/components/chat/Messages/ResponseMessage/WebSearchResults.svelte` | pendente | 3 |  |
| `src/lib/components/chat/Messages/Skeleton.svelte` | pendente | 1 |  |
| `src/lib/components/chat/Messages/UserMessage.svelte` | pendente | 33 | svelte-sonner |
| `src/lib/components/chat/ModelSelector.svelte` | pendente | 7 | svelte-sonner |
| `src/lib/components/chat/ModelSelector/Selector.svelte` | pendente | 21 | bits-ui, svelte-sonner |
| `src/lib/components/chat/Navbar.svelte` | pendente | 12 | svelte-sonner |
| `src/lib/components/chat/Overview.svelte` | pendente | 8 | @xyflow/svelte |
| `src/lib/components/chat/Overview/Flow.svelte` | pendente | 6 | @xyflow/svelte |
| `src/lib/components/chat/Overview/Node.svelte` | pendente | 2 | @xyflow/svelte |
| `src/lib/components/chat/Placeholder.svelte` | pendente | 19 | svelte-sonner |
| `src/lib/components/chat/Settings/About.svelte` | pendente | 2 |  |
| `src/lib/components/chat/Settings/Account.svelte` | pendente | 13 | svelte-sonner |
| `src/lib/components/chat/Settings/Account/UpdatePassword.svelte` | pendente | 2 | svelte-sonner |
| `src/lib/components/chat/Settings/Advanced/AdvancedParams.svelte` | pendente | 31 |  |
| `src/lib/components/chat/Settings/Audio.svelte` | pendente | 6 | svelte-sonner |
| `src/lib/components/chat/Settings/Chats.svelte` | pendente | 12 | svelte-sonner |
| `src/lib/components/chat/Settings/General.svelte` | pendente | 11 | svelte-sonner |
| `src/lib/components/chat/Settings/Interface.svelte` | pendente | 34 | svelte-sonner |
| `src/lib/components/chat/Settings/Personalization.svelte` | pendente | 6 | svelte-sonner |
| `src/lib/components/chat/Settings/Personalization/AddMemoryModal.svelte` | pendente | 5 | svelte-sonner |
| `src/lib/components/chat/Settings/Personalization/EditMemoryModal.svelte` | pendente | 7 | svelte-sonner |
| `src/lib/components/chat/Settings/Personalization/ManageModal.svelte` | pendente | 13 | svelte-sonner |
| `src/lib/components/chat/SettingsModal.svelte` | pendente | 16 | svelte-sonner |
| `src/lib/components/chat/ShareChatModal.svelte` | pendente | 7 | svelte-sonner |
| `src/lib/components/chat/ShortcutsModal.svelte` | pendente | 2 |  |
| `src/lib/components/chat/Suggestions.svelte` | pendente | 9 |  |
| `src/lib/components/chat/TagChatModal.svelte` | pendente | 6 |  |
| `src/lib/components/chat/Tags.svelte` | pendente | 5 | svelte-sonner |
| `src/lib/components/common/Badge.svelte` | pendente | 2 |  |
| `src/lib/components/common/Banner.svelte` | pendente | 6 |  |
| `src/lib/components/common/Checkbox.svelte` | pendente | 7 |  |
| `src/lib/components/common/CodeEditor.svelte` | pendente | 10 | svelte-sonner |
| `src/lib/components/common/Collapsible.svelte` | pendente | 21 |  |
| `src/lib/components/common/ConfirmDialog.svelte` | pendente | 17 |  |
| `src/lib/components/common/DragGhost.svelte` | pendente | 3 |  |
| `src/lib/components/common/Drawer.svelte` | pendente | 8 |  |
| `src/lib/components/common/Dropdown.svelte` | pendente | 7 | bits-ui |
| `src/lib/components/common/FileItem.svelte` | pendente | 15 |  |
| `src/lib/components/common/FileItemModal.svelte` | pendente | 7 |  |
| `src/lib/components/common/Folder.svelte` | pendente | 17 |  |
| `src/lib/components/common/Image.svelte` | pendente | 6 |  |
| `src/lib/components/common/ImagePreview.svelte` | pendente | 9 |  |
| `src/lib/components/common/Loader.svelte` | pendente | 3 |  |
| `src/lib/components/common/Marquee.svelte` | pendente | 3 |  |
| `src/lib/components/common/Modal.svelte` | pendente | 8 |  |
| `src/lib/components/common/Overlay.svelte` | pendente | 4 |  |
| `src/lib/components/common/Pagination.svelte` | pendente | 4 | bits-ui |
| `src/lib/components/common/RichTextInput.svelte` | pendente | 16 |  |
| `src/lib/components/common/Selector.svelte` | pendente | 9 | bits-ui |
| `src/lib/components/common/SensitiveInput.svelte` | pendente | 8 |  |
| `src/lib/components/common/Sidebar.svelte` | pendente | 7 |  |
| `src/lib/components/common/SlideShow.svelte` | pendente | 5 |  |
| `src/lib/components/common/Spinner.svelte` | pendente | 1 |  |
| `src/lib/components/common/SVGPanZoom.svelte` | pendente | 7 | svelte-sonner |
| `src/lib/components/common/Switch.svelte` | pendente | 4 | bits-ui |
| `src/lib/components/common/Tags.svelte` | pendente | 5 |  |
| `src/lib/components/common/Tags/TagInput.svelte` | pendente | 6 | svelte-sonner |
| `src/lib/components/common/Tags/TagList.svelte` | pendente | 4 |  |
| `src/lib/components/common/Textarea.svelte` | pendente | 7 |  |
| `src/lib/components/common/Tooltip.svelte` | pendente | 10 |  |
| `src/lib/components/common/Valves.svelte` | pendente | 9 |  |
| `src/lib/components/common/WebCredit.svelte` | pendente | 1 |  |
| `src/lib/components/icons/AdjustmentsHorizontal.svelte` | pendente | 2 |  |
| `src/lib/components/icons/ArchiveBox.svelte` | pendente | 2 |  |
| `src/lib/components/icons/ArrowDownTray.svelte` | pendente | 2 |  |
| `src/lib/components/icons/ArrowLeft.svelte` | pendente | 2 |  |
| `src/lib/components/icons/ArrowPath.svelte` | pendente | 2 |  |
| `src/lib/components/icons/ArrowRight.svelte` | pendente | 2 |  |
| `src/lib/components/icons/ArrowRightCircle.svelte` | pendente | 2 |  |
| `src/lib/components/icons/ArrowsPointingOut.svelte` | pendente | 2 |  |
| `src/lib/components/icons/ArrowUpCircle.svelte` | pendente | 2 |  |
| `src/lib/components/icons/BarsArrowUp.svelte` | pendente | 2 |  |
| `src/lib/components/icons/Bolt.svelte` | pendente | 2 |  |
| `src/lib/components/icons/Bookmark.svelte` | pendente | 2 |  |
| `src/lib/components/icons/BookmarkSlash.svelte` | pendente | 2 |  |
| `src/lib/components/icons/BookOpen.svelte` | pendente | 2 |  |
| `src/lib/components/icons/CameraSolid.svelte` | pendente | 1 |  |
| `src/lib/components/icons/ChartBar.svelte` | pendente | 2 |  |
| `src/lib/components/icons/ChatBubble.svelte` | pendente | 2 |  |
| `src/lib/components/icons/ChatBubbleOval.svelte` | pendente | 2 |  |
| `src/lib/components/icons/ChatBubbleOvalEllipsis.svelte` | pendente | 2 |  |
| `src/lib/components/icons/ChatBubbles.svelte` | pendente | 2 |  |
| `src/lib/components/icons/Check.svelte` | pendente | 2 |  |
| `src/lib/components/icons/ChevronDown.svelte` | pendente | 2 |  |
| `src/lib/components/icons/ChevronLeft.svelte` | pendente | 2 |  |
| `src/lib/components/icons/ChevronRight.svelte` | pendente | 2 |  |
| `src/lib/components/icons/ChevronUp.svelte` | pendente | 2 |  |
| `src/lib/components/icons/ChevronUpDown.svelte` | pendente | 2 |  |
| `src/lib/components/icons/Clipboard.svelte` | pendente | 2 |  |
| `src/lib/components/icons/CloudArrowUp.svelte` | pendente | 2 |  |
| `src/lib/components/icons/Cog6.svelte` | pendente | 2 |  |
| `src/lib/components/icons/Cog6Solid.svelte` | pendente | 2 |  |
| `src/lib/components/icons/CommandLine.svelte` | pendente | 2 |  |
| `src/lib/components/icons/CommandLineSolid.svelte` | pendente | 1 |  |
| `src/lib/components/icons/Cube.svelte` | pendente | 2 |  |
| `src/lib/components/icons/Document.svelte` | pendente | 2 |  |
| `src/lib/components/icons/DocumentArrowDown.svelte` | pendente | 2 |  |
| `src/lib/components/icons/DocumentArrowUpSolid.svelte` | pendente | 1 |  |
| `src/lib/components/icons/DocumentChartBar.svelte` | pendente | 2 |  |
| `src/lib/components/icons/DocumentDuplicate.svelte` | pendente | 2 |  |
| `src/lib/components/icons/Download.svelte` | pendente | 2 |  |
| `src/lib/components/icons/EllipsisHorizontal.svelte` | pendente | 2 |  |
| `src/lib/components/icons/EllipsisVertical.svelte` | pendente | 2 |  |
| `src/lib/components/icons/Eye.svelte` | pendente | 2 |  |
| `src/lib/components/icons/EyeSlash.svelte` | pendente | 2 |  |
| `src/lib/components/icons/FaceSmile.svelte` | pendente | 2 |  |
| `src/lib/components/icons/FloppyDisk.svelte` | pendente | 2 |  |
| `src/lib/components/icons/FolderOpen.svelte` | pendente | 2 |  |
| `src/lib/components/icons/GarbageBin.svelte` | pendente | 2 |  |
| `src/lib/components/icons/GlobeAlt.svelte` | pendente | 2 |  |
| `src/lib/components/icons/GlobeAltSolid.svelte` | pendente | 1 |  |
| `src/lib/components/icons/Headphone.svelte` | pendente | 2 |  |
| `src/lib/components/icons/Heart.svelte` | pendente | 2 |  |
| `src/lib/components/icons/Home.svelte` | pendente | 2 |  |
| `src/lib/components/icons/Info.svelte` | pendente | 2 |  |
| `src/lib/components/icons/Keyboard.svelte` | pendente | 2 |  |
| `src/lib/components/icons/Lifebuoy.svelte` | pendente | 2 |  |
| `src/lib/components/icons/LightBlub.svelte` | pendente | 2 |  |
| `src/lib/components/icons/Link.svelte` | pendente | 1 |  |
| `src/lib/components/icons/LockClosed.svelte` | pendente | 2 |  |
| `src/lib/components/icons/MagnifyingGlass.svelte` | pendente | 2 |  |
| `src/lib/components/icons/Map.svelte` | pendente | 2 |  |
| `src/lib/components/icons/MenuLines.svelte` | pendente | 2 |  |
| `src/lib/components/icons/Merge.svelte` | pendente | 2 |  |
| `src/lib/components/icons/Mic.svelte` | pendente | 1 |  |
| `src/lib/components/icons/Minus.svelte` | pendente | 2 |  |
| `src/lib/components/icons/Pencil.svelte` | pendente | 2 |  |
| `src/lib/components/icons/PencilSolid.svelte` | pendente | 2 |  |
| `src/lib/components/icons/PencilSquare.svelte` | pendente | 2 |  |
| `src/lib/components/icons/Photo.svelte` | pendente | 2 |  |
| `src/lib/components/icons/PhotoSolid.svelte` | pendente | 1 |  |
| `src/lib/components/icons/Plus.svelte` | pendente | 2 |  |
| `src/lib/components/icons/QuestionMarkCircle.svelte` | pendente | 2 |  |
| `src/lib/components/icons/Reset.svelte` | pendente | 2 |  |
| `src/lib/components/icons/Search.svelte` | pendente | 2 |  |
| `src/lib/components/icons/Share.svelte` | pendente | 1 |  |
| `src/lib/components/icons/Sparkles.svelte` | pendente | 2 |  |
| `src/lib/components/icons/SparklesSolid.svelte` | pendente | 2 |  |
| `src/lib/components/icons/Star.svelte` | pendente | 2 |  |
| `src/lib/components/icons/User.svelte` | pendente | 1 |  |
| `src/lib/components/icons/UserCircleSolid.svelte` | pendente | 1 |  |
| `src/lib/components/icons/UserPlusSolid.svelte` | pendente | 1 |  |
| `src/lib/components/icons/UsersSolid.svelte` | pendente | 1 |  |
| `src/lib/components/icons/Wrench.svelte` | pendente | 2 |  |
| `src/lib/components/icons/WrenchSolid.svelte` | pendente | 1 |  |
| `src/lib/components/icons/XMark.svelte` | pendente | 2 |  |
| `src/lib/components/layout/Help.svelte` | pendente | 1 |  |
| `src/lib/components/layout/Help/HelpMenu.svelte` | pendente | 8 | bits-ui |
| `src/lib/components/layout/Navbar.svelte` | pendente | 11 | svelte-sonner |
| `src/lib/components/layout/Navbar/Menu.svelte` | pendente | 16 | bits-ui, svelte-sonner |
| `src/lib/components/layout/Overlay/AccountPending.svelte` | pendente | 2 |  |
| `src/lib/components/layout/Sidebar.svelte` | pendente | 25 | svelte-sonner |
| `src/lib/components/layout/Sidebar/ArchivedChatsModal.svelte` | pendente | 10 | svelte-sonner |
| `src/lib/components/layout/Sidebar/ChatItem.svelte` | pendente | 25 | svelte-sonner |
| `src/lib/components/layout/Sidebar/ChatMenu.svelte` | pendente | 25 | bits-ui |
| `src/lib/components/layout/Sidebar/Folders.svelte` | pendente | 7 |  |
| `src/lib/components/layout/Sidebar/Folders/FolderMenu.svelte` | pendente | 8 | bits-ui |
| `src/lib/components/layout/Sidebar/RecursiveFolder.svelte` | pendente | 26 | svelte-sonner |
| `src/lib/components/layout/Sidebar/SearchInput.svelte` | pendente | 16 |  |
| `src/lib/components/layout/Sidebar/UserMenu.svelte` | pendente | 12 | bits-ui |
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
| `src/lib/components/workspace/Knowledge.svelte` | pendente | 6 | svelte-sonner |
| `src/lib/components/workspace/Knowledge/CreateKnowledgeBase.svelte` | pendente | 2 | svelte-sonner |
| `src/lib/components/workspace/Knowledge/ItemMenu.svelte` | pendente | 8 | bits-ui |
| `src/lib/components/workspace/Knowledge/KnowledgeBase.svelte` | pendente | 19 | paneforge, svelte-sonner |
| `src/lib/components/workspace/Knowledge/KnowledgeBase/AddContentMenu.svelte` | pendente | 10 | bits-ui |
| `src/lib/components/workspace/Knowledge/KnowledgeBase/AddTextContentModal.svelte` | pendente | 8 | svelte-sonner |
| `src/lib/components/workspace/Knowledge/KnowledgeBase/Files.svelte` | pendente | 7 |  |
| `src/lib/components/workspace/Models.svelte` | pendente | 7 | svelte-sonner |
| `src/lib/components/workspace/Models/Capabilities.svelte` | pendente | 2 |  |
| `src/lib/components/workspace/Models/Knowledge.svelte` | pendente | 4 |  |
| `src/lib/components/workspace/Models/Knowledge/Selector.svelte` | pendente | 8 | bits-ui |
| `src/lib/components/workspace/Models/ModelEditor.svelte` | pendente | 21 | svelte-sonner |
| `src/lib/components/workspace/Models/ModelMenu.svelte` | pendente | 15 | bits-ui |
| `src/lib/components/workspace/Prompts.svelte` | pendente | 5 | svelte-sonner |
| `src/lib/components/workspace/Prompts/PromptEditor.svelte` | pendente | 6 | svelte-sonner |
| `src/lib/components/workspace/Prompts/PromptMenu.svelte` | pendente | 12 | bits-ui |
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
