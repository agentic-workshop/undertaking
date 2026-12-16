import {
  fetchPlayerSource,
  isCommit,
  mineFallback,
  playerRedirect,
  tracksMain,
} from '../../../player-release';

const assetTypes = new Map([
  ['css', 'text/css; charset=utf-8'],
  ['gbc', 'application/octet-stream'],
  ['html', 'text/html; charset=utf-8'],
  ['js', 'text/javascript; charset=utf-8'],
  ['json', 'application/json'],
  ['md', 'text/plain; charset=utf-8'],
  ['txt', 'text/plain; charset=utf-8'],
  ['wasm', 'application/wasm'],
]);

function playerAssetType(segments: string[]): string | undefined {
  if (
    !segments.length ||
    !segments.every((segment) => /^[a-zA-Z0-9][a-zA-Z0-9._-]*$/.test(segment))
  ) {
    return;
  }
  if (segments.length > 1 && segments[0] !== 'js' && segments[0] !== 'css')
    return;
  const file = segments[segments.length - 1];
  const extension = file.slice(file.lastIndexOf('.') + 1);
  return extension === file ? undefined : assetTypes.get(extension);
}

function unavailable(status: number): Response {
  return new Response(null, {
    status,
    headers: { 'Cache-Control': 'private, no-store' },
  });
}

export async function GET(
  request: Request,
  { params }: { params: Promise<{ commit: string; asset: string[] }> },
): Promise<Response> {
  const { commit, asset } = await params;
  const contentType = playerAssetType(asset);
  if (!tracksMain || !isCommit(commit) || !contentType) return unavailable(404);

  const path = asset.join('/');
  try {
    const upstream = await fetchPlayerSource(
      `/${commit}/player/${path}`,
      request.method,
    );
    if (upstream.status === 200) {
      return new Response(upstream.body, {
        headers: {
          'Content-Type': contentType,
          'Cache-Control': 'private, max-age=31536000, immutable',
          'X-Content-Type-Options': 'nosniff',
        },
      });
    }
    if (upstream.status === 404 && path !== 'play.html')
      return unavailable(404);
  } catch {
    // The entry page can fall back without mixing assets from two releases.
  }
  return path === 'play.html'
    ? playerRedirect(request, mineFallback)
    : unavailable(502);
}

export const HEAD = GET;
