import { mineRedirect } from '../player-release';

export const dynamic = 'force-dynamic';

export function GET(request: Request): Promise<Response> {
  return mineRedirect(request);
}

export const HEAD = GET;
