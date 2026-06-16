# Research: Landing Page

**Date**: 2026-04-22  
**Feature**: specs/001-landing-page

## R1: CSS Animation Approach for Premium Title Effect

**Decision**: Use CSS `@keyframes` with `background-clip: text` for animated gradient text effect, combined with a fade-in + slight translateY motion on page load.

**Rationale**: CSS-only approach avoids Angular animation overhead for purely visual effects. `background-clip: text` with animated `background-position` creates a smooth gradient shift that works at 60fps via GPU compositing. Fade-in with transform uses `opacity` and `transform` — both compositor-friendly properties that avoid layout/paint.

**Alternatives considered**:
- Angular `@angular/animations`: Heavier API for simple CSS transitions; better suited for enter/leave state changes. Overkill for a static page load animation.
- JS-based animation (requestAnimationFrame): Unnecessary complexity; CSS handles this natively with better performance.
- Third-party libraries (GSAP, Framer Motion): Violates constitution constraint of no unnecessary dependencies.

## R2: Animated Background Implementation

**Decision**: Use CSS radial gradients with animated position/scale, creating a subtle moving glow effect. Implemented via `@keyframes` on pseudo-elements or a dedicated background div with `position: fixed`.

**Rationale**: CSS radial gradients with animated `background-position` or `transform` on a pseudo-element achieve the "subtle glow" effect. Using `will-change: transform` and keeping animations on compositor properties ensures 60fps. No JS required.

**Alternatives considered**:
- Canvas/WebGL particles: Too heavy for a landing page; hurts Lighthouse score; violates minimalism principle.
- SVG filters with animation: More complex to implement; less predictable cross-browser performance.
- CSS `conic-gradient` animation: Limited browser support for animation of conic gradients; radial is more widely supported.

## R3: Button Glow/Shine Effect

**Decision**: Use `box-shadow` transition on hover with a colored glow matching the primary/accent palette, plus a subtle `scale(1.02)` transform. For focus state, use the same glow effect to maintain accessibility.

**Rationale**: `box-shadow` transitions are smooth and GPU-friendly. Combining with a subtle scale gives tactile feedback. Using the same effect for `:focus-visible` ensures keyboard users get the same premium experience.

**Alternatives considered**:
- CSS `filter: drop-shadow()`: Less performant than `box-shadow` for transition animations.
- Pseudo-element shine sweep: More complex; suited for a "moving light" effect but adds implementation complexity for marginal visual gain.

## R4: Tailwind CSS Integration with Custom Animations

**Decision**: Use Tailwind utilities for layout, spacing, colors, and responsiveness. Define custom `@keyframes` in the component's CSS file (`landing.css`) with `@apply` for reusable utility combinations. Reference custom animations via Tailwind's `animate-` classes by extending the config, or use direct CSS class references.

**Rationale**: The project's `tailwind.config.js` already defines custom colors (background, surface, primary, accent) and has `darkMode: 'class'`. Custom keyframes in the component CSS keeps animation logic co-located. The constitution requires Tailwind utility-first but allows CSS for animations.

**Alternatives considered**:
- Inline Tailwind `animate-[...]` arbitrary values: Less readable for complex multi-step keyframes.
- Global styles.css for keyframes: Breaks feature encapsulation; constitution prefers feature-based structure.

## R5: Route Configuration

**Decision**: Add a lazy-loaded route for `/` pointing to the landing component, and a placeholder route for `/login` (empty component or redirect) to prevent navigation errors.

**Rationale**: Lazy loading aligns with constitution's performance principle. The `/login` route needs to exist to prevent `NavigationError` when the CTA button is clicked, even if the login feature is built later.

**Alternatives considered**:
- Eager loading: Simpler but misses the lazy loading constitution requirement.
- No `/login` route: Would cause runtime errors; a stub route prevents this.
