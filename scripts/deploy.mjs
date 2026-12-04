#!/usr/bin/env node
/**
 * One-command deploy to Netlify, from the built folder (the generated data and basemaps are not in git).
 *
 *   node scripts/deploy.mjs             checks, typecheck, tests, build, then deploys to production
 *   node scripts/deploy.mjs --dry-run   only prints what it would do and runs the read-only checks
 *   node scripts/deploy.mjs --draft     deploys a preview URL instead of production
 *
 * Also available as `npm run deploy` inside apps/web. It never reads or writes a token: the Netlify login is
 * done once by the owner in the browser (`netlify login`).
 */
import { spawnSync } from "node:child_process";
import { existsSync, readFileSync, readdirSync, statSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const root = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const web = join(root, "apps", "web");
const dist = join(web, "dist");
const SITE_ID = process.env.NETLIFY_SITE_ID || "d61f2ba4-5e78-40e3-910f-f61a5203e53e"; // morelessdna, team martina-simoni
const dry = process.argv.includes("--dry-run");
const preview = process.argv.includes("--draft");
const shell = process.platform === "win32";

const step = (text) => console.log(`\n== ${text}`);
const fail = (text) => { console.error(`\nSTOP: ${text}`); process.exit(1); };
function run(command, args, cwd, { allowFail = false } = {}) {
  console.log(`$ ${command} ${args.join(" ")}${cwd === web ? "   (in apps/web)" : ""}`);
  if (dry) return { status: 0 };
  const result = spawnSync(command, args, { cwd, stdio: "inherit", shell });
  if (result.status !== 0 && !allowFail) fail(`${command} ${args[0] ?? ""} failed (exit ${result.status}).`);
  return result;
}
function folderSize(dir) {
  let total = 0;
  for (const name of readdirSync(dir)) {
    const p = join(dir, name);
    total += statSync(p).isDirectory() ? folderSize(p) : statSync(p).size;
  }
  return total;
}

step("1. Release data present (generated, not in git)");
const active = join(web, "public", "data", "releases", "active.json");
if (!existsSync(active)) {
  fail("apps/web/public/data/releases/active.json is missing. From pipeline/ run: python -m moreless export --release draft");
}
console.log(`active release: ${JSON.parse(readFileSync(active, "utf8")).active_release_id}`);
const basemaps = join(web, "public", "basemap");
if (!existsSync(basemaps)) console.warn("WARNING: apps/web/public/basemap is missing: the maps would have no background (python -m moreless basemap).");

step("2. Netlify CLI and login");
// `netlify status` exits with 1 when the folder is not linked to a site, even if the login is fine,
// so the login is read from its text ("Current Netlify User"), and nothing of it is printed.
const status = spawnSync("netlify", ["status"], { shell, encoding: "utf8" });
const loggedIn = /Current Netlify User/.test(status.stdout ?? "");
if (!loggedIn) {
  if (dry) console.warn("(dry run) Netlify CLI missing or not logged in: run `netlify login` and authorise in the browser.");
  else fail("Netlify CLI not installed or not logged in. Run `netlify login` once (authorise in the browser; no token is pasted anywhere).");
} else console.log("netlify CLI ok, logged in");

step("3. Typecheck, tests, build");
run("npx", ["tsc", "--noEmit"], web);
run("npx", ["vitest", "run"], web);
run("npm", ["run", "build"], web);

step("4. Built folder");
if (!dry) {
  if (!existsSync(join(dist, "index.html"))) fail("apps/web/dist/index.html is missing after the build.");
  console.log(`dist: ${(folderSize(dist) / 1e6).toFixed(0)} MB`);
}

step(preview ? "5. Deploy (preview URL, not production)" : "5. Deploy to production");
run("netlify", ["deploy", ...(preview ? [] : ["--prod"]), "--dir", "apps/web/dist", "--site", SITE_ID, "--no-build"], root);

console.log(dry ? "\nDry run finished: nothing was built or published." : "\nDone. Production: https://morelessdna.netlify.app");
