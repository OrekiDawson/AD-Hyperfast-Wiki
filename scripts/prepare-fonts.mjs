import { createHash } from "node:crypto"
import { mkdir, mkdtemp, readFile, rename, unlink, rmdir, writeFile } from "node:fs/promises"
import { tmpdir } from "node:os"
import { join } from "node:path"

const destination = process.argv[2]
if (!destination) throw new Error("用法：node scripts/prepare-fonts.mjs <构建副本字体目录>")

const lock = JSON.parse(await readFile(new URL("./fonts.lock.json", import.meta.url), "utf8"))
const cache = process.env.OREKI_FONT_CACHE || join(tmpdir(), "oreki-official-font-cache")

function verify(bytes, expected, filename) {
  if (createHash("sha256").update(bytes).digest("hex") !== expected) {
    throw new Error(`字体资源 SHA-256 不匹配：${filename}`)
  }
}

await mkdir(cache, { recursive: true })
await mkdir(destination)
for (const [filename, [url, digest]] of Object.entries(lock)) {
  const cached = join(cache, filename)
  let bytes
  try {
    bytes = await readFile(cached)
  } catch (error) {
    if (error.code !== "ENOENT") throw error
    if (process.env.OREKI_FONT_OFFLINE === "1") throw new Error(`离线字体缓存缺少 ${filename}`)
    const response = await fetch(url, { signal: AbortSignal.timeout(60_000) })
    if (!response.ok) throw new Error(`下载 ${filename} 失败（HTTP ${response.status}）`)
    bytes = Buffer.from(await response.arrayBuffer())
    verify(bytes, digest, filename)
    const temporaryDirectory = await mkdtemp(join(cache, ".wiki-font-"))
    const temporary = join(temporaryDirectory, filename)
    try {
      await writeFile(temporary, bytes, { flag: "wx" })
      await rename(temporary, cached)
    } finally {
      await unlink(temporary).catch((error) => { if (error.code !== "ENOENT") throw error })
      await rmdir(temporaryDirectory)
    }
  }
  verify(bytes, digest, filename)
  await writeFile(join(destination, filename), bytes, { flag: "wx" })
}
