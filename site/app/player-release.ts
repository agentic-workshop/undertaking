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
