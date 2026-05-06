# Quickstart: Landing Page

**Date**: 2026-04-22  
**Feature**: specs/001-landing-page  
**Branch**: `feature/001-landing-page`

## Prerequisites

- Node.js (LTS)
- npm 9+
- Angular CLI 21+

## Setup

```bash
cd botsquad-front
npm install
```

## Development

```bash
npm start
```

Navigate to `http://localhost:4200/` to see the landing page.

## Files to Implement

| File | Purpose |
|------|---------|
| `src/app/features/landing/landing.ts` | Standalone landing component class |
| `src/app/features/landing/landing.html` | Template: title, tagline, CTA button |
| `src/app/features/landing/landing.css` | CSS keyframes for animations (gradient text, background glow, button shine) |
| `src/app/features/landing/landing.spec.ts` | Unit tests (title renders, button navigates, responsive layout) |
| `src/app/app.routes.ts` | Add route `/` → LandingComponent (lazy), `/login` stub |

## Testing

```bash
npm test
```

## Key Design Decisions

- **Animations**: All CSS-only using `@keyframes` — no Angular animations or third-party libs
- **Styling**: Tailwind utilities for layout/spacing + component CSS for keyframes
- **Routing**: Lazy-loaded landing component; stub `/login` route to prevent navigation errors
- **Structure**: Feature-based at `src/app/features/landing/`, consistent with existing `features/chat/`
