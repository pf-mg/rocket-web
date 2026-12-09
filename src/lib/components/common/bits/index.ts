// Single entry point for bits-ui (v2, Svelte 5) used by the app.
// Components elsewhere import from here instead of 'bits-ui' directly.
import { DropdownMenu as BitsDropdownMenu } from 'bits-ui';

import MenuRoot from './MenuRoot.svelte';
import MenuContent from './MenuContent.svelte';
import MenuSubContent from './MenuSubContent.svelte';

export const DropdownMenu = {
	Root: MenuRoot,
	Trigger: BitsDropdownMenu.Trigger,
	Content: MenuContent,
	Item: BitsDropdownMenu.Item,
	Sub: BitsDropdownMenu.Sub,
	SubTrigger: BitsDropdownMenu.SubTrigger,
	SubContent: MenuSubContent
};

export { Pagination, Select, Switch } from 'bits-ui';
