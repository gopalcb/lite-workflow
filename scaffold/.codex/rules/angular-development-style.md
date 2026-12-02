# Angular frontend development rules

## `src/app` Structure
- Components: Place all components inside `src/app/components/`, with a dedicated subfolder for each component (e.g., `src/app/components/header/`).
- Component File Naming: Follow standard Angular naming inside each component folder:
  - `<name>.component.ts`
  - `<name>.component.html`
  - `<name>.component.scss` (or `.css`)
  - `<name>.component.spec.ts`
- Services: Place shared or feature-specific services inside `src/app/services/` using `<name>.service.ts` (e.g., `src/app/services/auth.service.ts`).
- Models & Interfaces: Place TypeScript data structures inside `src/app/models/` or `src/app/interfaces/` (whichever fits best) using `<name>.model.ts` or `<name>.interface.ts` (e.g., `src/app/models/user.model.ts`).

### Example Directory Layout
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
