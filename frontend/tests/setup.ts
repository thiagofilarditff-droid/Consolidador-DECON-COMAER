import "fake-indexeddb/auto";
import "@testing-library/jest-dom/vitest";
import { cleanup } from "@testing-library/react";
import { clear } from "idb-keyval";
import { afterEach } from "vitest";

afterEach(async () => {
  cleanup();
  try {
    await clear();
  } catch {
    /* mocks de idb-keyval podem rejeitar */
  }
});
