import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

// Keep explicit, conventional SPDX identifiers for dependencies new to this build.
// Existing dependencies may retain the same license already present on main.
const permissiveLicenses = new Set([
  "0BSD", "Apache-2.0", "BlueOak-1.0.0", "BSD-2-Clause", "BSD-3-Clause", "CC0-1.0", "ISC", "MIT", "Unlicense",
]);

function readPackages(lock) {
  if (lock?.lockfileVersion !== 3 || !lock.packages?.[""]) {
    throw new Error("需要可核验的 npm v3 锁文件");
  }
  return lock.packages;
}

function publishedPackage(entry) {
  return /^https:\/\/registry\.npmjs\.org\/((?:@[a-z0-9._-]+\/)?[a-z0-9._-]+)\/-\/[a-z0-9._+-]+\.tgz$/iu
    .exec(entry.resolved ?? "")?.[1];
}

export function checkDependencyLicenses(before, after) {
  const previous = readPackages(before);
  const updated = readPackages(after);
  const previousLicenses = new Map();
  for (const [path, pkg] of Object.entries(previous)) {
    const name = path && publishedPackage(pkg);
    if (!name || !pkg.license || (pkg.name && pkg.name !== name)) continue;
    if (!previousLicenses.has(name)) previousLicenses.set(name, new Set());
    previousLicenses.get(name).add(pkg.license);
  }

  const checked = [];
  for (const [path, pkg] of Object.entries(updated)) {
    if (!path) continue;
    const old = previous[path];
    if (old && ["name", "version", "license", "integrity", "resolved", "link"].every(key => old[key] === pkg[key])) {
      continue;
    }
    const name = publishedPackage(pkg);
    if (pkg.link || !name || (pkg.name && pkg.name !== name) ||
        !/^sha512-[A-Za-z0-9+/]+={0,2}$/u.test(pkg.integrity ?? "")) {
      throw new Error(`${path} 缺少可核验的 npm 发布来源或完整性摘要`);
    }
    if (!permissiveLicenses.has(pkg.license) && !previousLicenses.get(name)?.has(pkg.license)) {
      throw new Error(`${name}@${pkg.version} 的许可证需要人工核对：${pkg.license ?? "未声明"}`);
    }
    checked.push({ name, version: pkg.version, license: pkg.license });
  }
  return checked;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const [baseLock, candidateLock] = process.argv.slice(2);
  const readLock = file => JSON.parse(readFileSync(file, "utf8"));
  const checked = checkDependencyLicenses(readLock(baseLock), readLock(candidateLock));
  for (const { name, version, license } of checked) console.log(`${name}@${version} ${license}`);
  console.log(`依赖许可证与来源检查通过，共 ${checked.length} 项新增或变更条目。`);
}
