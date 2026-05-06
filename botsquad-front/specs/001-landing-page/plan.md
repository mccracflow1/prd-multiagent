# Implementation Plan: Landing Page

**Branch**: `feature/001-landing-page` | **Date**: 2026-04-22 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `specs/001-landing-page/spec.md`

## Summary

Create a visually striking SaaS landing page for "Bot Squad Studio" at the root route (`/`). The page uses a full-screen dark layout with an animated gradient/glow background, a premium-animated title, a tagline, and a glowing CTA button that navigates to `/login`. Built as an Angular 21 standalone component with Tailwind CSS, CSS animations, and no external UI libraries.

## Technical Context

**Language/Version**: TypeScript ~5.9, Angular 21 (standalone components)  
**Primary Dependencies**: @angular/core, @angular/router, Tailwind CSS  
**Storage**: N/A (static page, no data persistence)  
**Testing**: Vitest + jsdom  
**Target Platform**: Web (modern browsers: Chrome, Firefox, Safari, Edge)  
**Project Type**: Web application (SPA with SSR support)  
**Performance Goals**: 60fps animations, <2s full page load, Lighthouse 90+  
**Constraints**: No UI component libraries, Tailwind utility-first only, dark mode only  
**Scale/Scope**: Single page, 1 component + route configuration

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Rule | Status | Notes |
|------|--------|-------|
| Angular 21 standalone components | PASS | Landing component will be standalone |
| Tailwind CSS | PASS | All styling via Tailwind utilities + custom CSS for animations |
| No UI libraries | PASS | No Material, PrimeNG, etc. |
| Premium SaaS aesthetic | PASS | Gradient animations, glow effects, modern layout |
| Dark mode first | PASS | Dark-only design |
| Tailwind utility-first | PASS | Utilities for layout/spacing, @apply for complex animations |
| Reusable components | PASS | Landing is a self-contained feature component |
| Smooth animations + microinteractions | PASS | Title animation, background gradient, button glow |
| Lazy loading | PASS | Landing component can be lazy-loaded via router |
| Clean architecture / feature-based | PASS | Placed under `src/app/features/landing/` |

**GATE RESULT**: All gates pass. Proceeding.

## Project Structure

### Documentation (this feature)

```text
specs/001-landing-page/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
└── tasks.md             # Phase 2 output (/speckit.tasks command)
```

### Source Code (repository root)

```text
src/app/
├── features/
│   └── landing/
│       ├── landing.ts           # Standalone landing component
│       ├── landing.html         # Template with title, tagline, CTA
│       ├── landing.css          # CSS animations (keyframes, glow effects)
│       └── landing.spec.ts      # Unit tests
├── app.routes.ts                # Updated: add / → landing, /login route stub
├── app.ts                       # Root component (unchanged)
└── app.config.ts                # App config (unchanged)
```

**Structure Decision**: Feature-based structure under `src/app/features/landing/`, consistent with existing layout (`features/chat/`, `layout/`) and the constitution's clean architecture requirement. No contracts directory needed — this is a static UI page with no external interfaces.
