import { Zip, ZipDeflate, strToU8 } from "fflate";

export const STYLE = { normal: 0, header: 1, group: 2, title: 3, pct: 4, bold: 5, muted: 6 } as const;
export type XCell = number | string | null | undefined | { v: number | string | null; s: number };

export interface SheetSpec {
  name: string;
  cols?: number[];
  freeze?: { rows: number; cols: number };
  merges?: string[];
  write: (emit: (cells: XCell[]) => void) => Promise<void> | void;
}

export function colName(index: number): string {
  let name = "";
  let number = index + 1;
  while (number > 0) {
    const remainder = (number - 1) % 26;
    name = String.fromCharCode(65 + remainder) + name;
    number = Math.floor((number - 1) / 26);
  }
  return name;
}

const escapeXml = (value: string) => value
  .replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F]/g, "")
  .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

const XML = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n';
const NAMESPACES = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"';
const STYLES = `${XML}<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
<numFmts count="1"><numFmt numFmtId="164" formatCode="0.0000%"/></numFmts>
<fonts count="5"><font><sz val="10"/><name val="Calibri"/></font><font><b/><sz val="10"/><name val="Calibri"/></font><font><b/><sz val="10"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font><font><b/><sz val="13"/><color rgb="FF004B23"/><name val="Calibri"/></font><font><i/><sz val="10"/><color rgb="FF6B7280"/><name val="Calibri"/></font></fonts>
<fills count="4"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill><fill><patternFill patternType="solid"><fgColor rgb="FFE4F7A9"/><bgColor indexed="64"/></patternFill></fill><fill><patternFill patternType="solid"><fgColor rgb="FF007200"/><bgColor indexed="64"/></patternFill></fill></fills>
<borders count="2"><border><left/><right/><top/><bottom/><diagonal/></border><border><left style="thin"><color rgb="FFC8CFBF"/></left><right style="thin"><color rgb="FFC8CFBF"/></right><top style="thin"><color rgb="FFC8CFBF"/></top><bottom style="thin"><color rgb="FFC8CFBF"/></bottom><diagonal/></border></borders>
<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>
<cellXfs count="7"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/><xf numFmtId="0" fontId="1" fillId="2" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment horizontal="center" vertical="center" wrapText="1"/></xf><xf numFmtId="0" fontId="2" fillId="3" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment horizontal="center" vertical="center"/></xf><xf numFmtId="0" fontId="3" fillId="0" borderId="0" xfId="0" applyFont="1"/><xf numFmtId="164" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/><xf numFmtId="0" fontId="1" fillId="0" borderId="0" xfId="0" applyFont="1"/><xf numFmtId="0" fontId="4" fillId="0" borderId="0" xfId="0" applyFont="1"/></cellXfs>
<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>`;

function cellXml(reference: string, cell: XCell): string {
  let value = cell as number | string | null | undefined;
  let style = 0;
  if (cell !== null && typeof cell === "object") { value = cell.v; style = cell.s; }
  const styleAttribute = style ? ` s="${style}"` : "";
  if (value === null || value === undefined || value === "") return style ? `<c r="${reference}"${styleAttribute}/>` : "";
  if (typeof value === "number") return Number.isFinite(value) ? `<c r="${reference}"${styleAttribute}><v>${Math.round(value * 1e8) / 1e8}</v></c>` : "";
  return `<c r="${reference}"${styleAttribute} t="inlineStr"><is><t xml:space="preserve">${escapeXml(value)}</t></is></c>`;
}

export async function buildXlsx(sheets: SheetSpec[]): Promise<Blob> {
  const chunks: Uint8Array[] = [];
  let resolve!: (blob: Blob) => void;
  let reject!: (error: unknown) => void;
  const finished = new Promise<Blob>((ok, fail) => { resolve = ok; reject = fail; });
  const zip = new Zip((error, data, final) => {
    if (error) return reject(error);
    chunks.push(data);
    if (final) resolve(new Blob(chunks as BlobPart[], { type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" }));
  });
  const addFile = (name: string, content: string) => { const file = new ZipDeflate(name, { level: 6 }); zip.add(file); file.push(strToU8(content), true); };

  const overrides = sheets.map((_, index) => `<Override PartName="/xl/worksheets/sheet${index + 1}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>`).join("");
  addFile("[Content_Types].xml", `${XML}<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>${overrides}</Types>`);
  addFile("_rels/.rels", `${XML}<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>`);
  addFile("xl/workbook.xml", `${XML}<workbook ${NAMESPACES}><bookViews><workbookView/></bookViews><sheets>${sheets.map((sheet, index) => `<sheet name="${escapeXml(sheet.name.slice(0, 31))}" sheetId="${index + 1}" r:id="rId${index + 1}"/>`).join("")}</sheets></workbook>`);
  addFile("xl/_rels/workbook.xml.rels", `${XML}<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">${sheets.map((_, index) => `<Relationship Id="rId${index + 1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet${index + 1}.xml"/>`).join("")}<Relationship Id="rId${sheets.length + 1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>`);
  addFile("xl/styles.xml", STYLES);

  for (let sheetIndex = 0; sheetIndex < sheets.length; sheetIndex++) {
    const sheet = sheets[sheetIndex];
    const file = new ZipDeflate(`xl/worksheets/sheet${sheetIndex + 1}.xml`, { level: 6 });
    zip.add(file);
    const freeze = sheet.freeze;
    const pane = freeze && (freeze.rows || freeze.cols) ? `<pane${freeze.cols ? ` xSplit="${freeze.cols}"` : ""}${freeze.rows ? ` ySplit="${freeze.rows}"` : ""} topLeftCell="${colName(freeze.cols)}${freeze.rows + 1}" state="frozen"/>` : "";
    const columns = sheet.cols?.length ? `<cols>${sheet.cols.map((width, index) => `<col min="${index + 1}" max="${index + 1}" width="${width}" customWidth="1"/>`).join("")}</cols>` : "";
    let buffer = `${XML}<worksheet ${NAMESPACES}><sheetViews><sheetView workbookViewId="0">${pane}</sheetView></sheetViews><sheetFormatPr defaultRowHeight="14"/>${columns}<sheetData>`;
    let rowNumber = 0;
    await sheet.write(cells => {
      rowNumber++;
      buffer += `<row r="${rowNumber}">`;
      cells.forEach((cell, column) => { buffer += cellXml(`${colName(column)}${rowNumber}`, cell); });
      buffer += "</row>";
      if (buffer.length > 1 << 20) { file.push(strToU8(buffer)); buffer = ""; }
    });
    buffer += "</sheetData>";
    if (sheet.merges?.length) buffer += `<mergeCells count="${sheet.merges.length}">${sheet.merges.map(merge => `<mergeCell ref="${merge}"/>`).join("")}</mergeCells>`;
    file.push(strToU8(`${buffer}</worksheet>`), true);
    await new Promise(resolveTick => setTimeout(resolveTick, 0));
  }
  zip.end();
  return finished;
}

export function downloadBlob(blob: Blob, name: string) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url; link.download = name; document.body.appendChild(link); link.click(); link.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 2_000);
}
