import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";
import Dashboard from "@/app/repo/[id]/page";
import { State } from "@/components/ui";
import { api } from "@/lib/api";

vi.mock("next/navigation", () => ({ useParams: () => ({ id: "1" }) }));
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

test("shows loading and error states", () => {
  render(<State q={{ isLoading: true, error: null }} />);
  expect(screen.getByRole("status").textContent).toContain("Loading");
  cleanup();
  render(<State q={{ isLoading: false, error: new Error("boom") }} />);
  expect(screen.getByRole("alert").textContent).toBe("boom");
});
test("surfaces API error detail", async () => {
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response('{"detail":"bad url"}', { status: 422 })));
  await expect(api("/x")).rejects.toThrow("bad url");
});
test("dashboard reports an unfinished analysis", async () => {
  vi.stubGlobal("ResizeObserver", class { observe() {} unobserve() {} disconnect() {} });
  vi.stubGlobal("fetch", vi.fn(async () => new Response('{"detail":"No successful analysis yet"}', { status: 409 })));
  render(<QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}><Dashboard /></QueryClientProvider>);
  expect((await screen.findByRole("alert")).textContent).toContain("No successful analysis");
});
