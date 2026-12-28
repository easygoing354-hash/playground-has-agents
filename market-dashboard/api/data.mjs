import { SOURCES, loadSource } from "../lib/sources.mjs";

// Vercel keeps a good answer for 12 hours, and falls back to it for up to 30 days if the agency is down.
const KEEP = "public, max-age=0, s-maxage=43200, stale-if-error=2592000";

export async function GET(request) {
  const { search } = new URL(request.url);
  const name = search.replace("?source=", "");
  // Only the exact addresses the page uses: anything else would dodge the cache and use up the agencies' limits.
  if (!Object.hasOwn(SOURCES, name) || search !== `?source=${name}`) {
    return Response.json({ error: "Unknown source" }, { status: 404, headers: { "cache-control": "public, s-maxage=86400" } });
  }
  try {
    return Response.json(await loadSource(name), { headers: { "cache-control": KEEP } });
  } catch (error) {
    console.error(name, error);
    return Response.json({ error: "Source unavailable" }, { status: 502, headers: { "cache-control": "no-store" } });
  }
}
