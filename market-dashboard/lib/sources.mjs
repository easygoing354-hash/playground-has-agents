import { unzipSync, strFromU8 } from "fflate";

// Reads each official source and turns it into { seriesName: [["2026-12-24", 5.04], ...] }, oldest first.
// A null value means the agency published no number for that month.
// Only sources whose terms allow a public page to store and show their data belong here.
// FRED (no caching), Freddie Mac (no redistribution), and EIA and the Labor Department's
// claims pages (both refuse cloud servers) were left out for that reason.

const YEARS = 11; // the page shows up to 10
const TIMEOUT = 40_000;

const pad = n => String(n).padStart(2, "0");
const round = (n, digits) => Number(n.toFixed(digits));
const byDate = (a, b) => (a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0);

async function get(url, init) {
  const response = await fetch(url, { ...init, signal: AbortSignal.timeout(TIMEOUT) });
  if (!response.ok) throw new Error(`${new URL(url).host} answered ${response.status}`);
  return response;
}

/** 10-year and 2-year Treasury rates: one CSV file per year. */
async function treasury(now) {
  const thisYear = now.getUTCFullYear();
  const years = Array.from({ length: YEARS + 1 }, (_, i) => thisYear - YEARS + i);
  const newYear = now.getUTCMonth() === 0 && now.getUTCDate() <= 10; // the new year's file may still be empty
  const files = await Promise.all(years.map(async year => {
    const url = `https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/${year}/all?type=daily_treasury_yield_curve&field_tdr_date_value=${year}&page&_format=csv`;
    return parseTreasury(await (await get(url)).text(), year === thisYear && newYear);
  }));
  const rows = files.flat().sort(byDate);
  return {
    treasury10: rows.map(([date, ten]) => [date, ten]),
    treasury2: rows.map(([date, , two]) => [date, two]),
    gap: rows.map(([date, ten, two]) => [date, round(ten - two, 2)]),
  };
}

export function parseTreasury(csv, mayBeEmpty = false) {
  const [head = "", ...lines] = csv.trim().split(/\r?\n/);
  const columns = head.replaceAll('"', "").split(",");
  const ten = columns.indexOf("10 Yr"), two = columns.indexOf("2 Yr");
  const rows = lines.map(line => {
    const cells = line.replaceAll('"', "").split(",");
    const [month, day, year] = cells[0].split("/");
    return [`${year}-${month}-${day}`, parseFloat(cells[ten]), parseFloat(cells[two])];
  }).filter(([date, a, b]) => /^\d{4}-\d\d-\d\d$/.test(date) && Number.isFinite(a) && Number.isFinite(b));
  if (!rows.length && !mayBeEmpty) throw new Error("Treasury file had no usable rows");
  return rows;
}

/** Top of the Fed's target range. */
async function fed(now) {
  const end = now.toISOString().slice(0, 10), start = `${now.getUTCFullYear() - YEARS}-01-01`;
  const url = `https://markets.newyorkfed.org/api/rates/unsecured/effr/search.json?startDate=${start}&endDate=${end}`;
  return { fedRate: parseFed(await (await get(url)).json()) };
}

export function parseFed({ refRates }) {
  return refRates.filter(r => Number.isFinite(r.targetRateTo)).map(r => [r.effectiveDate, r.targetRateTo]).sort(byDate);
}

/** Prices, pay and jobs. Two requests, because one covers at most 10 years; the limit is 25 a day. */
const LABOR = {
  CUSR0000SA0: "inflation", CUSR0000SA0L1E: "coreInflation", CES0500000003: "pay", APU000074714: "gasoline",
  LNS14000000: "unemployment", CES0000000001: "jobsAdded", JTS000000000000000JOL: "openings",
};
async function labor(now) {
  const year = now.getUTCFullYear(), first = year - YEARS - 1; // a year extra, to work out yearly change
  const answers = await Promise.all([[first, first + 9], [first + 10, year]].map(async ([startyear, endyear]) => {
    const response = await get("https://api.bls.gov/publicAPI/v1/timeseries/data/", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ seriesid: Object.keys(LABOR), startyear: String(startyear), endyear: String(endyear) }),
    });
    return response.json();
  }));
  return parseLabor(answers);
}

export function parseLabor(answers) {
  const levels = Object.fromEntries(Object.values(LABOR).map(name => [name, new Map()]));
  for (const answer of answers) {
    // A used-up daily limit still comes back as a normal page, with the reason inside.
    if (answer.status !== "REQUEST_SUCCEEDED") throw new Error(`BLS: ${answer.message?.join(" ") || answer.status}`);
    for (const { seriesID, data } of answer.Results.series) {
      for (const { year, period, value } of data) {
        const month = Number(period.slice(1)), number = parseFloat(value.replaceAll(",", ""));
        if (month >= 1 && month <= 12) levels[LABOR[seriesID]]?.set(`${year}-${pad(month)}-01`, Number.isFinite(number) ? number : null);
      }
    }
  }
  const monthsBack = (date, n) => {
    const d = new Date(date + "T00:00:00Z");
    d.setUTCMonth(d.getUTCMonth() - n);
    return d.toISOString().slice(0, 10);
  };
  const plain = (level, scale = 1) => [...level].map(([date, v]) => [date, v === null ? null : v * scale]).sort(byDate);
  /** Compares each month with an earlier one. Months with nothing to compare against are null. */
  const against = (level, months, compare) => [...level].sort(byDate)
    .filter(([date]) => level.has(monthsBack(date, months)))
    .map(([date, v]) => {
      const before = level.get(monthsBack(date, months));
      return [date, v === null || before === null ? null : compare(v, before)];
    });
  const yearlyPercent = level => against(level, 12, (v, before) => round((v / before - 1) * 100, 2));
  return {
    inflation: yearlyPercent(levels.inflation),
    coreInflation: yearlyPercent(levels.coreInflation),
    pay: yearlyPercent(levels.pay),
    gasoline: plain(levels.gasoline),
    unemployment: plain(levels.unemployment),
    jobsAdded: against(levels.jobsAdded, 1, (v, before) => Math.round((v - before) * 1000)),
    openings: plain(levels.openings, 1000),
  };
}

