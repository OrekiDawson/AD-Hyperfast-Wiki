import { createHash } from "node:crypto"
import { mkdir, mkdtemp, readFile, rename, unlink, rmdir, writeFile } from "node:fs/promises"
import { tmpdir } from "node:os"
import { join } from "node:path"

const 目标字体目录 = process.argv[2]
if (!目标字体目录) throw new Error("用法：node scripts/prepare-fonts.mjs <构建副本字体目录>")

const lock = JSON.parse(await readFile(new URL("./fonts.lock.json", import.meta.url), "utf8"))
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

if (process.env.OREKI_FONT_OFFLINE !== "1") await mkdir(cache, { recursive: true })
await mkdir(目标字体目录)
for (const [filename, [url, digest]] of Object.entries(lock)) {
  const bytes = await getFont(filename, url, digest)
  await writeFile(join(目标字体目录, filename), bytes, { flag: "wx" })
}
