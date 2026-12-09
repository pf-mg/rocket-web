import { WEBUI_API_BASE_URL } from '#lib/constants.ts';

// Rocket-specific admin API (not part of the upstream Base_Version).

const request = async (token: string, method: 'GET' | 'PUT', body?: object) => {
	let error = null;

	const res = await fetch(`${WEBUI_API_BASE_URL}/rocket/allowed-domains`, {
		method,
		headers: {
			'Content-Type': 'application/json',
			Authorization: `Bearer ${token}`
		},
		body: body ? JSON.stringify(body) : undefined
	})
		.then(async (res) => {
			if (!res.ok) throw await res.json();
			return res.json();
		})
		.catch((err) => {
			console.log(err);
			error = err.detail ?? err;
			return null;
		});

	if (error) {
		throw error;
	}

	return res;
};

export const getAllowedDomains = async (token: string): Promise<string[]> =>
	(await request(token, 'GET')).domains;

// Optional organization branding (public, no token). Empty list when not configured.
export const getOrgSlides = async (): Promise<string[]> => {
try {
const res = await fetch(`${WEBUI_API_BASE_URL}/rocket/branding`);
if (!res.ok) return [];
const data = await res.json();
return Array.isArray(data?.slides) ? data.slides : [];
} catch {
return [];
}
};

export const setAllowedDomains = async (token: string, domains: string[]): Promise<string[]> =>
	(await request(token, 'PUT', { domains })).domains;
