import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";

const products = [
  "hydra-max-smart-hydration-for-modern-life",
  "bloat-fast-bloat-relief",
  "balance-gut-inflammation-support",
  "build-your-system-daily-foundation",
  "daily-foundation-complete",
  "replenish-recovery-hydration-thryve",
  "glp-1-support-system",
  "recovery-system",
  "summer-recovery-kit-replenish-hydra-max-thryve",
];

const collections = [
  "frontpage",
  "healthcare-example-products",
  "supplements-nutrition",
  "fitness-recovery",
  "health-tech",
  "bundles",
  "personal-care",
  "holiday-collection",
  "electronics",
  "build-your-system",
  "glp-1-support",
  "gut-digestive-health",
  "hydration-recovery",
];

const policies = {
  "privacy-policy": "/legal/privacy-policy",
  "refund-policy": "/legal/refund-policy",
  "terms-of-service": "/legal/terms-of-service",
  "shipping-policy": "/legal/shipping-policy",
  "contact-information": "/legal/contact-information",
};

function html(target) {
  const safe = target.replace(/"/g, "");
  return `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<link rel="canonical" href="https://thryve-systems.com${safe}">
<meta http-equiv="refresh" content="0; url=${safe}">
<title>Redirect</title>
<script>location.replace(${JSON.stringify(safe)});</script>
</head>
<body>
<p><a href="${safe}">Continue</a></p>
</body>
</html>
`;
}

function write(dir, target) {
  const out = join("dist", dir);
  mkdirSync(out, { recursive: true });
  writeFileSync(join(out, "index.html"), html(target));
}

write("products", "/archive");
write("collections", "/archive");
write("cart", "/");
write("about", "/pages/our-story");
write("policies", "/legal");
write("pages/press-coverage-2", "/");

for (const handle of products) write(`products/${handle}`, "/archive");
for (const handle of collections) write(`collections/${handle}`, "/archive");
for (const [handle, target] of Object.entries(policies)) {
  write(`policies/${handle}`, target);
}

console.log(
  `static redirects: ${products.length} products, ${collections.length} collections, ${Object.keys(policies).length} policies`,
);
