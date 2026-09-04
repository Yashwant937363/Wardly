Activation: Always On

# Project Structure Rules

- We are using the Next.js App Router.
- Inside the App Router `app` directory, each route folder should contain only a `page.tsx` file.
- Every other file must be placed inside the `components` folder.
- Components should be organized by page using the following structure:
  `components/<page-name>/`
- Try to break large components into smaller, focused components.
- Smaller components should be preferred because they make the code easier to understand, maintain, and debug.

## API Organization Rules

- Every API call must be placed inside `src/lib/api/`.
- API files should be organized by resource or feature.
- Use one API file for each resource/feature, named after that resource.
- For example:
  - Item-related API calls → `src/lib/api/items.ts`
  - Outfit-related API calls → `src/lib/api/outfits.ts`
  - User-related API calls → `src/lib/api/users.ts`

- Do not make API calls directly inside React components.
- When a component needs to communicate with the backend, it should use the corresponding API functions from `src/lib/api/<resource-name>.ts`.
- Keep API-related logic, including request configuration and response handling, inside these API files.

## Rendering Rules

- When a component can be rendered on the server side without requiring client-side interactivity or browser-only APIs, prefer rendering it as a Server Component.
- Use Client Components only when they are required, such as for state, event handlers, browser APIs, or other client-side functionality.
- Do not make a component a Client Component unnecessarily.

## Loading Rules

### SSR Loading

- When a Server Component performs an API/backend request and the user has to wait for the request to complete, provide a loading UI using Next.js `loading.tsx`.
- Choose the loading UI based on the content being loaded:
  - Use a skeleton loader when the page/component has a predictable layout.
  - Use a spinner for small or simple loading states.
  - Use a progress bar when meaningful progress can be communicated.

- Never leave the user with a blank screen while waiting for an SSR request.
- The loading UI should match the component or page being loaded.

### Client-Side Loading

- When a Client Component performs an API request after the page has loaded, manage the loading state inside the Client Component or its associated client-side logic.
- Show an appropriate loading UI while the client-side request is in progress.
- Use a skeleton, spinner, or progress indicator based on the component and operation.
- Do not use `loading.tsx` for loading states that are caused by client-side API requests after the page has already rendered.

### General

- Always provide feedback when the user is waiting for an asynchronous operation.
- Prefer loading states that preserve the layout and context of the content being loaded.
