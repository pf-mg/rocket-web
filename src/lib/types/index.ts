export type Banner = {
	id: string;
	type: string;
	title?: string;
	content: string;
	url?: string;
	dismissible?: boolean;
	timestamp: number;
};

export enum TTS_RESPONSE_SPLIT {
	PUNCTUATION = 'punctuation',
	PARAGRAPHS = 'paragraphs',
	NONE = 'none'
}

// Shared, deliberately loose shapes for API payloads. The backend contract is
// large, so only the fields the UI relies on are listed; the index signature
// keeps access to the rest.
export type Message = {
id?: string;
role?: string;
content?: any;
parentId?: string | null;
childrenIds?: string[];
timestamp?: number;
[key: string]: any;
};

export type Chat = {
id?: string;
title?: string;
chat?: any;
updated_at?: number;
created_at?: number;
[key: string]: any;
};

export type Model = {
id?: string;
name?: string;
info?: any;
[key: string]: any;
};

export type FileItem = {
id?: string;
name?: string;
type?: string;
[key: string]: any;
};

export type Knowledge = {
id?: string;
name?: string;
description?: string;
[key: string]: any;
};

export type Prompt = {
command?: string;
title?: string;
content?: string;
[key: string]: any;
};

export type User = {
id?: string;
name?: string;
email?: string;
role?: string;
[key: string]: any;
};

export type Group = {
id?: string;
name?: string;
user_ids?: string[];
[key: string]: any;
};

export type Tag = {
id?: string;
name?: string;
[key: string]: any;
};

export type Memory = {
id?: string;
content?: string;
[key: string]: any;
};

export type Folder = {
id?: string;
name?: string;
[key: string]: any;
};
