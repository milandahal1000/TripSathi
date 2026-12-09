# TripSathi — UI/UX &amp; System Design Specification

**Tagline:** Explore Nepal Your Way  
**Scope:** Personalized Nepal tourism recommendation, trip-planning, and destination discovery web application covering all 7 provinces of Nepal.

---

## 1. Visual Identity &amp; Design System

TripSathi pairs editorial Nepal travel photography with a calm, structured SaaS planning workspace.

### 1.1 Color Palette (Light Mode Primary)

- **Primary (Deep Forest Green):** `#003629` (`on-primary: #FFFFFF`, `primary-container: #1B4D3E`) — Primary CTAs, active navigation, and trust anchors.
- **Secondary (Warm Mountain Terracotta):** `#9E4300` (`on-secondary: #FFFFFF`, `secondary-container: #FF8843`) — Match scores, seasonal highlights, and secondary actions.
- **Tertiary (High-Altitude Sky Blue):** `#003247` (`info: #126588`) — Seasonal suitability indicators and map markers.
- **Surfaces &amp; Ink:**
  - Page Ground: `#FBF9F6` (`surface`)
  - Elevated Cards: `#FFFFFF` (`surface-container-lowest`) with `1px` `#C0C9C3` (`outline-variant`) border
  - Recessed Wells &amp; Form Inputs: `#F5F3F0` (`surface-container-low`)
  - Primary Ink: `#1B1C1A` (`on-surface`)
  - Muted / Secondary Ink: `#404945` (`on-surface-variant`, WCAG AA compliant)

### 1.2 Typography

- **Headlines (`Instrument Sans`):** `display-lg` (48px / 32px mobile), `headline-lg` (36px / 26px mobile), `headline-md` (24px), `title-lg` (20px).
- **Body &amp; UI (`Poppins`):** `title-md` (16px), `body-lg` (16px), `body-md` (14px), `body-sm` (12px), `label-lg` (14px), `label-md` (12px), `label-sm` (11px).
- **Tabular Data (`Red Hat Mono`):** `mono-md` (13px) with `tabular-nums` for NPR budgets, match percentages, durations, and ratings.

### 1.3 Layout, Spacing &amp; Shapes

- **Grid:** Fixed-max-width 12-column grid (`1280px` max-width, `24px` page margins, `24px` gutters) collapsing to a 4-column fluid grid (`16px` margins/gutters) on mobile (`390px`).
- **Spacing Scale:** `8px` base unit (`4px` half-step), `48px` section rhythm.
- **Corner Radii:** `16px` (`rounded-lg`) for cards/panels, `12px` (`rounded-md`) for buttons/inputs, `9999px` (`rounded-full`) for filter chips and badges.

---

## 2. Reusable Component Kit

- **Buttons:** `button-primary`, `button-secondary`, `button-tertiary`, `button-icon`, `button-with-icon`
- **Cards:** `card-elevated` (destination cards), `card-action` (explainable recommendation cards), `card-interactive` (province &amp; itinerary day cards)
- **Chips:** `chip-action` (filter toggles), `chip-input` (removable active filters), `chip-with-icon` (seasonal/category pills)
- **Searchbar:** `searchbar-standard`, `searchbar-with-suggestions`
- **Navigation Shell:** Sticky `64px` top header with brand mark, 7 primary app links, and user profile pill (`SG • Sita`).

---

## 3. Complete Screen Architecture (20 Screens)

### A. Public Discovery &amp; Authentication

1. **Home &amp; Discovery** — Hero search, featured destinations, and quick province entry.
2. **Landing Page** — Full-bleed Nepal Himalaya hero, "Explore Nepal Your Way" tagline, popular destinations, interest categories (Adventure, Nature, Culture, Religious, Wildlife, Relaxation), hidden gems preview, and "How it works".
3. **Login** — Email/password sign-in with password visibility toggle and registration link.
4. **Registration** — Account creation leading directly into the onboarding flow.

### B. Step-by-Step Onboarding Flow

5. **Onboarding: Welcome &amp; Language** — Post-registration welcome with English / नेपाली (Nepali) language selection.
6. **Onboarding: Travel Interests** — Visual multi-select category cards.
7. **Onboarding: Budget &amp; Season** — Interactive NPR budget slider + predefined tiers and preferred travel season.
8. **Onboarding: Style &amp; Duration** — Solo, Couple, Family, Friends, or Group selection and preferred trip length.

### C. Core Traveler Workspace

9. **User Dashboard** — Personalized greeting, search bar, preference-matched recommendations, seasonal picks, hidden gems preview, saved trip summary, and quick trip-planner CTA.
10. **Personalized Recommendations** — Destination cards with match scores, multi-facet filters (budget, province, season, activities), expandable "Why recommended?" explanations, and favorite actions.
11. **Explore Destinations** — Searchable directory across all 7 provinces with grid/list toggle and interactive map preview.
12. **Destination Detail** — Bilingual English/Nepali title, cover photography, highlights, activities, recommended duration, itemized NPR cost estimates (accommodation, food, transport), best seasons, accessibility info, map location, and similar destinations.

### D. Trip Planning &amp; Itineraries

13. **Plan My Trip** — Form for starting location, NPR budget, number of days, travel season, interests, and group type.
14. **Generated Itinerary** — Multi-day day-by-day cards, logical stop sequence, estimated time per stop, daily and total NPR budget estimates, route map, selection rationale, and regenerate/edit/save/remove actions.

### E. Discovery, Saved Items &amp; Account

15. **Hidden Gems** — Offbeat Nepal destinations (Upper Mustang, Ilam Tea Gardens, Bandipur, Khaptad) with "Why explore" notes, costs, and seasonal suitability.
16. **Interactive Map** — Nepal map with province filters, clickable destination markers, live info panel, and itinerary stops toggle.
17. **My Trips** — Saved itineraries with duration, budget, and view/edit/delete (with confirmation) actions.
18. **Favorites** — Saved destinations grid with category filters and remove action.
19. **Profile &amp; Settings** — Personal information, language preference, travel preferences, notification/currency settings, password change, and isolated account deletion.

### F. Administration

20. **Administrator Dashboard** — Persistent sidebar, KPI summary cards (12,480 users, 84 destinations, 88.4% match rate, 4.7/5 feedback), popularity &amp; province coverage charts, searchable/filterable destination management table with add/edit modal and delete actions, category/cost/season rules, and user feedback overview.

---

## 4. Content &amp; Accessibility Principles

- **Bilingual Support:** English primary UI with Nepali (देवनागरी) destination subtitles and language preference switching.
- **Transparent Estimates:** All costs are clearly labeled as estimates in `NPR` (with optional `USD` context).
- **Honest Seasonal Guidance:** Uses weather-independent seasonal windows (e.g., *Best in Autumn: Sep–Nov*) rather than fabricated live weather or road-condition data.
- **WCAG AA Contrast:** All text/surface pairs meet or exceed 4.5:1 contrast.