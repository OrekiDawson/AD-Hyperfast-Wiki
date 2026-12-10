import { createHash } from "node:crypto"
import fs from "node:fs"
import path from "node:path"

const root = process.cwd()
const errors = []
const lock = JSON.parse(fs.readFileSync(new URL("./fonts.lock.json", import.meta.url), "utf8"))
const 子集与许可摘要 = JSON.parse(fs.readFileSync(new URL("./noto-subsets.lock.json", import.meta.url), "utf8"))
const bundledFamilies = new Set(["MiSans Variable", "MiSans TC Variable", "Oreki Noto CJK", "Oreki Noto CJK TC", "Oreki JetBrains Mono"])
const notoFile = /^noto-sans-(?:sc|tc)-[a-z0-9-]+-wght-normal\.woff2$/
const misansFile = /misans.*\.(?:ttf|otf|woff2?|zip)$/i
const verifyCssFontUrls = (text, file, publishedNoto) => {
  for (const [, face] of text.matchAll(/@font-face\s*\{([^}]*)\}/gi)) {
    for (const [, value] of face.matchAll(/url\(\s*["']?([^"')]+)["']?\s*\)/gi)) {
      if (/^\/static\/fonts\/[\w.-]+$/.test(value)) {
        const filename = path.basename(value)
        if (filename === "JetBrainsMono.woff2") continue
        if (notoFile.test(filename) && Object.hasOwn(子集与许可摘要, filename)) {
          publishedNoto?.add(filename)
          continue
        }
      }
      if (/^(?:\.\/)?fonts\/KaTeX_[\w-]+\.(?:woff2?|ttf)$/.test(value)) continue
      errors.push("非许可字体资源：" + file + "：" + value)
    }
  }
}
const configFiles = ["quartz.config.yaml"]
  .map((file) => path.join(root, file))
  .filter((file) => fs.existsSync(file))
const configs = configFiles.map((file) => ({ file, text: fs.readFileSync(file, "utf8") }))
const config = configs.find(({ file }) => path.basename(file) === "quartz.config.yaml")?.text || ""
const packageJson = JSON.parse(fs.readFileSync(path.join(root, "package.json"), "utf8"))
const deps = { ...(packageJson.dependencies || {}), ...(packageJson.devDependencies || {}) }

