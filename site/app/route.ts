import {
  fetchPlayerSource,
  isCommit,
  playerRedirect,
  tracksMain,
} from './player-release';

export const dynamic = 'force-dynamic';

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

export async function GET(request: Request): Promise<Response> {
  const assetCommit = tracksMain ? await latestAssetCommit() : undefined;
  return playerRedirect(
    request,
    assetCommit ? `/releases/${assetCommit}/play.html` : undefined,
  );
}

export const HEAD = GET;
