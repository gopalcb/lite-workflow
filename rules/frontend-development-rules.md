# Frontend Development Rules

## Shared UI design

Use these defaults for UI changes. Follow the project's existing design conventions or the selected theme where they already define the relevant patterns.

### Layout & Navigation
- Menu Placement: Place primary navigation menus either centered inside the top header bar or docked inside a fixed left sidebar panel in the main body. Avoid scattered or redundant navigation bars.
- Spacing & Alignment: Use a consistent 4px/8px spacing grid (`4px`, `8px`, `16px`, `24px`, `32px`) across containers, cards, and form groups so layouts stay clean and predictable.
- At narrow widths, allow content to reflow and keep navigation and primary actions reachable.

### Shape, Color & Surfaces
- Border Radius: Apply a crisp `4px` border radius consistently across buttons, inputs, cards, modals, and dropdowns. Avoid oversized pill shapes (`9999px`) unless explicitly requested for badges or avatars.
- Flat, Solid Colors Only: Do not use color gradients (`linear-gradient`, `radial-gradient`) anywhere in backgrounds, buttons, headers, or borders. Rely on solid neutral surfaces, subtle `1px` borders, and high-contrast solid accent colors for primary actions.

### Typography Scale
- Restrained Heading Sizes: Keep headings compact and proportional to body text so headers do not overpower the workspace:
  - `h1`: `20px`–`24px` (`1.25rem`–`1.5rem`), font-weight `600`
  - `h2`: `17px`–`18px` (`1.0625rem`–`1.125rem`), font-weight `600`
  - `h3`: `15px`–`16px` (`0.9375rem`–`1rem`), font-weight `600`
  - Body text: `14px` (`0.875rem`), line-height `1.5`
  - Small / helper text: `12px` (`0.75rem`)

### Buttons & Form Controls
- Compact Button Height: Keep buttons sleek and low-profile rather than tall:
  - Standard buttons: `32px`–`34px` height (`padding: 6px 12px`, `font-size: 13px`–`14px`)
  - Small / dense action buttons: `28px` height (`padding: 4px 10px`, `font-size: 12px`–`13px`)
- Inputs: Match input heights (`32px`–`34px`) and `4px` border radius with standard buttons so inline forms align cleanly.
- Give inputs visible labels, keep keyboard focus visible, and show validation feedback next to the relevant field.

### Motion & Transitions
- Subtle, Fast Transitions: Use simple, intuitive transitions (`150ms`–`200ms ease-in-out`) for hover states, focus rings, dropdowns, and panel toggles.
- Keep UI Smooth: Animate only lightweight GPU-friendly properties (`opacity`, `transform`, `background-color`, `border-color`). Avoid bouncy keyframes, jarring slides, or distracting decorative animations.
- Respect `prefers-reduced-motion` for nonessential animation.

### Reference CSS Tokens
```css
:root {
  --radius-default: 4px;

  --font-size-h1: 1.375rem;   /* 22px */
  --font-size-h2: 1.125rem;   /* 18px */
  --font-size-h3: 0.9375rem;  /* 15px */
  --font-size-body: 0.875rem; /* 14px */
  --font-size-sm: 0.75rem;    /* 12px */

  --btn-height-md: 32px;
  --btn-height-sm: 28px;
  --input-height-md: 32px;

  --transition-fast: 150ms ease-in-out;
  --transition-smooth: 200ms ease-in-out;
}

.btn {
  height: var(--btn-height-md);
  padding: 0 12px;
  border-radius: var(--radius-default);
  font-size: var(--font-size-body);
  background-image: none;
  transition: background-color var(--transition-fast), border-color var(--transition-fast);
}
```

## Angular development

Follow the existing project structure. Use these layout and naming defaults for new code where the project has no established convention.

### `src/app` Structure
- Components: Place all components inside `src/app/components/`, with a dedicated subfolder for each component (e.g., `src/app/components/header/`).
- Component File Naming: Follow standard Angular naming inside each component folder:
  - `<name>.component.ts`
  - `<name>.component.html`
  - `<name>.component.scss` (or `.css`)
  - `<name>.component.spec.ts`
- Services: Place shared or feature-specific services inside `src/app/services/` using `<name>.service.ts` (e.g., `src/app/services/auth.service.ts`).
- Models & Interfaces: Place TypeScript data structures inside `src/app/models/` or `src/app/interfaces/` (whichever fits best) using `<name>.model.ts` or `<name>.interface.ts` (e.g., `src/app/models/user.model.ts`).

#### Example Directory Layout
```text
src/app/
├── components/
│   ├── header/
│   │   ├── header.component.ts
│   │   ├── header.component.html
│   │   └── header.component.scss
│   └── user-profile/
│       ├── user-profile.component.ts
│       ├── user-profile.component.html
│       └── user-profile.component.scss
├── services/
│   └── auth.service.ts
└── models/
    └── user.model.ts
```

### Browser verification and diagnostics

- Add targeted diagnostics when they make an Angular feature faster to test or debug. Use the project's logging service or development-only `console.debug` for meaningful state changes, validation decisions, and request outcomes. Use `console.warn` for recoverable problems and `console.error` for genuine errors, with the operation and safe context needed to locate the failure.
- Keep credentials, personal data, form values, and raw request or response bodies out of logs. Avoid logging from template bindings, frequently invoked getters, or each change detection cycle. Remove temporary noisy logs once they have served their purpose.
- Follow the [Playwright calling rules](custom-tool-calling-rules.md#playwright-ui-testing) for local browser checks.
