# Market dashboard

A public page of eleven charts on the US economy. It needs no keys, accounts or paid data.

- `public/index.html`: the page.
- `lib/sources.mjs`: reads the official sources (Treasury, New York Fed, Bureau of Labor Statistics, Federal Reserve Board, Bureau of Economic Analysis).
- `api/data.mjs`: serves one source at a time. It asks each agency at most twice a day and keeps the last good answer if one is down.
- `build.mjs`: saves a copy of every source at each deploy, used only if a live answer fails.
- `npm test`: checks the readers against small samples.

Before adding a source, check that its terms allow storing the data and showing it publicly. FRED and Freddie Mac don't.
