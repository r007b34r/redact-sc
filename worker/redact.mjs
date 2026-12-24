// Local true-redaction worker: replaces PII spans with placeholders.
const RULES = [
  ["[private_email]", /[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[A-Za-z]{2,}/g],
  ["[private_url]", /https?:\/\/[A-Za-z0-9._~:/?#@!$&'()*+,;=%-]+/g],
  ["[private_id]", /(?<![0-9A-Za-z])[1-9]\d{16}[0-9Xx](?![0-9A-Za-z])/g],
  ["[private_card]", /(?<![0-9A-Za-z])(?:62\d{14,17}|4\d{15}|5\d{15}|3\d{14})(?![0-9A-Za-z])/g],
  ["[private_phone]", /(?<![0-9A-Za-z])(?:\+86|0086)?[\s-]?1[3-9]\d[\s-]?\d{4}[\s-]?\d{4}(?![0-9A-Za-z])/g],
  ["[private_date]", /\d{4}-\d{1,2}-\d{1,2}/g],
];

export function redact(text) {
  let out = text;
  for (const [placeholder, re] of RULES) out = out.replace(re, placeholder);
  return out;
}

if (import.meta.url.endsWith(process.argv[1] || "")) {
  const chunks = [];
  for await (const c of process.stdin) chunks.push(c);
  process.stdout.write(redact(Buffer.concat(chunks).toString("utf8")));
}
