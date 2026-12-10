import { test } from "node:test";
import assert from "node:assert/strict";
import { checkDependencyLicenses } from "../check-wiki-dependencies.mjs";

const packageAt = (version, license, overrides = {}) => ({
  version, license, resolved: `https://registry.npmjs.org/example/-/example-${version}.tgz`,
  integrity: "sha512-c29tZXRoaW5n", ...overrides,
});
const lock = (packages = {}) => ({ lockfileVersion: 3, packages: { "": { name: "wiki" }, ...packages } });

test("同一依赖升级可保留已审版本的许可证", () => {
  const before = lock({ "node_modules/example": packageAt("1.0.0", "LGPL-3.0-or-later") });
  const after = lock({ "node_modules/example": packageAt("1.1.0", "LGPL-3.0-or-later") });
  assert.deepEqual(checkDependencyLicenses(before, after), [
    { name: "example", version: "1.1.0", license: "LGPL-3.0-or-later" },
  ]);
});

test("已知许可证的新依赖可进入构建", () => {
  const after = lock({ "node_modules/example": packageAt("1.0.0", "MIT") });
  assert.equal(checkDependencyLicenses(lock(), after).length, 1);
  assert.deepEqual(checkDependencyLicenses(after, after), []);
});

test("npm 安装别名不能将原实际包的许可证例外转给另一包", () => {
  const license = "LGPL-3.0-or-later";
  const before = lock({ "node_modules/alias": packageAt("1.0.0", license, { name: "example" }) });
  const after = lock({ "node_modules/alias": packageAt("1.1.0", license, {
    name: "replacement", resolved: "https://registry.npmjs.org/replacement/-/replacement-1.1.0.tgz",
  }) });
  assert.throws(() => checkDependencyLicenses(before, after), /replacement.*许可证需要人工核对/);
});

test("仅改锁文件包名时仍核对实际发布包身份", () => {
  const original = packageAt("1.0.0", "MIT", { name: "example" });
  const before = lock({ "node_modules/alias": original });
  const after = lock({ "node_modules/alias": { ...original, name: "replacement" } });
  assert.throws(() => checkDependencyLicenses(before, after), /缺少可核验的 npm 发布来源/);
});

test("未声明或需人工确认的许可证及来源被拒绝", () => {
  for (const license of [undefined, "UNLICENSED", "SEE LICENSE IN LICENSE", "LGPL-3.0-or-later"]) {
    assert.throws(() => checkDependencyLicenses(lock(), lock({
      "node_modules/example": packageAt("1.0.0", license),
    })), /许可证需要人工核对/);
  }
  for (const overrides of [{ resolved: "file:../example" }, { integrity: null }, { link: true }]) {
    assert.throws(() => checkDependencyLicenses(lock(), lock({
      "node_modules/example": packageAt("1.0.0", "MIT", overrides),
    })), /缺少可核验的 npm 发布来源/);
  }
});
