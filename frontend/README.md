# Frontend

Vue 3 single-page app for the Virtual Farmers Market: the marketplace, cart and checkout, and the buyer, seller and admin dashboards. It talks to the FastAPI backend over HTTP and receives live notifications through Server-Sent Events. See the [root README](../README.md) for the whole system.

## Tech stack

Vue 3, TypeScript, Vite, Pinia, Vue Router; Vitest (unit tests) and Cypress (end-to-end tests).

## Getting started

Requires Node.js 22.18+ or 24.12+ (`nvm use` picks the version in `.nvmrc`).

```sh
npm install
npm run dev          # http://localhost:5173
```

The app calls the API at `VITE_API_URL` (set it in `frontend/.env.local`), which defaults to `http://127.0.0.1:8000`, so start the backend first (see [backend/README.md](../backend/README.md)). In production the variable is empty, so the app calls the API on the same address it is served from.

## Scripts

| Command | What it does |
| --- | --- |
| `npm run dev` | Development server with hot reload |
| `npm run build` | Type-check (`vue-tsc`) and build for production into `dist/` |
| `npm run test:unit` | Unit and component tests (Vitest) |
| `npm run test:e2e` | End-to-end tests (Cypress) against a production build |
| `npm run test:e2e:dev` | End-to-end tests in the Cypress app, against the development server |
| `npm run lint` | oxlint and ESLint, fixing what they can |
| `npm run format` | Prettier |

## Project structure

```
src/
├── api/          # API base URL and request helpers
├── components/   # reusable components (product card, notifications, charts, layout)
├── views/        # one component per page (marketplace, cart, dashboards, reports, settings)
├── stores/       # Pinia stores: auth, market (products, cart, orders), notifications, toasts
├── utils/        # helpers: best-before labels, card checks, add-to-cart feedback, session expiry
├── router/       # routes and role-based access
└── data/         # shared TypeScript types
```

Tests live next to the code in `__tests__/` folders; Cypress tests are in `cypress/e2e/`.
