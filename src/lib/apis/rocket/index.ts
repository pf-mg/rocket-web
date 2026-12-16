import { WEBUI_API_BASE_URL } from '#lib/constants.ts';
import { EMPTY_ORG_BRANDING, parseOrgBranding, type OrgBranding } from '#lib/utils/orgBranding.ts';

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
export const getOrgBranding = async (): Promise<OrgBranding> => {
	try {
		const res = await fetch(`${WEBUI_API_BASE_URL}/rocket/branding`);
		if (!res.ok) return EMPTY_ORG_BRANDING;
		return parseOrgBranding(await res.json());
	} catch {
		return EMPTY_ORG_BRANDING;
	}
};

// Public download of the platform certificate.
export const PLATFORM_CA_URL = `${WEBUI_API_BASE_URL}/rocket/platform-ca.crt`;

// True when the server has a platform certificate to offer (HEAD answers 404 otherwise).
export const hasPlatformCa = async (): Promise<boolean> => {
	try {
		return (await fetch(PLATFORM_CA_URL, { method: 'HEAD' })).ok;
	} catch {
		return false;
	}
};

export const setAllowedDomains = async (token: string, domains: string[]): Promise<string[]> =>
	(await request(token, 'PUT', { domains })).domains;
