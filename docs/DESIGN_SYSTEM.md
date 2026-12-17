# Design System & Accessibility Specification — Vinay

## 1. Visual Direction
Vinay is designed as a **calm, trustworthy, botanical-clinical Ayurvedic interface**—never flashy, never cluttered, and never reliant on decorative glass effects or gratuitous animations.

### Core Color Tokens
| Token | Hex | Usage |
| :--- | :--- | :--- |
| `--color-primary` | `#315B46` | Primary CTAs, active tabs, doctor workspace highlights (Deep Ayurvedic Forest) |
| `--color-sage` | `#8FAE94` | Secondary accents, subtle borders, active pills, botanical indicators |
| `--color-bg` | `#F7F6F0` | Warm parchment-neutral page background reducing glare for elderly eyes |
| `--color-accent` | `#B99563` | Warm brass/sandalwood accents, priority/highlight markers (paired with dark text) |
| `--color-text` | `#26332D` | Primary body & heading text (high contrast >= 10:1 on `#FFFFFF` and `#F7F6F0`) |
| `--color-surface` | `#FFFFFF` | Cards, forms, prescription previews, dialogs |

### Semantic Status Colors (Always Paired with Icon + Text Label)
- **Success:** `#1F6E43` on `#EAF6EF`
- **Warning / Waiting:** `#9A5B13` on `#FEF5E7`
- **Error / Urgent:** `#B42318` on `#FEECEB`
- **Info:** `#1D4ED8` on `#EFF6FF`

---

## 2. Typography & Bilingual Support
- **Latin (`en`):** `Inter` (loaded via `next/font/google` with fallback system sans).
- **Devanagari (`ne`):** `Noto Sans Devanagari` with generous line-height (`1.6`–`1.75` for Nepali body copy so matras/diacritics never clip).
- **Minimum Sizes:** Body text minimum `16px` (`18px` recommended on primary patient actions for elderly readability).

---

## 3. Ergonomics & Accessibility Standards (WCAG 2.1 AA+)
- **Touch Targets:** Minimum `44x44 CSS px` for every button, slot chip, tab, and dose check-off control.
- **Responsive Breakpoints Tested:** `320px`, `375px`, `390px`, `768px`, `1024px`, `1440px`.
- **Patient Mobile Navigation:** Exactly 4 bottom tabs (`Home`, `Visits`, `Records`, `Profile`) + prominent `Ask Doctor` CTA on `Home`.
- **Doctor Workspace:** Desktop/tablet collapsible sidebar, keyboard shortcuts for queue advance & consultation drafting, clear autosave indicator (`Saving...` / `Saved at HH:MM`), zero horizontal scroll on `1024px+`.
- **Reduced Motion & Zoom:** Honor `prefers-reduced-motion: reduce`; layout remains usable at `200%` browser text zoom.
- **Emergency Visibility:** Persistent, unmistakable non-alarmist emergency guidance strip on booking, urgent request, and messaging pages clarifying Vinay is not an emergency service.
