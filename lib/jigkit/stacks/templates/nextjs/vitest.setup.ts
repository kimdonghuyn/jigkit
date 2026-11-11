import { vi } from "vitest";
import "@testing-library/jest-dom/vitest";

// `server-only` throws outside React Server Components; server modules are unit-tested here, so it is a no-op.
vi.mock("server-only", () => ({}));
