// Runs at each deploy and saves one copy of every source beside the page.
// The page uses a saved copy only when the live answer fails, and says how old it is.
import { mkdir, writeFile } from "node:fs/promises";
import { SOURCES, loadSource } from "./lib/sources.mjs";

const folder = new URL("./public/saved/", import.meta.url);
await mkdir(folder, { recursive: true });
await Promise.all(Object.keys(SOURCES).map(async name => {
  try {
    await writeFile(new URL(`${name}.json`, folder), JSON.stringify(await loadSource(name)));
    console.log(`Saved ${name}`);
  } catch (error) {
    console.warn(`No saved copy of ${name}: ${error.message}`); // the page still works without one
  }
}));
