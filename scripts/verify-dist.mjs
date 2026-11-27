import { existsSync, readdirSync, readFileSync, statSync } from "node:fs";
import { join } from "node:path";

function walk(dir, acc = []) {
  for (const name of readdirSync(dir)) {
    const path = join(dir, name);
    if (statSync(path).isDirectory()) walk(path, acc);
    else acc.push(path);
  }
  return acc;
}

const files = walk("dist");
const html = files.filter((file) => file.endsWith(".html") || file.endsWith("/index.html"));
const articles = html.filter((file) => /dist\/blogs\/learn\/[^/]+\/index\.html$/.test(file));
const pages = html.filter(
  (file) => /dist\/pages\/[^/]+\/index\.html$/.test(file) && !file.includes("press-coverage-2"),
);
const legal = html.filter((file) => /dist\/legal\/[^/]+\/index\.html$/.test(file));
const redirects = existsSync("dist/_redirects") ? readFileSync("dist/_redirects", "utf8") : "";

const problems = [];
if (articles.length !== 25) problems.push(`expected 25 articles, found ${articles.length}`);
if (pages.length !== 25) problems.push(`expected 25 pages, found ${pages.length}`);
if (legal.length !== 5) problems.push(`expected 5 legal pages, found ${legal.length}`);
if (!existsSync("dist/index.html") && !existsSync("dist/index.html")) problems.push("missing home");
if (!existsSync("dist/index.html")) problems.push("missing dist/index.html");
const press = "dist/pages/press-coverage-2/index.html";
if (!existsSync(press) || !readFileSync(press, "utf8").includes('url=/')) {
  problems.push("press URL is missing its meta-refresh redirect");
}
if (!redirects.includes("/products/*")) problems.push("missing product redirects");
if (!redirects.includes("/collections/*")) problems.push("missing collection redirects");
if (!redirects.includes("/policies/*")) problems.push("missing policy redirects");
if (!redirects.includes("/cart")) problems.push("missing cart redirect");
if (!redirects.includes("press-coverage-2")) problems.push("missing press redirect");

const toolbarHit = files.find((file) => {
  if (!/\.(html|js|css|mjs)$/.test(file)) return false;
  const text = readFileSync(file, "utf8");
  return text.includes("astro-dev-toolbar") || text.includes("dev-toolbar");
});
if (toolbarHit) problems.push(`Astro dev toolbar found in production output: ${toolbarHit}`);

const productRedirect = "dist/products/hydra-max-smart-hydration-for-modern-life/index.html";
const collectionRedirect = "dist/collections/glp-1-support/index.html";
for (const file of [productRedirect, collectionRedirect, "dist/policies/refund-policy/index.html", "dist/cart/index.html"]) {
  if (!existsSync(file)) problems.push(`missing static redirect ${file}`);
  else if (!readFileSync(file, "utf8").includes('http-equiv="refresh"')) {
    problems.push(`static redirect missing meta refresh: ${file}`);
  }
}
const css = files.find((file) => file.endsWith(".css") && file.includes("/_astro/"));
if (!css) problems.push("missing built css");
else {
  const sheet = readFileSync(css, "utf8");
  if (!sheet.includes("#1b2836") || !sheet.includes("#d4af37")) {
    problems.push("built css is missing navy #1b2836 or gold #d4af37");
  }
}
const gmailHit = html.find((file) => readFileSync(file, "utf8").includes("gmail.com"));
if (gmailHit) problems.push(`personal Gmail still in built HTML: ${gmailHit}`);

if (problems.length) {
  console.error(problems.join("\n"));
  process.exit(1);
}

console.log(`ok articles=${articles.length} pages=${pages.length} legal=${legal.length} html=${html.length}`);
