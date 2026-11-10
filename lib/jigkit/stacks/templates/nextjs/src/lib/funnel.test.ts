import { beforeEach, expect, it } from "vitest";
import { recorded, track } from "./funnel";

beforeEach(() => sessionStorage.clear());

it("records each step once, in order", () => {
  track("signup.start");
  track("signup.start"); // a re-render is not a second visit
  track("signup.done");
  expect(recorded()).toEqual(["signup.start", "signup.done"]);
});

it("counts a step again after the user went elsewhere", () => {
  track("shop.browse");
  track("shop.product");
  track("shop.browse");
  expect(recorded()).toEqual(["shop.browse", "shop.product", "shop.browse"]);
});
