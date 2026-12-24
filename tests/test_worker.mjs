import { strict as assert } from "node:assert";
import { readFileSync, existsSync } from "node:fs";
import { redact } from "../worker/redact.mjs";

assert.equal(redact("电话13800138000和邮箱a@b.com"), "电话[private_phone]和邮箱[private_email]");
assert.equal(redact("身份证110101199001011237"), "身份证[private_id]");
assert.equal(redact("卡号6222021234567890"), "卡号[private_card]");
assert.equal(redact("普通文本没有敏感信息"), "普通文本没有敏感信息");

const dir = new URL("../extension/", import.meta.url).pathname;
for (const f of ["manifest.json", "content.js", "inject.css"]) {
  assert.ok(existsSync(dir + f), "missing extension/" + f);
}
const manifest = JSON.parse(readFileSync(dir + "manifest.json", "utf8"));
assert.equal(manifest.manifest_version, 3);
assert.ok(manifest.web_accessible_resources[0].resources.includes("RedactSansSC.ttf"));
console.log("worker + extension OK");
