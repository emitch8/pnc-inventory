import { lookupCrescentCatalog, crescentPictureUrl, retailFromCase, CRESCENT_ROW_COUNT } from "./crescent_catalog.js";
let failed = 0;
const check = (n, c, d) => { if (c) console.log("PASS", n); else { failed++; console.log("FAIL", n, d ?? ""); } };
check("rows loaded", CRESCENT_ROW_COUNT > 2800, CRESCENT_ROW_COUNT);
const a = lookupCrescentCatalog("037103334411");
check("UPC 037103334411 -> 00047NN", a && a.model === "00047NN", a);
check("leading zeros ignored", lookupCrescentCatalog("37103334411")?.model === "00047NN");
check("other reading 037103334473 -> 00024NN", lookupCrescentCatalog("037103334473")?.model === "00024NN");
check("typed catalog number, any case", lookupCrescentCatalog("00047nn")?.model === "00047NN");
check("typed CAUGN2DHX24", lookupCrescentCatalog("CAUGN2DHX24")?.model === "CAUGN2DHX24", lookupCrescentCatalog("CAUGN2DHX24"));
check("CAVB1HM25-25 by UPC 697099349600", !!lookupCrescentCatalog("697099349600"), lookupCrescentCatalog("697099349600"));
// case code built from a known retail UPC
const retail = "0697099349600".slice(1, 13); // 12-digit body with leading 0 from GTIN-13
const body = "1" + "0697099349600".slice(0, 12);
let sum = 0; for (let i = body.length - 1, w = 3; i >= 0; i--, w = w === 3 ? 1 : 3) sum += +body[i] * w;
const itf = body + ((10 - (sum % 10)) % 10);
check("ITF-14 " + itf + " resolves to the retail item", lookupCrescentCatalog(itf)?.model === lookupCrescentCatalog("697099349600")?.model);
check("retailFromCase", retailFromCase(itf).replace(/^0+/, "") === "697099349600", retailFromCase(itf));
check("unknown barcode -> null", lookupCrescentCatalog("012345678905") === null);
check("Milwaukee 045242482252 not claimed", lookupCrescentCatalog("045242482252") === null);
check("Milwaukee model 2804-20 not claimed", lookupCrescentCatalog("2804-20") === null);
const keys = Object.keys(a).join(",");
check("no money fields but msrp", !/cost|price|imap/i.test(keys), keys);
check("has msrp", a.msrp > 0, a.msrp);
check("title has no doubled brand", !/NICHOLSON NICHOLSON|Nicholson NICHOLSON/i.test(a.brand + " " + a.description), a.brand + " " + a.description);
check("picture for 00047NN", /^https:\/\/www\.govets\.com\//.test(crescentPictureUrl("00047NN")), crescentPictureUrl("00047NN"));
check("no picture for unknown", crescentPictureUrl("ZZZ") === "");
console.log(a.brand + " " + a.description, a.msrp, a.weight, a.length);
process.exit(failed ? 1 : 0);
