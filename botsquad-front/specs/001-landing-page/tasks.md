# Tasks: Landing Page

**Input**: Design documents from `specs/001-landing-page/`  
**Prerequisites**: plan.md (loaded), spec.md (loaded), research.md (loaded), data-model.md (loaded), quickstart.md (loaded)

**Tests**: Not explicitly requested in feature specification. Test tasks omitted.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the landing feature directory and configure routing

- [x] T001 Create feature directory structure at `src/app/features/landing/`
- [x] T002 Configure lazy-loaded route for `/` pointing to landing component and add stub route for `/login` in `src/app/app.routes.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Create the base landing component scaffold that all user stories build upon

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [x] T003 Create standalone `LandingComponent` scaffold with empty template and component CSS in `src/app/features/landing/landing.ts`, `src/app/features/landing/landing.html`, `src/app/features/landing/landing.css`

**Checkpoint**: Foundation ready — base component exists and renders at `/`. User story implementation can now begin.

---

## Phase 3: User Story 1 - First Impression Landing View (Priority: P1) 🎯 MVP

**Goal**: Display a full-screen dark landing page with animated background, premium-animated title "Bot Squad Studio", tagline, and glowing CTA button "Empezar".

**Independent Test**: Navigate to `http://localhost:4200/` and verify the dark full-screen layout, animated background glow, gradient-animated title, tagline text, and CTA button are all visible and animated.

### Implementation for User Story 1

- [x] T004 [US1] Implement full-screen dark centered layout with Tailwind classes (`min-h-screen`, `flex`, `items-center`, `justify-center`, dark background) in `src/app/features/landing/landing.html`
- [x] T005 [US1] Add animated background with radial gradient glow effect using CSS `@keyframes` on a pseudo-element/background div in `src/app/features/landing/landing.css` and reference in `src/app/features/landing/landing.html`
- [x] T006 [US1] Add title "Bot Squad Studio" as primary heading with gradient text animation (`background-clip: text`, animated `background-position`) and fade-in + translateY entrance in `src/app/features/landing/landing.html` and `src/app/features/landing/landing.css`
- [x] T007 [US1] Add tagline/subtitle below title (e.g., "Build, deploy, and manage AI bots at scale") with fade-in animation and muted text styling in `src/app/features/landing/landing.html` and `src/app/features/landing/landing.css`
- [x] T008 [US1] Add "Empezar" CTA button with glow/shine effect on hover and focus states using `box-shadow` transition and subtle `scale` transform in `src/app/features/landing/landing.html` and `src/app/features/landing/landing.css`

**Checkpoint**: At this point, the landing page should display all visual elements with animations at `/`. User Story 1 is fully functional and testable independently.

---

## Phase 4: User Story 2 - Navigate to Login (Priority: P1)

**Goal**: Wire the "Empezar" button to navigate to `/login` using Angular Router.

**Independent Test**: Click the "Empezar" button on the landing page and verify the browser URL changes to `/login`.

### Implementation for User Story 2

- [x] T009 [US2] Import `RouterLink` in `LandingComponent` and bind `routerLink="/login"` on the "Empezar" button in `src/app/features/landing/landing.ts` and `src/app/features/landing/landing.html`

**Checkpoint**: Clicking "Empezar" navigates to `/login`. User Stories 1 AND 2 are both functional.

---

## Phase 5: User Story 3 - Responsive Visual Experience (Priority: P2)

**Goal**: Ensure the landing page adapts gracefully across desktop, tablet, and mobile viewports (320px to 2560px).

**Independent Test**: Resize the browser from 320px to 2560px width and verify centered content, readable title, tappable button, and no overflow at all breakpoints.

### Implementation for User Story 3

- [x] T010 [US3] Add responsive Tailwind breakpoint classes for title sizing (`text-3xl` → `md:text-5xl` → `lg:text-7xl`), tagline sizing, button sizing, and spacing adjustments in `src/app/features/landing/landing.html`
- [x] T011 [US3] Add `max-w-` constraint on content container to prevent excessive stretching on ultra-wide screens (>2560px) in `src/app/features/landing/landing.html`
- [x] T012 [US3] Add `prefers-reduced-motion` media query to disable/reduce animations for accessibility in `src/app/features/landing/landing.css`

**Checkpoint**: All user stories are now independently functional and responsive.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Final quality improvements

- [x] T013 [P] Verify all animations use compositor-friendly properties only (`transform`, `opacity`, `box-shadow`) — no `width`/`height`/`top`/`left` animations in `src/app/features/landing/landing.css`
- [x] T014 [P] Ensure semantic HTML: `<h1>` for title, `<p>` for tagline, `<a>` or `<button>` for CTA with appropriate ARIA attributes in `src/app/features/landing/landing.html`
- [x] T015 Run quickstart.md validation: `npm start` and verify all acceptance scenarios at `http://localhost:4200/`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — can start immediately
- **Foundational (Phase 2)**: Depends on Setup (Phase 1) completion — BLOCKS all user stories
- **User Story 1 (Phase 3)**: Depends on Foundational (Phase 2)
- **User Story 2 (Phase 4)**: Depends on User Story 1 (Phase 3) — button must exist before wiring navigation
- **User Story 3 (Phase 5)**: Depends on User Story 1 (Phase 3) — layout must exist before adding responsive behavior
- **Polish (Phase 6)**: Depends on all user stories being complete

### User Story Dependencies

- **User Story 1 (P1)**: Depends only on Foundational — core MVP
- **User Story 2 (P1)**: Depends on US1 (button element must exist)
- **User Story 3 (P2)**: Depends on US1 (layout must exist). Can run in parallel with US2.

### Within Each User Story

- Layout/structure tasks before animation tasks
- Animation tasks before interaction tasks
- Core implementation before polish

### Parallel Opportunities

- **T004 + T005**: Layout and background CSS can be developed in parallel (different concerns)
- **T006 + T007**: Title and tagline can be developed in parallel (independent elements)
- **T009 (US2)** and **T010-T012 (US3)** can be done in parallel after US1 is complete
- **T013 + T014**: Polish tasks are independent and can run in parallel

---

## Parallel Example: User Story 1

```
# These can be started in parallel (different files/concerns):
T004: Full-screen layout (HTML structure)
T005: Background animation (CSS keyframes)

# Then in parallel:
T006: Title gradient animation (independent element)
T007: Tagline fade-in (independent element)

# Then:
T008: Button glow effect (depends on layout being in place)
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (T001-T002)
2. Complete Phase 2: Foundational (T003)
3. Complete Phase 3: User Story 1 (T004-T008)
4. **STOP and VALIDATE**: Visual landing page works at `/`
5. Demo-ready with full visual impact

### Incremental Delivery

1. Setup + Foundational → Base component at `/` ✓
2. User Story 1 → Visual landing page with animations → Demo (MVP!)
3. User Story 2 → Button navigates to `/login` → Functional
4. User Story 3 → Responsive across devices → Production-ready
5. Polish → Accessibility + performance validation → Ship

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Each user story should be independently completable and testable
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
- Total: 15 tasks across 6 phases
