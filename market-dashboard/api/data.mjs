import { getCache } from "@vercel/functions";
import { SOURCES, loadSource } from "../lib/sources.mjs";

const HOUR = 3600;
const FRESH = 12 * HOUR;     // ask an agency again after this long
const KEEP = 30 * 24 * HOUR; // show the last good answer for up to this long if the agency is down
const COOLDOWN = HOUR;       // after a failure, wait before asking again: BLS allows 25 requests a day

const answer = (body, status, seconds) =>
  Response.json(body, { status, headers: { "cache-control": `public, max-age=0, s-maxage=${seconds}` } });

export async function GET(request) {
  const { search } = new URL(request.url);
  const name = search.replace("?source=", "");
  // Only the exact addresses the page uses, so made-up ones can't fill the cache.
  if (!Object.hasOwn(SOURCES, name) || search !== `?source=${name}`) return answer({ error: "Unknown source" }, 404, 24 * HOUR);

  // Shared by every visitor and kept across deploys, unlike the copy at the network's edge.
  const cache = getCache({ namespace: "sources" });
  const last = await cache.get(name);
  const isFresh = last && Date.now() - Date.parse(last.checked) < FRESH * 1000;
  if (!isFresh && !(await cache.get(`${name}-failed`))) {
    try {
      const latest = await loadSource(name);
      await cache.set(name, latest, { ttl: KEEP });
      return answer(latest, 200, HOUR);
    } catch (error) {
      console.error(name, error);
      await cache.set(`${name}-failed`, true, { ttl: COOLDOWN });
    }
  }
  return last ? answer(last, 200, HOUR) : answer({ error: "Source unavailable" }, 502, 0);
}
