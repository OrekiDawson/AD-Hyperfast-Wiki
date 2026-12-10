import { spawnSync } from "node:child_process"
import { createHash } from "node:crypto"
import { mkdir, mkdtemp, readFile, rename, unlink, rmdir, writeFile } from "node:fs/promises"
import { tmpdir } from "node:os"
import { join } from "node:path"

const [目标字体目录, 样式文件] = process.argv.slice(2)
if (!目标字体目录 || !样式文件) throw new Error("用法：node scripts/prepare-fonts.mjs <构建副本字体目录> <排版样式>")

const lock = JSON.parse(await readFile(new URL("./fonts.lock.json", import.meta.url), "utf8"))
const subsetDigests = JSON.parse(await readFile(new URL("./noto-subsets.lock.json", import.meta.url), "utf8"))
const cache = process.env.OREKI_FONT_CACHE || join(tmpdir(), "oreki-official-font-cache")

async function readCache(filename) {
  try {
    return await readFile(filename)
  } catch (error) {
    if (error.code !== "ENOENT") throw error
    return undefined
  }
}

function matchesDigest(bytes, expected) {
  return bytes !== undefined && createHash("sha256").update(bytes).digest("hex") === expected
}

async function getFont(filename, url, digest) {
  const cached = join(cache, digest + "-" + filename)
  const versioned = await readCache(cached)
  if (matchesDigest(versioned, digest)) return versioned

  // 兼容已有离线缓存，只有原始字节通过校验才可使用。
  let bytes = await readCache(join(cache, filename))
  if (process.env.OREKI_FONT_OFFLINE === "1") {
    if (matchesDigest(bytes, digest)) return bytes
    throw new Error("离线字体缓存缺失或 SHA-256 不匹配：" + filename)
  }
  if (!matchesDigest(bytes, digest)) {
    const response = await fetch(url, { signal: AbortSignal.timeout(60_000) })
    if (!response.ok) throw new Error("下载 " + filename + " 失败（HTTP " + response.status + "）")
    bytes = Buffer.from(await response.arrayBuffer())
    if (!matchesDigest(bytes, digest)) throw new Error("字体资源 SHA-256 不匹配：" + filename)
  }

  const temporaryDirectory = await mkdtemp(join(cache, ".wiki-font-"))
  const temporary = join(temporaryDirectory, filename)
  try {
    await writeFile(temporary, bytes, { flag: "wx" })
    await rename(temporary, cached)
  } finally {
    await unlink(temporary).catch((error) => { if (error.code !== "ENOENT") throw error })
    await rmdir(temporaryDirectory)
  }
  return bytes
}

function tar(archive, args) {
  const result = spawnSync("tar", args, { input: archive, maxBuffer: 12 * 1024 * 1024 })
  if (result.error || result.status !== 0) {
    throw new Error("无法读取锁定的 Noto 字体包：" + (result.error?.message || result.stderr.toString()))
  }
  return result.stdout
}

function cjkCoverage(unicodeRanges) {
  const blocks = [[0x2e80, 0x9fff], [0xf900, 0xfaff], [0x20000, 0x323af]]
  return unicodeRanges.split(",").flatMap((range) => {
    const match = /^U\+([\da-f]+)(?:-([\da-f]+))?$/i.exec(range.trim())
    if (!match) throw new Error("锁定字体包 Unicode 范围格式无效：" + range)
    const first = Number.parseInt(match[1], 16)
    const last = Number.parseInt(match[2] || match[1], 16)
    return blocks.flatMap(([start, end]) => {
      const from = Math.max(first, start)
      const to = Math.min(last, end)
      if (from > to) return []
      return ["U+" + from.toString(16) + (from === to ? "" : "-" + to.toString(16))]
    })
  }).join(",")
}

async function stageNoto(archive, locale, family) {
  const source = tar(archive, ["-xzOf", "-", "package/wght.css"]).toString("utf8")
  const css = [...source.matchAll(/@font-face\s*\{[^}]+\}/g)].flatMap(([face]) => {
    const ranges = /unicode-range:\s*([^;]+);/.exec(face)
    if (!ranges) throw new Error("锁定 Noto 字体声明缺少 Unicode 范围：" + locale)
    const cjk = cjkCoverage(ranges[1])
    return cjk ? [face.replace(ranges[0], "unicode-range: " + cjk + ";")] : []
  }).join("\n")
  const paths = [...css.matchAll(/url\(\.\/files\/(noto-sans-[a-z]{2}-[a-z0-9-]+-wght-normal\.woff2)\)/g)]
    .map(([, filename]) => filename)
  if (!paths.length || new Set(paths).size !== paths.length
      || paths.some((filename) => !filename.startsWith("noto-sans-" + locale + "-"))) {
    throw new Error("锁定 Noto 字体包的 CSS 与字体清单不一致：" + locale)
  }
  // 固定归档已校验 SHA-256。只展开声明的普通文件成员。
  const members = paths.map((filename) => "package/files/" + filename)
  tar(archive, ["-xzf", "-", "-C", 目标字体目录, "--strip-components", "2", ...members])
  for (const filename of paths) {
    const bytes = await readFile(join(目标字体目录, filename))
    if (!matchesDigest(bytes, subsetDigests[filename])) {
      throw new Error("Noto 字体子集 SHA-256 不匹配：" + filename)
    }
  }
  const license = tar(archive, ["-xzOf", "-", "package/LICENSE"])
  const licenseName = "NotoSans-" + locale.toUpperCase() + "-OFL.txt"
  if (!matchesDigest(license, subsetDigests[licenseName])) {
    throw new Error("Noto 许可 SHA-256 不匹配：" + licenseName)
  }
  await writeFile(join(目标字体目录, licenseName), license, { flag: "wx" })
  return css.replaceAll("./files/", "/static/fonts/").replace(
    /font-family: 'Noto Sans (?:SC|TC) Variable';/g, "font-family: '" + family + "';"
  )
}

if (process.env.OREKI_FONT_OFFLINE !== "1") await mkdir(cache, { recursive: true })
await mkdir(目标字体目录)
const fallbackStyles = []
for (const [filename, [url, digest]] of Object.entries(lock)) {
  const bytes = await getFont(filename, url, digest)
  if (filename.startsWith("noto-sans-")) {
    const locale = filename.split("-")[2]
    const family = locale === "sc" ? "Oreki Noto CJK" : "Oreki Noto CJK TC"
    fallbackStyles.push(await stageNoto(bytes, locale, family))
  } else {
    await writeFile(join(目标字体目录, filename), bytes, { flag: "wx" })
  }
}
const original = await readFile(样式文件, "utf8")
await writeFile(样式文件, original + "\n" + fallbackStyles.join("\n"), "utf8")
