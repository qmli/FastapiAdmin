import { afterEach, expect, it, vi } from "vitest";

vi.mock("@/api/module_system/version", () => ({ default: {} }));
vi.mock("@stores", () => ({ useUserStore: vi.fn() }));
vi.mock("@utils", () => ({ Auth: { isLoggedIn: () => true }, StorageConfig: {} }));
vi.mock("element-plus", () => ({ ElNotification: vi.fn() }));

afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllEnvs();
  vi.unstubAllGlobals();
  vi.clearAllMocks();
  document.head.replaceChildren();
  localStorage.clear();
});

it("skips deployment polling in development", async () => {
  vi.resetModules();
  vi.stubEnv("DEV", true);
  document.head.innerHTML = '<script type="module" src="/web/src/main.ts"></script>';
  const fetchEntry = vi.fn();
  vi.stubGlobal("fetch", fetchEntry);

  const { startVersionPolling } = await import("@/utils/sys");
  startVersionPolling();

  expect(fetchEntry).not.toHaveBeenCalled();
});

it("checks the deployed entry under the Vite base and only signals a changed build", async () => {
  vi.resetModules();
  vi.useFakeTimers();
  vi.stubEnv("DEV", false);
  vi.stubEnv("BASE_URL", "/web");
  document.head.innerHTML = '<script type="module" src="/web/js/index.old.js"></script>';
  let scriptSrc = "/web/js/index.old.js";
  const fetchEntry = vi.fn(async (url: string) => ({
    ok: true,
    url,
    text: async () => `<script type="module" src="${scriptSrc}"></script>`,
  }));
  vi.stubGlobal("fetch", fetchEntry);

  const { ElNotification } = await import("element-plus");
  const { startVersionPolling } = await import("@/utils/sys");
  startVersionPolling();
  await vi.advanceTimersByTimeAsync(0);

  const entryUrl = new URL(fetchEntry.mock.calls[0]![0]);
  expect(entryUrl.origin).toBe(window.location.origin);
  expect(entryUrl.pathname).toBe("/web/index.html");
  expect(ElNotification).not.toHaveBeenCalled();

  scriptSrc = "./js/index.new.js";
  await vi.advanceTimersByTimeAsync(4 * 60 * 1000);
  expect(ElNotification).toHaveBeenCalledTimes(1);
});
