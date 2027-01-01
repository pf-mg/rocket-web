// The name people see for a model. The model whose API identifier is `auto` (the Gateway chooses
// the model) reads "Auto" with a capital A. The word is the same in the four languages, so it is
// not a translation key.
//
// The check uses the identifier, never the name, so a model called `my-auto-tuner` keeps its
// name. The identifier itself is never changed: requests, responses, logs and stored settings
// keep `auto`. A caller that only has a name from a server answer passes it as the identifier.

export const AUTO_MODEL_ID = 'auto';
export const AUTO_LABEL = 'Auto';

export type ModelLike = { id?: string | null; name?: string | null };

export function modelLabel(model: ModelLike | null | undefined): string {
	if (!model) return '';
	if (model.id === AUTO_MODEL_ID) return AUTO_LABEL;
	return model.name ?? model.id ?? '';
}
