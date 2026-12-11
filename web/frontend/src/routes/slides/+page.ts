import { redirect } from '@sveltejs/kit';

// On anonshield.org, /slides is the current presentation, served by its own Cloudflare Worker before the request reaches
// this app. This route only answers when it does reach the app (the local image, or the Worker skipped): it sends the
// visitor to the list of presentations. Links to /slides carry data-sveltekit-reload, so the router never takes them here.
export function load() {
  redirect(307, '/apresentacoes');
}
