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
