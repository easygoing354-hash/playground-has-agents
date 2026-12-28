import { test } from "node:test";
import assert from "node:assert/strict";
import { zipSync, strToU8 } from "fflate";
import { parseTreasury, parseFed, parseLabor, parseDollar, parseCredit, parseDistress, parseGdp } from "../lib/sources.mjs";

test("Treasury columns are found by name, and blank cells are skipped", () => {
  const csv = 'Date,"1 Mo","2 Yr","10 Yr"\n12/24/2026,4.35,4.85,5.04\n12/23/2026,4.35,,5.03\n';
  assert.deepEqual(parseTreasury(csv), [["2026-12-24", 5.04, 4.85]]);
  assert.throws(() => parseTreasury("Date,\"10 Yr\"\n"));
  assert.deepEqual(parseTreasury("", true), []);
});

test("Fed rate uses the top of the range, oldest first", () => {
  const refRates = [{ effectiveDate: "2026-12-24", targetRateFrom: 4, targetRateTo: 4.25 }, { effectiveDate: "2026-12-23", targetRateTo: 4.5 }];
  assert.deepEqual(parseFed({ refRates }), [["2026-12-23", 4.5], ["2026-12-24", 4.25]]);
});

test("Labor series: yearly change, monthly change, and a month never published", () => {
  const series = (seriesID, rows) => ({ seriesID, data: rows.map(([year, period, value]) => ({ year, period, value })) });
  const result = parseLabor([{ status: "REQUEST_SUCCEEDED", Results: { series: [
    series("CUSR0000SA0", [["2026", "M11", "110"], ["2026", "M10", "105"], ["2025", "M13", "1"], ["2025", "M11", "100"], ["2025", "M10", "-"]]),
    series("CES0000000001", [["2026", "M03", "150,300"], ["2026", "M02", "150100"], ["2026", "M01", "150200"], ["2025", "M12", "150000"]]),
    series("LNS14000000", [["2025", "M11", "4.5"], ["2025", "M10", "-"]]),
  ] } }]);
  assert.deepEqual(result.inflation, [["2026-10-01", null], ["2026-11-01", 10]]);
  assert.deepEqual(result.jobsAdded, [["2026-01-01", 200000], ["2026-02-01", -100000], ["2026-03-01", 200000]]);
  assert.deepEqual(result.unemployment, [["2025-10-01", null], ["2025-11-01", 4.5]]);
  assert.throws(() => parseLabor([{ status: "REQUEST_NOT_PROCESSED", message: ["daily threshold"] }]), /daily threshold/);
});

test("Dollar table skips days with no data", () => {
  const html = '<tr><th id="a">2-JAN-26</th>\n<td headers="x">121.5</td></tr><tr><th>1-JAN-26</th><td>ND</td></tr>';
  assert.deepEqual(parseDollar(html), [["2026-01-02", 121.5]]);
});

test("Credit spread is found by column name, and a missing month stays blank", () => {
  const csv = "date,ebp,gz_spread\r\n2026-10-01,-0.25,1.0178\r\n2026-11-01,-0.07,NA\r\n";
  assert.deepEqual(parseCredit(csv), [["2026-10-01", 1.02], ["2026-11-01", null]]);
});

test("Bond index is read from the Excel file by column name", () => {
  const texts = ["eow_friday", "HY CMDI", "IG CMDI"].map(t => `<si><t>${t}</t></si>`).join("");
  const sheet = `<row r="6"><c r="A6" t="s"><v>0</v></c><c r="B6" s="1" t="s"><v>2</v></c><c r="C6" t="s"><v>1</v></c></row>
    <row r="7"><c r="A7" s="22"><v>46374</v></c><c r="B7"><v>0.23</v></c><c r="C7"><v>0.21</v></c></row><row r="8"><c r="A8" s="3"/></row>`;
  const excel = rows => zipSync({ "xl/sharedStrings.xml": strToU8(texts), "xl/worksheets/sheet1.xml": strToU8("<row r=\"1\"></row>"), "xl/worksheets/sheet2.xml": strToU8(rows) });
  assert.deepEqual(parseDistress(excel(sheet)), { junk: [["2026-12-18", 0.21]], safer: [["2026-12-18", 0.23]] });
  assert.throws(() => parseDistress(excel("")), /no HY CMDI/);
});

test("GDP reads only the growth line, with negatives", () => {
  const text = 'A191RL,2020Q2,"-28.1"\r\nA191RL1,2020Q2,"9"\r\nA191RL,2020Q1,"-5.5"\r\n';
  assert.deepEqual(parseGdp(text), [["2020-01-01", -5.5], ["2020-04-01", -28.1]]);
});
