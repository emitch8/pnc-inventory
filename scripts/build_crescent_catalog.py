#!/usr/bin/env python3
"""Build worker/crescent_catalog.js from FORGE crescent_master.csv.

Facts only: part number, brand, title, UPCs, MSRP, piece size/weight and the
dealer's product picture. Cost and selling-price columns are never copied.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from urllib.parse import urlparse

PICTURE_HOSTS = {"www.ccsind.com", "www.govets.com", "cdn.shopify.com"}
COLUMNS = {  # output key -> CSV column
    "part_number": "part_number",
    "brand": "brand",
    "title": "title",
    "upc": "upc",
    "upc_other_readings": "upc_other_readings",
    "msrp": "msrp",
    "weight_lb": "piece_weight_lb",
    "length_in": "piece_length_in",
    "width_in": "piece_width_in",
    "height_in": "piece_height_in",
    "image_url": "image_url",
}

FUNCTIONS = r'''
export const CRESCENT_ROW_COUNT = ROWS.length;
export const CRESCENT_PICTURE_HOSTS = PICTURE_HOSTS;

const partKey = (t) => String(t || "").toUpperCase().replace(/[^A-Z0-9]/g, "");
const upcKey = (t) => String(t || "").trim().replace(/^0+/, "");
const money = (v) => { const n = parseFloat(v); return Number.isFinite(n) && n > 0 ? Math.round(n * 100) / 100 : ""; };
const numOrBlank = (v) => { const n = parseFloat(v); return Number.isFinite(n) ? n : ""; };

function gtinCheck(body) {
  let sum = 0;
  for (let i = body.length - 1, w = 3; i >= 0; i--, w = w === 3 ? 1 : 3) sum += Number(body[i]) * w;
  return String((10 - (sum % 10)) % 10);
}
// A 14-digit case/carton code (ITF-14) carries the retail barcode inside it:
// drop the packaging digit and the case check digit, then add the retail check digit.
export function retailFromCase(code) {
  const k = String(code || "").trim();
  if (!/^\d{14}$/.test(k)) return "";
  const body = k.slice(1, 13);
  return body + gtinCheck(body);
}

function displayName(brand, title) {
  let t = String(title || "").trim();
  const first = (t.split(/\s+/)[0] || "").toLowerCase();
  if (first && String(brand || "").toLowerCase().split(/\s+/).includes(first)) t = t.slice(first.length).trim();
  return t;
}

const byUpc = new Map();
const byPart = new Map();
for (const row of ROWS) {
  for (const raw of [row.upc, ...String(row.upc_other_readings || "").split("|")]) {
    const k = upcKey(raw);
    if (k && !byUpc.has(k)) byUpc.set(k, row);
  }
  const p = partKey(row.part_number);
  if (p && !byPart.has(p)) byPart.set(p, row);
}

function find(code) {
  const k = String(code || "").trim();
  if (!k || k.length > 40) return null;
  if (/^\d+$/.test(k)) return byUpc.get(upcKey(k)) || byUpc.get(upcKey(retailFromCase(k))) || null;
  return byPart.get(partKey(k)) || null;
}

export function lookupCrescentCatalog(code) {
  const row = find(code);
  if (!row) return null;
  return {
    found: true,
    brand: row.brand,
    upc: row.upc,
    model: row.part_number,
    description: displayName(row.brand, row.title),
    msrp: money(row.msrp),
    length: numOrBlank(row.length_in),
    width: numOrBlank(row.width_in),
    height: numOrBlank(row.height_in),
    weight: numOrBlank(row.weight_lb),
    lithium: false,
    titleIsName: true,
  };
}

// The dealer's product picture for a part number (only from PICTURE_HOSTS).
export function crescentPictureUrl(model) {
  const row = byPart.get(partKey(model));
  if (!row || !row.image_url) return "";
  try {
    const u = new URL(row.image_url);
    return u.protocol === "https:" && PICTURE_HOSTS.includes(u.hostname) ? u.href : "";
  } catch { return ""; }
}
'''

HEADER = """// Auto-generated from FORGE crescent_master.csv (Crescent family facts only).
// Includes MSRP (dealer list/selling price). Never includes WRT cost or selling price.
// Rebuild with: python3 scripts/build_crescent_catalog.py

"""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default=str(Path.home() / "FORGE/backend/src/forge/infrastructure/adapters/data/crescent_master.csv"))
    ap.add_argument("--out", default=str(Path(__file__).resolve().parents[1] / "worker" / "crescent_catalog.js"))
    a = ap.parse_args()
    rows = []
    with open(a.csv, newline="", encoding="utf-8") as fh:
        rd = csv.DictReader(fh)
        missing = [c for c in COLUMNS.values() if c not in (rd.fieldnames or [])]
        if missing:
            print(f"CSV missing expected columns: {missing}", file=sys.stderr)
            return 1
        for raw in rd:
            item = {k: (raw.get(c) or "").strip() for k, c in COLUMNS.items()}
            if not item["part_number"] and not item["upc"]:
                continue
            if not item["brand"] or item["brand"].upper() in ("CRESCENT", "APEX"):
                item["brand"] = "Crescent"
            elif not item["brand"].lower().startswith("crescent"):
                item["brand"] = "Crescent " + item["brand"].title()
            if urlparse(item["image_url"]).hostname not in PICTURE_HOSTS:
                item["image_url"] = ""
            for k in list(item):
                if not item[k] and k != "part_number":
                    del item[k]
            rows.append(item)
    out = Path(a.out)
    out.write_text(HEADER + "const ROWS = " + json.dumps(rows, ensure_ascii=False, separators=(",", ":")) + ";\n"
                   + "const PICTURE_HOSTS = " + json.dumps(sorted(PICTURE_HOSTS)) + ";\n" + FUNCTIONS, encoding="utf-8")
    print(f"wrote {out} rows={len(rows)} bytes={out.stat().st_size}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
