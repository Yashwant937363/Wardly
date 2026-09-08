---
name: fastapi-code-style
description: Enforce simple, modular, and reusable FastAPI code
activation: always_on
---

---

# FastAPI Coding Rules

## 1. Keep Files Small and Focused

- Do not create unnecessarily large files.
- Keep files focused on a single responsibility.
- When a file becomes too large or contains unrelated responsibilities, break the code into smaller modules.
- Put code in the appropriate file and folder based on its responsibility.
- Organize related functionality together.
- Avoid putting models, services, utilities, API routes, and business logic into the same file.
- Prefer a clear and modular project structure over large files containing everything.

## 2. Reuse Existing Code

- Before creating new code, check whether the required functionality already exists in the project.
- Reuse existing functions, utilities, services, helpers, models, and dependencies whenever possible.
- Do not duplicate existing logic.
- When writing new functionality that may be useful in multiple places, design it as a reusable function or module.
- Prefer extending or improving existing reusable code over creating another implementation of the same behavior.

## 3. Prefer Simple Logic

- Prefer simple and readable solutions over complex implementations.
- Do not over-engineer the solution.
- Avoid unnecessary abstractions, patterns, or layers.
- Use the simplest approach that correctly solves the problem.
- If a complex implementation is not necessary, do not introduce it.
- Keep functions easy to understand and maintain.
- Avoid deeply nested conditions and unnecessarily complicated control flow.
