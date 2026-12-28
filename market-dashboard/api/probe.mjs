const T = "https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/";
const treasury = y => T + y + "/all?type=daily_treasury_yield_curve&field_tdr_date_value=" + y + "&page&_format=csv";
const P = {
  t26: [treasury(2026)], t16: [treasury(2016)],
  nyfed: ["https://markets.newyorkfed.org/api/rates/unsecured/effr/search.json?startDate=2015-12-01&endDate=2026-12-28"],
  bls: ["https://api.bls.gov/publicAPI/v1/timeseries/data/", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ seriesid: ["CUSR0000SA0", "CUSR0000SA0L1E", "LNS14000000", "CES0000000001"], startyear: "2017", endyear: "2026" }) }],
  eia: ["https://www.eia.gov/dnav/pet/hist/RWTCD.htm"],
  eia2: ["https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx?n=PET&s=RWTC&f=D"],
  h10: ["https://www.federalreserve.gov/releases/h10/summary/jrxwtfb_nb.htm"],
  dol: ["https://oui.doleta.gov/unemploy/wkclaims/report.asp", { method: "POST", headers: { "content-type": "application/x-www-form-urlencoded" }, body: "level=us&final_yr=2027&strtdate=2015&enddate=2027&filetype=xml&submit=Submit" }],
  bea: ["https://apps.bea.gov/national/Release/TXT/NipaDataQ.txt"],
  oecd: ["https://sdmx.oecd.org/public/rest/data/OECD.SDD.NAD,DSD_NAMAIN1@DF_QNA_EXPENDITURE_GROWTH_OECD,1.1/Q..USA.S1..B1GQ......G1.?startPeriod=2024-Q1&dimensionAtObservation=AllDimensions&format=csvfile"],
};
export async function GET(request) {
  const only = new URL(request.url).searchParams.get("only"), out = {};
  await Promise.all(Object.entries(P).filter(([k]) => !only || k === only).map(async ([k, [url, init]]) => {
    const t0 = Date.now();
    try {
      const r = await fetch(url, { ...init, signal: AbortSignal.timeout(40000) }), s = await r.text();
      out[k] = { status: r.status, type: r.headers.get("content-type"), size: s.length, ms: Date.now() - t0, head: s.slice(0, only ? 3000 : 500), tail: s.slice(only ? -5000 : -900) };
      if (k === "bea") out[k].hit = s.split("\n").filter(l => l.startsWith("A191RL")).slice(-3);
    } catch (e) { out[k] = { error: String(e), cause: String(e.cause ?? "") }; }
  }));
  return Response.json(out);
}