/** Broad dollar index: a table on the Federal Reserve Board's site. */
async function dollar(now) {
  const page = await (await get("https://www.federalreserve.gov/releases/h10/summary/jrxwtfb_nb.htm")).text();
  const rows = parseDollar(page), from = String(now.getUTCFullYear() - YEARS);
  return { dollar: rows.filter(([date]) => date >= from) };
}

export function parseDollar(html) {
  const months = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"];
  const cells = html.matchAll(/>\s*(\d{1,2})-([A-Z]{3})-(\d{2})\s*<\/t[hd]>\s*<td[^>]*>\s*([\d.]+)\s*</gi);
  // The table starts in 2006, so two-digit years are always 20xx.
  return [...cells].map(([, day, month, year, value]) =>
    [`20${year}-${pad(months.indexOf(month.toUpperCase()) + 1)}-${pad(day)}`, Number(value)]).sort(byDate);
}

/** Corporate bond credit spread: a monthly file kept up to date by Federal Reserve Board researchers. */
async function credit(now) {
  const response = await get("https://www.federalreserve.gov/econres/notes/feds-notes/ebp_csv.csv");
  const rows = parseCredit(await response.text()), from = String(now.getUTCFullYear() - YEARS);
  return { creditSpread: rows.filter(([date]) => date >= from) };
}

export function parseCredit(csv) {
  const [head, ...lines] = csv.trim().split(/\r?\n/);
  const spread = head.split(",").indexOf("gz_spread");
  return lines.map(line => {
    const cells = line.split(","), value = parseFloat(cells[spread]);
    return [cells[0], Number.isFinite(value) ? round(value, 2) : null];
  }).filter(([date]) => /^\d{4}-\d\d-\d\d$/.test(date)).sort(byDate);
}

/** The New York Fed's weekly index of strain in the corporate bond market: an Excel file. */
async function distress(now) {
  const response = await get("https://www.newyorkfed.org/medialibrary/research/interactives/cmdi/downloads/Market%20CMDI.xlsx");
  const { junk, safer } = parseDistress(new Uint8Array(await response.arrayBuffer())), from = String(now.getUTCFullYear() - YEARS);
  return { junkDistress: junk.filter(([date]) => date >= from), saferDistress: safer.filter(([date]) => date >= from) };
}

export function parseDistress(file) {
  // An Excel file is a zip of XML files. Cells hold numbers, or the position of a text in a shared list.
  const files = unzipSync(file, { filter: ({ name }) => name === "xl/sharedStrings.xml" || name.startsWith("xl/worksheets/sheet") });
  const texts = [...strFromU8(files["xl/sharedStrings.xml"]).matchAll(/<si>(.*?)<\/si>/gs)].map(([, si]) => si.replace(/<[^>]+>/g, ""));
  for (const [name, bytes] of Object.entries(files)) {
    if (name === "xl/sharedStrings.xml") continue;
    const rows = [...strFromU8(bytes).matchAll(/<row [^>]*>(.*?)<\/row>/gs)].map(([, row]) => Object.fromEntries(
      [...row.matchAll(/<c r="([A-Z]+)\d+"([^>]*)>(?:<f[^>]*\/>|<f.*?<\/f>)?<v>([^<]*)<\/v>/g)]
        .map(([, column, attributes, value]) => [column, attributes.includes('t="s"') ? texts[value] : Number(value)])));
    const top = rows.findIndex(row => Object.values(row).includes("HY CMDI"));
    if (top < 0) continue;
    const column = label => Object.keys(rows[top]).find(key => rows[top][key] === label);
    const series = label => rows.slice(top + 1)
      .filter(row => row[column("eow_friday")] > 0 && Number.isFinite(row[column(label)]))
      // Excel counts days from the end of 1899; day 25569 is 1970-01-01.
      .map(row => [new Date((row[column("eow_friday")] - 25569) * 864e5).toISOString().slice(0, 10), row[column(label)]])
      .sort(byDate);
    return { junk: series("HY CMDI"), safer: series("IG CMDI") };
  }
  throw new Error("The bond index file has no HY CMDI column");
}

/** Real GDP growth, from one large file holding every line of the national accounts. */
async function gdp(now) {
  const response = await get("https://apps.bea.gov/national/Release/TXT/NipaDataQ.txt");
  const rows = parseGdp(await response.text()), from = String(now.getUTCFullYear() - YEARS);
  return { gdp: rows.filter(([date]) => date >= from) };
}

export function parseGdp(text) {
  return [...text.matchAll(/^A191RL,(\d{4})Q([1-4]),"?(-?[\d.]+)/gm)]
    .map(([, year, quarter, value]) => [`${year}-${pad(quarter * 3 - 2)}-01`, Number(value)]).sort(byDate);
}

export const SOURCES = { treasury, fed, labor, dollar, credit, distress, gdp };

/** Loads one source, or throws if any of its series came back too short to be right. */
export async function loadSource(name, now = new Date()) {
  const series = await SOURCES[name](now);
  for (const [id, points] of Object.entries(series)) {
    if (points.filter(([, value]) => value !== null).length < 40) throw new Error(`${name}: ${id} has too few numbers`);
  }
  return { checked: now.toISOString(), series };
}
