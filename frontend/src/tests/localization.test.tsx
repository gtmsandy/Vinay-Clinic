import { describe, expect, it } from "vitest";
import enMessages from "../../messages/en.json";
import neMessages from "../../messages/ne.json";

describe("Bilingual Localization (EN / NE)", () => {
  it("keeps identical translation key structure across English and Nepali", () => {
    const enSections = Object.keys(enMessages).sort();
    const neSections = Object.keys(neMessages).sort();
    expect(enSections).toEqual(neSections);

    for (const section of enSections) {
      const enKeys = Object.keys(
        enMessages[section as keyof typeof enMessages]
      ).sort();
      const neKeys = Object.keys(
        neMessages[section as keyof typeof neMessages]
      ).sort();
      expect(enKeys).toEqual(neKeys);
    }
  });
});
