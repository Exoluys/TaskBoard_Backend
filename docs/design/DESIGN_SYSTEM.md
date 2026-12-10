# Kanly — Forest Minimal Design System

> **Purpose:** Authoritative reference of Kanly's verified CSS tokens, typography, spacing, borders, and shadows from `taskboard_frontend/src/app/globals.css` and `taskboard_frontend/src/app/layout.tsx`.

---

## 1. Visual Direction

**Forest Minimal** — warm natural neutrals paired with moss and deep woodland green. Calm, editorial, functional, and restrained. No heavy drop shadows, neon accents, or decorative gradients.

---

## 2. Color Tokens (`:root` in `src/index.css`)

### Surfaces & Brand
| Token | Hex | Usage |
|---|---|---|
| `--bg-main` | `#F3F4EC` | App canvas background |
| `--surface-primary` | `#FAFAF6` | Cards, modals, drawers, secondary buttons |
| `--surface-secondary` | `#E6EBDD` | Sidebar background, disabled inputs, badges, skeletons |
| `--sage-soft` | `#B2C2A5` | Member avatar fill |
| `--moss` | `#829777` | Focus rings, accent hover, column indicator dot |
| `--primary-green` | `#536B4F` | Primary buttons, caret color |
| `--forest` | `#344936` | Primary text, primary button hover, brand wordmark |
| `--white` | `#FFFFFF` | Input backgrounds, primary button text |

### Text & Borders
| Token | Hex | Usage |
|---|---|---|
| `--text-primary` | `#344936` | Headings, body copy |
| `--text-secondary` | `#747D70` | Subtitles, labels, secondary nav |
| `--text-muted` | `#747D70` | Captions, due dates, task counts |
| `--border` | `#E1E5DA` | Default 1px borders |
| `--border-strong` | `#D4DCCF` | Hover borders, dashed empty states, scrollbars |
| `--accent` | `#829777` | Task card hover border |

### Priority Semantics
| Priority | Background | Text | Border |
|---|---|---|---|
| `low` | `--priority-low-bg: #E6EBDD` | `--priority-low-text: #344936` | `--priority-low-border: #D4DCCF` |
| `medium` | `--priority-medium-bg: #F4EFE2` | `--priority-medium-text: #7A5C28` | `--priority-medium-border: #E2D8BF` |
| `high` | `--priority-high-bg: #F5EAE1` | `--priority-high-text: #944A24` | `--priority-high-border: #E5CFC0` |
| `urgent` | `--priority-urgent-bg: #F4E6E6` | `--priority-urgent-text: #8F3838` | `--priority-urgent-border: #E2C6C6` |

---

## 3. Typography, Radii & Shadows

- **Font Family:** `'Plus Jakarta Sans', system-ui, -apple-system, BlinkMacSystemFont, sans-serif` (loaded from Google Fonts in `src/app/layout.tsx`, weights 400, 500, 600, 700).
- **Utility Classes:** `.tabular-nums` (`font-variant-numeric: tabular-nums`), `.eyebrow` (`0.6875rem`, weight 600, uppercase, `0.08em` tracking).
- **Border Radii:** `--radius-sm: 6px`, `--radius-md: 8px`, `--radius-lg: 10px`.
- **Shadows:**
  - `--shadow-subtle: 0 1px 2px rgba(52, 73, 54, 0.04)`
  - `--shadow-elevated: 0 8px 24px rgba(52, 73, 54, 0.08)`
  - `--shadow-drawer: -8px 0 32px rgba(52, 73, 54, 0.08)`
