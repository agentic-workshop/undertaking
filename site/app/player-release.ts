export const campaign = import.meta.env.VITE_UNDERTAKING_CAMPAIGN === '1';
export const mineFallback = campaign ? '/mine-player/play.html' : '/play.html';
export const tracksMain = import.meta.env.VITE_UNDERTAKING_TRACK_MAIN === '1';
export const rawPlayerRepository =
  'https://raw.githubusercontent.com/agentic-workshop/undertaking';

export function isCommit(value: unknown): value is string {
  return typeof value === 'string' && /^[0-9a-f]{40}$/.test(value);
}

export function playerRedirect(
  request: Request,
  playerPath = '/play.html',
): Response {
  return new Response(null, {
    status: 307,
    headers: {
      Location: playerPath + new URL(request.url).search,
      'Cache-Control': 'private, no-store',
    },
  });
}

export function fetchPlayerSource(
  path: string,
  method = 'GET',
): Promise<Response> {
  return fetch(rawPlayerRepository + path, {
    method,
    cache: 'no-store',
    redirect: 'manual',
    signal: AbortSignal.timeout(5000),
  });
}

async function latestAssetCommit(): Promise<string | undefined> {
  try {
    const response = await fetchPlayerSource(
      '/refs/heads/undertaking-site-builds/release.json',
    );
    if (response.status !== 200) return;
    const release: { source_sha?: unknown; asset_commit?: unknown } | null =
      await response.json();
    if (isCommit(release?.source_sha) && isCommit(release?.asset_commit)) {
      return release.asset_commit;
    }
  } catch {
    // The bundled player is available while the release pointer is unavailable.
  }
}

export async function mineRedirect(request: Request): Promise<Response> {
  const assetCommit = tracksMain ? await latestAssetCommit() : undefined;
  return playerRedirect(
    request,
    assetCommit ? `/releases/${assetCommit}/play.html` : mineFallback,
  );
}
