import { campaign, mineRedirect, playerRedirect } from './player-release';

export const dynamic = 'force-dynamic';

// The campaign is a reviewed, self-contained player. Only the introductory
// mine follows the versioned asset pointer generated on pushes to main.
export async function GET(request: Request): Promise<Response> {
  return campaign ? playerRedirect(request) : mineRedirect(request);
}

export const HEAD = GET;
