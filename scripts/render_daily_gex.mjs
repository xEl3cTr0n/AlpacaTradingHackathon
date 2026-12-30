import { readFile, writeFile } from 'node:fs/promises';
import { join } from 'node:path';
import { SpreadsheetFile, Workbook } from '@oai/artifact-tool';

const [input, output, preview] = process.argv.slice(2);
const data = JSON.parse(await readFile(input, 'utf8'));
const book = Workbook.create();
const summary = book.worksheets.add('Daily GEX');
const strikes = book.worksheets.add('By Strike');
summary.showGridLines = false;
const ink = '#173852';
const qty = '#,##0;(#,##0);0';
const serial = (Date.parse(`${data.date}T00:00:00Z`) - Date.UTC(1899, 11, 30)) / 86400000;
const set = (sheet, addr, value) => { sheet.getRange(addr).values = [[value]]; };
const band = (range) => {
  range.format.fill = ink;
  range.format.font = { name: 'Arial', size: 10, bold: true, color: '#FFFFFF' };
  range.format.rowHeight = 24;
};
function merged(sheet, addr, value) {
  sheet.getRange(addr).merge();
  set(sheet, addr.split(':')[0], value);
}

summary.getRange('A1:E19').format.font = { name: 'Arial', size: 10, color: ink };
summary.getRange('A1:E19').format.rowHeight = 19;
summary.getRange('A:A').format.columnWidthPx = 260;
summary.getRange('B:B').format.columnWidthPx = 170;
summary.getRange('C:E').format.columnWidthPx = 220;
merged(summary, 'A1:E1', 'SPX / SPXW Daily GEX');
summary.getRange('A1').format.font = { name: 'Arial', size: 16, bold: true, color: ink };
summary.getRange('A1:E1').format.rowHeight = 29;
merged(summary, 'A2:E2', 'Professor’s Level 3 closing snapshot · daily research');
summary.getRange('A3:B6').values = [
  ['Source session', serial], ['Source time (as supplied)', data.stamp],
  ['Workbook refreshed', data.refreshed], ['Source age (calendar days)', null],
];
summary.getRange('B3').format.numberFormat = 'yyyy-mm-dd';
summary.getRange('B6').formulas = [['=MAX(0,TODAY()-B3)']];
summary.getRange('A8:B8').values = [['Metric', 'Value']];
band(summary.getRange('A8:B8'));
summary.getRange('A9:B12').values = [
  ['Source spot (SPX)', data.spot], ['Key Gamma Strike (10-point bucket)', data.key_gamma ?? 'Unavailable'],
  ['Daily net GEX proxy (000s)', data.daily_gex_000s], ['Contracts used in daily net GEX', data.daily_count],
];
summary.getRange('B9:B10').format.numberFormat = '#,##0.00';
summary.getRange('B11:B12').format.numberFormat = qty;
summary.getRange('A14:C14').values = [['Source file', 'Contract rows', 'Google Drive source']];
band(summary.getRange('A14:E14'));
for (const [i, [root, count, url]] of data.sources.entries()) {
  const row = 15 + i;
  set(summary, `A${row}`, `L3 ${root} closing data`);
  set(summary, `B${row}`, count);
  merged(summary, `C${row}:E${row}`, url ? url.split('?')[0] : 'Local CSV');
  if (url) {
    summary.getRange(`C${row}`).format.font = { name: 'Arial', size: 10, color: '#1D567E' };
  }
}
summary.getRange('B15:B16').format.numberFormat = qty;
merged(summary, 'A18:E18', 'Daily GEX excludes same-day expiry and contracts with zero open interest or IV.');
merged(summary, 'A19:E19', `Key Gamma uses the professor’s ${data.profile_low}–${data.profile_high} range; By Strike lists exact strikes across the full snapshot.`);

const columns = ['Strike', 'Call contracts', 'Put contracts', 'Call OI', 'Put OI', 'Call volume', 'Put volume',
  'Call gamma¹', 'Put gamma¹', 'Call GEX²', 'Put GEX²', 'Net GEX²'];
const last = data.strikes.length + 4;
strikes.getRange(`A1:L${last}`).format.font = { name: 'Arial', size: 10, color: ink };
strikes.getRange('A:L').format.columnWidthPx = 108;
strikes.getRange('J:L').format.columnWidthPx = 131;
merged(strikes, 'A1:L1', `SPX / SPXW by exact strike · ${data.date} closing snapshot`);
strikes.getRange('A1').format.font = { name: 'Arial', size: 16, bold: true, color: ink };
strikes.getRange('A1:L1').format.rowHeight = 29;
merged(strikes, 'A2:L2', 'Nearest strikes first.  ¹ Gamma weighted by open interest; blank when OI is zero.  ² Signed exposure proxy, unscaled; all expirations.');
strikes.getRange('A4:L4').values = [columns];
strikes.getRange(`A5:L${last}`).values = data.strikes;
strikes.getRange(`A5:A${last}`).format.numberFormat = '#,##0.00';
strikes.getRange(`B5:G${last}`).format.numberFormat = qty;
strikes.getRange(`H5:I${last}`).format.numberFormat = '0.000000';
strikes.getRange(`J5:L${last}`).format.numberFormat = qty;
strikes.tables.add(`A4:L${last}`, true, 'GexByStrike').style = 'TableStyleMedium2';
band(strikes.getRange('A4:L4'));
strikes.freezePanes.freezeRows(4);

book.recalculate();
if (summary.getRange('B3').values[0][0] !== serial || summary.getRange('B11').values[0][0] !== data.daily_gex_000s ||
    strikes.getRange(`A${last}`).values[0][0] !== data.strikes.at(-1)[0] ||
    typeof summary.getRange('B6').values[0][0] !== 'number') throw new Error('Workbook verification failed');
if (preview) {
  for (const [sheetName, range, name] of [['Daily GEX', 'A1:E19', 'daily-preview.png'], ['By Strike', 'A1:L12', 'strike-preview.png']]) {
    const png = await book.render({ sheetName, range, scale: 1, format: 'png' });
    await writeFile(join(preview, name), new Uint8Array(await png.arrayBuffer()));
  }
}
await (await SpreadsheetFile.exportXlsx(book)).save(output);
