import { describe, expect, it } from "vitest";

import recipe from "../../../src/capaggregator/home/integrations/render-layers.json";
import { alertLayers } from "@/lib/alertLayers";

/**
 * The /integrations/ page tells a geomanager admin to paste
 * src/capaggregator/home/integrations/render-layers.json (rendered on the
 * page) into a Vector Tile Layer. External
 * sites should look like our own map, so the recipe must be our layer specs
 * minus the two keys geomanager's viewer owns.
 */
describe("geomanager render-layers recipe", () => {
  it("is our own alert layers without id and source", () => {
    const ours = alertLayers().map((layer) => {
      const { id: _id, source: _source, ...rest } = layer as Record<string, unknown>;
      return rest;
    });
    expect(recipe).toEqual(ours);
  });

  it("sets no layer ids (the viewer only makes its own generated ids clickable)", () => {
    for (const layer of recipe as Record<string, unknown>[]) {
      expect(layer).not.toHaveProperty("id");
    }
  });

  it("uses plain-number opacities (the viewer rescales opacity expressions)", () => {
    for (const layer of recipe as { paint: Record<string, unknown> }[]) {
      for (const [key, value] of Object.entries(layer.paint)) {
        if (key.endsWith("-opacity")) expect(typeof value).toBe("number");
      }
    }
  });
});
