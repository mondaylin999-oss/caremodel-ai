import { cpSync, existsSync, mkdirSync, readdirSync, readFileSync, rmSync, statSync, writeFileSync } from "node:fs";
import { dirname, join, relative, sep } from "node:path";
import { fileURLToPath } from "node:url";

const frontendDir = join(dirname(fileURLToPath(import.meta.url)), "..");
const repoRoot = join(frontendDir, "..");
const outDir = join(frontendDir, "out");
const docsDir = join(repoRoot, "docs");
const staticApiPath = join(docsDir, "static-api.js");
const nojekyllPath = join(docsDir, ".nojekyll");
const gitkeepPath = join(docsDir, ".gitkeep");

if (!existsSync(outDir)) {
  throw new Error("frontend/out is missing. Run npm run build:pages first.");
}
if (!existsSync(staticApiPath)) {
  throw new Error("docs/static-api.js is missing and must be preserved.");
}

const staticApi = readFileSync(staticApiPath);
const nojekyll = existsSync(nojekyllPath) ? readFileSync(nojekyllPath) : Buffer.from("");
const gitkeep = existsSync(gitkeepPath) ? readFileSync(gitkeepPath) : Buffer.from("\n");

for (const entry of readdirSync(docsDir)) {
  if (entry === "static-api.js" || entry === ".nojekyll" || entry === ".gitkeep") continue;
  rmSync(join(docsDir, entry), { recursive: true, force: true });
}

cpSync(outDir, docsDir, { recursive: true });
writeFileSync(staticApiPath, staticApi);
writeFileSync(nojekyllPath, nojekyll);
writeFileSync(gitkeepPath, gitkeep);

function walk(dir, files = []) {
  for (const entry of readdirSync(dir)) {
    const full = join(dir, entry);
    if (statSync(full).isDirectory()) walk(full, files);
    else files.push(full);
  }
  return files;
}

function scriptSrc(htmlPath) {
  const relDir = relative(docsDir, dirname(htmlPath));
  if (!relDir) return "./static-api.js";
  return `${relDir.split(sep).map(() => "..").join("/")}/static-api.js`;
}

for (const file of walk(docsDir)) {
  if (!file.endsWith(".html")) continue;
  let html = readFileSync(file, "utf8");
  if (html.includes("static-api.js")) continue;
  html = html.replace("<head>", `<head><script src="${scriptSrc(file)}"></script>`);
  writeFileSync(file, html);
}

mkdirSync(docsDir, { recursive: true });
console.log("Exported GitHub Pages demo to docs/ with /caremodel-ai base path.");
