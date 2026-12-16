<script lang="ts">
	import { getI18n } from '#lib/i18n/context.ts';
	import { toast } from 'svelte-sonner';

	import { onMount, getContext, tick } from 'svelte';
	import { goto } from '$app/navigation';
	import { page } from '$app/state';

	import { getBackendConfig } from '#lib/apis/index.ts';
	import { getSessionUser, userSignIn, userSignUp } from '#lib/apis/auths/index.ts';

	import { WEBUI_API_BASE_URL, WEBUI_BASE_URL } from '#lib/constants.ts';
	import { WEBUI_NAME, config, user, socket, orgBranding } from '#lib/stores/index.ts';

	import { generateInitialsImage, canvasPixelTest } from '#lib/utils/index.ts';

	import Spinner from '#lib/components/common/Spinner.svelte';
	import OnBoarding from '#lib/components/OnBoarding.svelte';
	import WebCredit from '#lib/components/common/WebCredit.svelte';
	import SlideShow from '#lib/components/common/SlideShow.svelte';
	import OrgLogo from '#lib/components/common/OrgLogo.svelte';
	import { brandTitle } from '#lib/utils/orgBranding.ts';
	import { getLanguages, changeLanguage } from '#lib/i18n/index.ts';
	import { hasPlatformCa, PLATFORM_CA_URL } from '#lib/apis/rocket/index.ts';

	const i18n = getI18n();

	let loaded = $state(false);
	let platformCa = $state(false);

	let mode = $state('signin');

	let name = $state('');
	let email = $state('');
	let password = $state('');


	// Rocket: login failures are shown in the interface language. The known backend
	// messages (backend/open_webui/constants.py) are i18n keys; anything else (network
	// error, unexpected text) falls back to a generic message.
	const LOGIN_FAILURE_FALLBACK = 'Could not sign in. Please try again.';
	const LOGIN_FAILURE_MESSAGES = new Set([
		'This e-mail does not match the e-mail of your identity provider. Check it and try again.',
		'This e-mail is already registered. Sign in with the existing account.',
		'Your session expired or the token is invalid. Sign in again.',
		'Could not sign in. Check your credentials and try again. If the problem continues, contact the administrator.',
		'The e-mail format is invalid. Use a valid address (for example, name@example.com).',
		'The password is incorrect. Check it and try again.',
		'Your provider did not send the trusted header. Contact the administrator.',
		'You do not have permission to access this resource. Contact the administrator.'
	]);
	const loginFailureMessage = (error: any) => {
		const text = typeof error === 'string' ? error : (error?.detail ?? error?.message ?? '');
		return $i18n.t(
			typeof text === 'string' && LOGIN_FAILURE_MESSAGES.has(text) ? text : LOGIN_FAILURE_FALLBACK
		);
	};

	const querystringValue = (key: any) => {
		const querystring = window.location.search;
		const urlParams = new URLSearchParams(querystring);
		return urlParams.get(key);
	};

	const setSessionUser = async (sessionUser: any) => {
		if (sessionUser) {
			console.log(sessionUser);
			toast.success($i18n.t(`You're now logged in.`));
			if (sessionUser.token) {
				localStorage.token = sessionUser.token;
			}

			$socket!.emit('user-join', { auth: { token: sessionUser.token } });
			await user.set(sessionUser);
			await config.set(await getBackendConfig());

			const redirectPath = querystringValue('redirect') || '/';
			goto(redirectPath);
		}
	};

	const signInHandler = async () => {
		const sessionUser = await userSignIn(email, password).catch((error) => {
			toast.error(loginFailureMessage(error));
			return null;
		});

		await setSessionUser(sessionUser);
	};

	const signUpHandler = async () => {
		const sessionUser = await userSignUp(name, email, password, generateInitialsImage(name)).catch(
			(error) => {
				toast.error(loginFailureMessage(error));
				return null;
			}
		);

		await setSessionUser(sessionUser);
	};

	const submitHandler = async () => {
		if (mode === 'signin') {
			await signInHandler();
		} else {
			await signUpHandler();
		}
	};

	const checkOauthCallback = async () => {
		if (!page.url.hash) {
			return;
		}
		const hash = page.url.hash.substring(1);
		if (!hash) {
			return;
		}
		const params = new URLSearchParams(hash);
		const token = params.get('token');
		if (!token) {
			return;
		}
		const sessionUser = await getSessionUser(token).catch((error) => {
			toast.error(loginFailureMessage(error));
			return null;
		});
		if (!sessionUser) {
			return;
		}
		localStorage.token = token;
		await setSessionUser(sessionUser);
	};

	let onboarding = false;
	const orgSlides = $derived($orgBranding.slides);
	let intro = $state(false);
	let languages = $state<any[]>([]);

	async function setLogoImage() {
		await tick();
		const logo = document.getElementById('logo');

		if (logo) {
			const isDarkMode = document.documentElement.classList.contains('dark');

			if (isDarkMode) {
				const darkImage = new Image();
				darkImage.src = '/static/favicon-dark.png';

				darkImage.onload = () => {
					(logo as any).src = '/static/favicon-dark.png';
					logo.style.filter = ''; // Ensure no inversion is applied if favicon-dark.png exists
				};

				darkImage.onerror = () => {
					logo.style.filter = 'invert(1)'; // Invert image if favicon-dark.png is missing
				};
			}
		}
	}

	onMount(async () => {
		if ($user !== undefined) {
			const redirectPath = querystringValue('redirect') || '/';
			goto(redirectPath);
		}
		await checkOauthCallback();

		loaded = true;
		hasPlatformCa().then((found) => (platformCa = found));
		setLogoImage();
		getLanguages().then((l) => (languages = l));

		if (($config?.features.auth_trusted_header ?? false) || $config?.features.auth === false) {
			await signInHandler();
} else if ($user === undefined && !window.location.hash.includes('token=')) {
// Rocket: intro (phrase + continue) before the sign-in panel.
intro = true;
}
	});