for (const { file, text } of configs) {
  if (/quartz-fonts|fontOrigin:\s*["']?(?:googleFonts|local|selfHosted)["']?/.test(text))
    errors.push(`Quartz 自定义网页字体插件或字体来源仍在配置中：${path.basename(file)}`)
  if (/Source Sans|Schibsted|IBM Plex|Google Sans|Roboto|Noto Sans|font-family:\s*["'][^"']+["']/i.test(text))
    errors.push(`配置中重新引入了固定网页字体：${path.basename(file)}`)
}
if (process.argv[2] !== "--built" && deps["@quartz-community/quartz-fonts"])
  errors.push("package.json 仍依赖 @quartz-community/quartz-fonts")
const styles = fs.readFileSync(path.join(root, "quartz/styles/custom.scss"), "utf8")
if (!/--headerFont:\s*var\(--bodyFont\)/.test(styles) || !/--bodyFont:\s*var\(--oreki-misans\)/.test(styles)
  || !/--oreki-misans:\s*"MiSans Variable", MiSans/.test(styles)
  || !/--codeFont:\s*"JetBrains Mono",\s*"Oreki JetBrains Mono",\s*ui-monospace,\s*monospace\s*;/.test(styles))
  errors.push("正文、标题或代码未绑定约定的字体栈")
if (!/:where\(body, body \*\)[\s\S]*?font-family:\s*var\(--bodyFont\)\s*!important/.test(styles))
  errors.push("普通文本没有在叶子节点使用界面字体栈")
if (!/:where\(pre, pre \*, code, code \*, kbd, kbd \*, samp, samp \*\)[\s\S]*?font-family:\s*var\(--codeFont\)\s*!important/.test(styles))
  errors.push("程序代码没有明确绑定等宽字体")
if (/fonts\.(googleapis|gstatic)\.com|use\.typekit\.net|@import\s+url\(/i.test(styles))
  errors.push("自定义样式仍加载远程字体")

// 本仓库维护的 Quartz 样式属于公开构建输入；.quartz-build 还包含上游
// 未启用的字体加载分支，不能把那部分源码误当成本站的配置或构建输出。
const walkSource = (dir) => fs.readdirSync(dir, { withFileTypes: true }).flatMap((entry) => {
  const file = path.join(dir, entry.name)
  return entry.isDirectory() ? walkSource(file) : [file]
})
const ownedStyleRoot = path.join(root, "quartz", "styles")
for (const file of fs.existsSync(ownedStyleRoot) ? walkSource(ownedStyleRoot) : []) {
  if (!/\.(css|scss|sass|ts|tsx|js|jsx)$/.test(file)) continue
  const text = fs.readFileSync(file, "utf8")
  if (/fonts\.(googleapis|gstatic)\.com|use\.typekit\.net|@import\s+url\(/i.test(text))
    errors.push(`Quartz 源码仍加载远程字体：${path.relative(root, file)}`)
  verifyCssFontUrls(text, path.relative(root, file))
  const fontValues = [...text.matchAll(/font-family\s*:\s*([^;{}]+)/gi)].map(([, value]) => value.trim())
  for (const value of fontValues) {
    if (/^var\(--(?:body|header|code)Font\)/i.test(value)) continue
    const quotedFamilies = [...value.matchAll(/["']([^"']+)["']/g)].map(([, family]) => family)
    if (quotedFamilies.some((family) => !/^KaTeX_/i.test(family) && !bundledFamilies.has(family))
      || /Source Sans|Schibsted|IBM Plex|Google Sans|Roboto|Noto Sans|Inter|Open Sans|Lato|Poppins|Nunito/i.test(value))
      errors.push(`Quartz 源码存在固定网页字体声明：${path.relative(root, file)}`)
  }
}

const sourceFiles = []
const walkMarkdown = (dir) => fs.readdirSync(dir, { withFileTypes: true }).forEach((entry) => {
  const file = path.join(dir, entry.name)
  if (entry.isDirectory()) walkMarkdown(file)
  else if (entry.name.endsWith('.md')) sourceFiles.push(file)
})
walkMarkdown(path.join(root, 'content'))
const plainScientific = /^(?:[\d.,]+|\\text\{e\}|\\mathrm\{e\}|e|\\,|~|\s)+$/
for (const file of sourceFiles) {
  const text = fs.readFileSync(file, 'utf8')
  for (const [, value] of text.matchAll(/(?<!\$)\$([^$\n]+)\$(?!\$)/g)) {
    if (plainScientific.test(value))
      errors.push(`纯科学记数法不得使用 KaTeX 衬线字体，请改为普通文本：${path.relative(root, file)}：${value}`)
  }
  const numericCode = [...text.matchAll(/`([^`]+)`/g)].map((match) => match[1])
    .filter((value) => value.length <= 80 && /^[\s\d.eE+\-−×x^*/()→←=]+$/.test(value)
      && /(?:(?<![A-Za-z0-9])(?:\d{1,3}(?:\.\d+)?)\s*[eE][+-]?\d+(?![A-Za-z0-9])|(?<!\d)e\d{2,}|(?<![A-Za-z0-9])\d{1,3}(?:\.\d+)?\s*[×x]\s*10\^\d)/.test(value))
  if (numericCode.length) errors.push(`科学记数法不得使用行内代码：${path.relative(root, file)}：${numericCode.join('|')}`)
}

if (process.argv[2] === "--built") {
  const publicDir = path.resolve(root, process.argv[3] || "public")
  const publishedNoto = new Set()
  const walk = (dir) => fs.readdirSync(dir, { withFileTypes: true }).flatMap((entry) => {
    const file = path.join(dir, entry.name)
    return entry.isDirectory() ? walk(file) : [file]
  })
  if (!fs.existsSync(publicDir)) errors.push(`构建产物目录不存在：${publicDir}`)
  else for (const file of walk(publicDir)) {
    if (misansFile.test(path.basename(file))) errors.push("公开产物包含 MiSans 文件：" + file)
    if (!/\.(html|css)$/i.test(file)) continue
    const text = fs.readFileSync(file, "utf8")
    if (file.endsWith(".css")) verifyCssFontUrls(text, path.relative(publicDir, file), publishedNoto)
    if (/fonts\.(googleapis|gstatic)\.com|use\.typekit\.net/i.test(text))
      errors.push(`构建产物仍请求第三方网页字体：${path.relative(publicDir, file)}`)
    if (/font-family\s*:[^;]*(?:Source Sans|Schibsted|IBM Plex|Google Sans|Roboto|Inter|Open Sans|Lato|Poppins|Nunito)/i.test(text))
      errors.push(`构建产物仍包含普通网页字体声明：${path.relative(publicDir, file)}`)
  }
  const fontDir = path.join(publicDir, "static", "fonts")
  for (const locale of ["sc", "tc"]) {
    if (![...publishedNoto].some((filename) => filename.startsWith("noto-sans-" + locale + "-"))) {
      errors.push("公开构建缺少地区字体声明：" + locale)
    }
    const license = "NotoSans-" + locale.toUpperCase() + "-OFL.txt"
    if (!Object.hasOwn(子集与许可摘要, license) || !fs.existsSync(path.join(fontDir, license))) {
      errors.push("公开构建缺少已锁定的地区字体许可：" + locale)
    }
  }
  const expectedFonts = {
    ...Object.fromEntries(Object.entries(lock)
      .filter(([name]) => !name.endsWith(".tgz")).map(([name, [, digest]]) => [name, digest])),
    ...子集与许可摘要,
  }
  for (const [name, digest] of Object.entries(expectedFonts)) {
    const file = path.join(fontDir, name)
    if (!fs.existsSync(file) || createHash("sha256").update(fs.readFileSync(file)).digest("hex") !== digest) {
      errors.push("公开构建缺少固定版本的字体或许可：" + name)
    }
    if (notoFile.test(name) && !publishedNoto.has(name)) {
      errors.push("公开构建缺少对应的 WOFF2 字体声明：" + name)
    }
  }
}

if (errors.length) {
  console.error(errors.join("\n"))
  process.exit(1)
}
console.log("OK MiSans 本机字体、同源回退及 KaTeX 隔离")
