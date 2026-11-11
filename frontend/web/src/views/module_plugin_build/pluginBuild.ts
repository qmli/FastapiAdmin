/** VS Code 插件打包规则，对应仓库 scripts/package/release.js 与 package.js。 */

export type ReleaseChannel = "stable" | "pre-release";
export type VersionBump = "patch" | "minor" | "major" | "same" | "custom";
export type PackageMode = "install" | "package";

export const VERSION_PATTERN = /^\d+\.\d+\.\d+$/;
export const EXTENSION_NAME_PATTERN = /^[A-Za-z0-9][A-Za-z0-9._-]*$/;

export const TARGETS = [
  "win32-x64",
  "win32-arm64",
  "linux-x64",
  "linux-arm64",
  "linux-armhf",
  "darwin-x64",
  "darwin-arm64",
  "alpine-x64",
  "alpine-arm64",
] as const;

export const channelOptions = [
  { label: "正式版", value: "stable" },
  { label: "预发布版", value: "pre-release" },
];

export const targetOptions = TARGETS.map((value) => ({ label: value, value }));

export function channelLabel(channel: string) {
  return channelOptions.find((item) => item.value === channel)?.label ?? channel;
}

export function bumpLabel(bump: VersionBump) {
  if (bump === "patch") return "小版本";
  if (bump === "minor") return "中版本";
  if (bump === "major") return "大版本";
  if (bump === "same") return "保持不变";
  return "指定版本";
}

export function modeLabel(mode: PackageMode) {
  return mode === "package" ? "只打包" : "安装依赖并打包";
}

export function bumpVersion(current: string, bump: "patch" | "minor" | "major") {
  const [major, minor, patch] = current.split(".").map(Number);
  if (bump === "patch") return `${major}.${minor}.${patch + 1}`;
  if (bump === "minor") return `${major}.${minor + 1}.0`;
  return `${major + 1}.0.0`;
}

export function resolveVersion(current: string, bump: VersionBump, custom: string) {
  const base = current.trim();
  if (!VERSION_PATTERN.test(base)) return null;
  if (bump === "same") return base;
  if (bump === "custom") {
    const next = custom.trim();
    return VERSION_PATTERN.test(next) ? next : null;
  }
  return bumpVersion(base, bump);
}

export function artifactName(extensionName: string, target: string, version: string) {
  return `${extensionName}-${target}-${version}.vsix`;
}

export function releaseCommand(
  bump: VersionBump,
  version: string,
  channel: ReleaseChannel,
  mode: PackageMode
) {
  const versionArg = bump === "custom" ? version : bump;
  const channelArg = channel === "pre-release" ? "--pre-release" : "--stable";
  const skipInstall = mode === "package" ? " --no-install" : "";
  return `node scripts/package/release.js ${versionArg} ${channelArg}${skipInstall}`;
}

export function vsceCommand(extensionName: string, target: string, version: string) {
  return `vsce package --target ${target} -o ./${artifactName(extensionName, target, version)} --skip-license`;
}