</script>

<svelte:head>
	<title>
		{`${$WEBUI_NAME}`}
	</title>
</svelte:head>

<OnBoarding show={intro} hasSlides={orgSlides.length > 0} oncontinue={() => (intro = false)} />

<div class="w-full h-screen max-h-[100dvh] text-white relative">
	<div class="w-full h-full absolute top-0 left-0 bg-white dark:bg-black"></div>
{#if orgSlides.length}
<!-- Rocket: organization slides play once, then the dark sign-in screen fades in
     over the last image, which stays faintly visible in the background. -->
<SlideShow slides={orgSlides} once duration={1000} />
<div
class="w-full h-full absolute top-0 left-0 bg-black transition-opacity duration-700"
style="opacity: {intro ? 0.25 : 0.86};"
></div>
{/if}

	<div class="w-full absolute top-0 left-0 right-0 h-8 drag-region"></div>

	{#if loaded}
		<div class="fixed m-10 z-50">
			<div class="flex space-x-2">
				<div class=" self-center">
					<img
						id="logo"
						crossorigin="anonymous"
						src="{WEBUI_BASE_URL}/static/splash.png"
						class=" w-6 rounded-full"
						alt="logo"
					/>
				</div>
			</div>
		</div>

<!-- Rocket: language selector on the sign-in screen (saved only when changed). -->
<div
class="fixed top-0 right-0 m-6 z-[70]"
style="opacity: 1;"
>
<label class="sr-only" for="rocket-login-lang">{$i18n.t('Language')}</label>
<select
id="rocket-login-lang"
class="text-xs rounded-lg px-2 py-1.5 outline-hidden {orgSlides.length
? 'bg-white/10 text-gray-100'
: 'bg-gray-700/5 dark:bg-gray-100/10 text-gray-800 dark:text-gray-200'}"
				value={$i18n.language}
				onchange={(e) => changeLanguage(e.currentTarget.value, true)}
>
{#each languages as language}
<option class="text-black" value={language['code']}>{language['title']}</option>
{/each}
</select>
</div>

<div
class="fixed bg-transparent min-h-screen w-full flex justify-center font-primary z-50 text-black dark:text-white transition-opacity duration-700 {orgSlides.length
? 'dark text-white'
: ''}"
style="opacity: {intro ? 0 : 1}; pointer-events: {intro ? 'none' : 'auto'};"
>
<div class="w-full sm:max-w-md px-10 min-h-screen flex flex-col text-center">
				{#if ($config?.features.auth_trusted_header ?? false) || $config?.features.auth === false}
					<div class=" my-auto pb-10 w-full">
						<div
							class="flex items-center justify-center gap-3 text-xl sm:text-2xl text-center font-semibold dark:text-gray-200"
						>
							<div>
								{$i18n.t('Signing in to {{WEBUI_NAME}}', { WEBUI_NAME: $WEBUI_NAME })}
							</div>

							<div>
								<Spinner />
							</div>
						</div>
					</div>
				{:else}
					<div class="  my-auto pb-10 w-full dark:text-gray-100">
						<form
							class=" flex flex-col justify-center"
							onsubmit={(e) => {
								e.preventDefault();
								submitHandler();
							}}
						>
<div class="mb-1">
<!-- Rocket: brand logo in evidence above the title. -->
<div class="flex justify-center mb-6">
{#if orgSlides.length}
<img src="{WEBUI_BASE_URL}/static/logo-vertical-dark.svg" alt="Rocket" class="h-28 w-auto" />
{:else}
<img src="{WEBUI_BASE_URL}/static/logo-vertical-light.svg" alt="Rocket" class="h-28 w-auto dark:hidden" />
<img src="{WEBUI_BASE_URL}/static/logo-vertical-dark.svg" alt="Rocket" class="h-28 w-auto hidden dark:block" />
{/if}
</div>
<!-- Rocket: the organization identity is shown together with Rocket, never instead of it. -->
{#if $orgBranding.displayName || $orgBranding.logos.light || $orgBranding.logos.dark}
<div id="org-identity" class="flex flex-col items-center gap-2 mb-6 -mt-2">
<OrgLogo className="h-10 w-auto max-w-[200px] object-contain" />
{#if $orgBranding.displayName}
<div class="text-sm font-medium text-gray-600 dark:text-gray-300">{brandTitle($orgBranding.displayName)}</div>
{/if}
</div>
{/if}
<div class="rocket-title text-2xl font-medium">
									{#if $config?.onboarding ?? false}
										{$i18n.t(`Get started with {{WEBUI_NAME}}`, { WEBUI_NAME: $WEBUI_NAME })}
									{:else if mode === 'signin'}
										{$i18n.t(`Sign in to {{WEBUI_NAME}}`, { WEBUI_NAME: $WEBUI_NAME })}
									{:else}
										{$i18n.t(`Sign up to {{WEBUI_NAME}}`, { WEBUI_NAME: $WEBUI_NAME })}
									{/if}
								</div>

								{#if $config?.onboarding ?? false}
									<div class=" mt-1 text-xs font-medium text-gray-500">
										ⓘ {$WEBUI_NAME}
										{$i18n.t(
											'does not make any external connections, and your data stays securely on your locally hosted server.'
										)}
									</div>
								{/if}
							</div>

							{#if $config?.features.enable_login_form}
								<div class="flex flex-col mt-4">
									{#if mode === 'signup'}
										<div class="mb-2">
											<div class=" text-sm font-medium text-left mb-1">{$i18n.t('Name')}</div>
											<input
												bind:value={name}
												type="text"
												class="my-0.5 w-full text-sm outline-hidden bg-transparent"
												autocomplete="name"
												placeholder={$i18n.t('Enter Your Full Name')}
												required
											/>
										</div>
									{/if}

									<div class="mb-2">
										<div class=" text-sm font-medium text-left mb-1">{$i18n.t('Email')}</div>
										<input
											bind:value={email}
											type="email"
											class="my-0.5 w-full text-sm outline-hidden bg-transparent"
											autocomplete="email"
											name="email"
											placeholder={$i18n.t('Enter Your Email')}
											required
										/>
									</div>

									<div>
										<div class=" text-sm font-medium text-left mb-1">{$i18n.t('Password')}</div>

										<input
											bind:value={password}
											type="password"
											class="my-0.5 w-full text-sm outline-hidden bg-transparent"
											placeholder={$i18n.t('Enter Your Password')}
											autocomplete="current-password"
											name="current-password"
											required
										/>
									</div>
								</div>
							{/if}
							<div class="mt-5">
								{#if $config?.features.enable_login_form}
										<button
											class="bg-gray-700/5 hover:bg-gray-700/10 dark:bg-gray-100/5 dark:hover:bg-gray-100/10 dark:text-gray-300 dark:hover:text-white transition w-full rounded-full font-medium text-sm py-2.5"
											type="submit"
										>
											{mode === 'signin'
												? $i18n.t('Sign in')
												: ($config?.onboarding ?? false)
													? $i18n.t('Create Admin Account')
													: $i18n.t('Create Account')}
										</button>

										{#if $config?.features.enable_signup && !($config?.onboarding ?? false)}
											<div class=" mt-4 text-sm text-center">
												{mode === 'signin'
													? $i18n.t("Don't have an account?")
													: $i18n.t('Already have an account?')}

												<button
													class=" font-medium underline"
													type="button"
													onclick={() => {
														if (mode === 'signin') {
															mode = 'signup';
														} else {
															mode = 'signin';
														}
													}}
												>
													{mode === 'signin' ? $i18n.t('Sign up') : $i18n.t('Sign in')}
												</button>
											</div>
										{/if}
								{/if}
							</div>
						</form>

						{#if Object.keys($config?.oauth?.providers ?? {}).length > 0}
							<div class="inline-flex items-center justify-center w-full">
								<hr class="w-32 h-px my-4 border-0 dark:bg-gray-100/10 bg-gray-700/10" />
								{#if $config?.features.enable_login_form}
									<span
										class="px-3 text-sm font-medium text-gray-900 dark:text-white bg-transparent"
										>{$i18n.t('or')}</span
									>
								{/if}

								<hr class="w-32 h-px my-4 border-0 dark:bg-gray-100/10 bg-gray-700/10" />
							</div>
							<div class="flex flex-col space-y-2">
								{#if $config?.oauth?.providers?.google}
									<button
										class="flex justify-center items-center bg-gray-700/5 hover:bg-gray-700/10 dark:bg-gray-100/5 dark:hover:bg-gray-100/10 dark:text-gray-300 dark:hover:text-white transition w-full rounded-full font-medium text-sm py-2.5"
										onclick={() => {
											window.location.href = `${WEBUI_BASE_URL}/oauth/google/login`;
										}}
									>
										<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48" class="size-6 mr-3">
											<path
												fill="#EA4335"
												d="M24 9.5c3.54 0 6.71 1.22 9.21 3.6l6.85-6.85C35.9 2.38 30.47 0 24 0 14.62 0 6.51 5.38 2.56 13.22l7.98 6.19C12.43 13.72 17.74 9.5 24 9.5z"
											/><path
												fill="#4285F4"
												d="M46.98 24.55c0-1.57-.15-3.09-.38-4.55H24v9.02h12.94c-.58 2.96-2.26 5.48-4.78 7.18l7.73 6c4.51-4.18 7.09-10.36 7.09-17.65z"
											/><path
												fill="#FBBC05"
												d="M10.53 28.59c-.48-1.45-.76-2.99-.76-4.59s.27-3.14.76-4.59l-7.98-6.19C.92 16.46 0 20.12 0 24c0 3.88.92 7.54 2.56 10.78l7.97-6.19z"
											/><path
												fill="#34A853"
												d="M24 48c6.48 0 11.93-2.13 15.89-5.81l-7.73-6c-2.15 1.45-4.92 2.3-8.16 2.3-6.26 0-11.57-4.22-13.47-9.91l-7.98 6.19C6.51 42.62 14.62 48 24 48z"
											/><path fill="none" d="M0 0h48v48H0z" />
										</svg>
										<span>{$i18n.t('Continue with {{provider}}', { provider: 'Google' })}</span>
									</button>
								{/if}
								{#if $config?.oauth?.providers?.microsoft}
									<button
										class="flex justify-center items-center bg-gray-700/5 hover:bg-gray-700/10 dark:bg-gray-100/5 dark:hover:bg-gray-100/10 dark:text-gray-300 dark:hover:text-white transition w-full rounded-full font-medium text-sm py-2.5"
										onclick={() => {
											window.location.href = `${WEBUI_BASE_URL}/oauth/microsoft/login`;
										}}
									>
										<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 21 21" class="size-6 mr-3">
											<rect x="1" y="1" width="9" height="9" fill="#f25022" /><rect
												x="1"
												y="11"
												width="9"
												height="9"
												fill="#00a4ef"
											/><rect x="11" y="1" width="9" height="9" fill="#7fba00" /><rect
												x="11"
												y="11"
												width="9"
												height="9"
												fill="#ffb900"
											/>
										</svg>
										<span>{$i18n.t('Continue with {{provider}}', { provider: 'Microsoft' })}</span>
									</button>
								{/if}
								{#if $config?.oauth?.providers?.github}
									<button
										class="flex justify-center items-center bg-gray-700/5 hover:bg-gray-700/10 dark:bg-gray-100/5 dark:hover:bg-gray-100/10 dark:text-gray-300 dark:hover:text-white transition w-full rounded-full font-medium text-sm py-2.5"
										onclick={() => {
											window.location.href = `${WEBUI_BASE_URL}/oauth/github/login`;
										}}
									>
										<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" class="size-6 mr-3">
											<path
												fill="currentColor"
												d="M12 0C5.37 0 0 5.37 0 12c0 5.31 3.435 9.795 8.205 11.385.6.105.825-.255.825-.57 0-.285-.015-1.23-.015-2.235-3.015.555-3.795-.735-4.035-1.41-.135-.345-.72-1.41-1.23-1.695-.42-.225-1.02-.78-.015-.795.945-.015 1.62.87 1.845 1.23 1.08 1.815 2.805 1.305 3.495.99.105-.78.42-1.305.765-1.605-2.67-.3-5.46-1.335-5.46-5.925 0-1.305.465-2.385 1.23-3.225-.12-.3-.54-1.53.12-3.18 0 0 1.005-.315 3.3 1.23.96-.27 1.98-.405 3-.405s2.04.135 3 .405c2.295-1.56 3.3-1.23 3.3-1.23.66 1.65.24 2.88.12 3.18.765.84 1.23 1.92 1.23 3.225 0 4.605-2.805 5.625-5.475 5.925.435.375.81 1.095.81 2.22 0 1.605-.015 2.895-.015 3.3 0 .315.225.69.825.57C20.565 21.795 24 17.31 24 12c0-6.63-5.37-12-12-12z"
											/>
										</svg>
										<span>{$i18n.t('Continue with {{provider}}', { provider: 'GitHub' })}</span>
									</button>
								{/if}
								{#if $config?.oauth?.providers?.oidc}
									<button
										class="flex justify-center items-center bg-gray-700/5 hover:bg-gray-700/10 dark:bg-gray-100/5 dark:hover:bg-gray-100/10 dark:text-gray-300 dark:hover:text-white transition w-full rounded-full font-medium text-sm py-2.5"
										onclick={() => {
											window.location.href = `${WEBUI_BASE_URL}/oauth/oidc/login`;
										}}
									>
										<svg
											xmlns="http://www.w3.org/2000/svg"
											fill="none"
											viewBox="0 0 24 24"
											stroke-width="1.5"
											stroke="currentColor"
											class="size-6 mr-3"
										>
											<path
												stroke-linecap="round"
												stroke-linejoin="round"
												d="M15.75 5.25a3 3 0 0 1 3 3m3 0a6 6 0 0 1-7.029 5.912c-.563-.097-1.159.026-1.563.43L10.5 17.25H8.25v2.25H6v2.25H2.25v-2.818c0-.597.237-1.17.659-1.591l6.499-6.499c.404-.404.527-1 .43-1.563A6 6 0 1 1 21.75 8.25Z"
											/>
										</svg>

										<span
											>{$i18n.t('Continue with {{provider}}', {
												provider: $config?.oauth?.providers?.oidc ?? 'SSO'
											})}</span
										>
									</button>
								{/if}
							</div>
						{/if}

						{#if platformCa}
							<details class="mt-6 text-sm text-left text-gray-600 dark:text-gray-300">
								<summary class="cursor-pointer font-medium">
									{$i18n.t('Install the platform certificate')}
								</summary>
								<div class="mt-2 space-y-2">
									<p>
										{$i18n.t(
											'If your browser warns that the connection is not private, install the platform certificate once and restart the browser.'
										)}
									</p>
									<a
										class="inline-block underline font-medium"
										href={PLATFORM_CA_URL}
										download="platform-ca.crt"
									>
										{$i18n.t('Download the platform certificate')}
									</a>
									<ul class="list-disc pl-5 space-y-1">
										<li>
											{$i18n.t(
												'Windows: open the file, choose Install Certificate, select Current User, then place it in Trusted Root Certification Authorities.'
											)}
										</li>
										<li>
											{$i18n.t(
												'macOS: open the file with Keychain Access, add it to the login keychain, then set Trust to Always Trust.'
											)}
										</li>
										<li>
											{$i18n.t(
												'Linux: copy the file to /usr/local/share/ca-certificates and run sudo update-ca-certificates. In Firefox, import it under Privacy & Security, Certificates.'
											)}
										</li>
									</ul>
								</div>
							</details>
						{/if}
					</div>
				{/if}
				<div class="pb-6">
					<WebCredit />
				</div>
			</div>
		</div>
	{/if}
</div>
