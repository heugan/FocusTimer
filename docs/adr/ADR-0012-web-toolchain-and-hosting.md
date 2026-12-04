---
id: ADR-0012
title: Web app in plain TypeScript with Vite, hosted on GitHub Pages
status: Accepted
date: 2026-12-04
specs: [SPEC-013]
---

# ADR-0012: Web app in plain TypeScript with Vite, hosted on GitHub Pages

## Context
ADR-0009 decides that there will be a web app, a PWA written in TypeScript, with no server. It leaves open how the app is built, tested, hosted and kept up to date.

The desktop app has no runtime dependencies, and the web app should have the same property: what the user loads is our own code. The app is small, a timer with a settings view, so a UI framework would add more than it saves. The repository is public on GitHub.

## Decision
We will write the web app in plain TypeScript with the DOM API, in `web/`, using the same four layers and port names as the desktop app (ADR-0010).

- **Build and test tools** are dev dependencies only: TypeScript, Vite, Vitest and `vite-plugin-pwa`. The built site has no third-party runtime code apart from the service worker that `vite-plugin-pwa` generates.
- **Hosting** is GitHub Pages, deployed by a GitHub Actions workflow on every push to `main`.
- **Updates** are silent. The service worker downloads a new version in the background, and it takes effect the next time the app is started or reloaded. The app never asks the user to reload.
- **CI** runs on every pull request: the desktop tests on `windows-latest`, because they need Tk and `winsound`, and the web type check, tests and build on `ubuntu-latest`. Both run the contract (ADR-0011).
- **Browsers**: the app targets Chromium-based browsers (Chrome on ChromeOS, Chrome and Edge on Windows), where it can be installed. It should also work in Firefox and Safari, but they are not part of the acceptance tests.

## Alternatives considered
- **A UI framework (React, Svelte, Lit)**: comfortable for larger UIs, but it adds runtime code and a second set of concepts for an app with two views.
- **No build tool, plain ES modules**: no dependencies at all, but TypeScript needs a compiler, and the PWA manifest and service worker would be written and versioned by hand.
- **Netlify, Cloudflare Pages or Vercel**: preview deploys per pull request, but another account and service. GitHub Pages is already part of the repository.
- **Ask the user to reload when an update is ready**: the user always runs the latest version, but the prompt is noise. A running Period survives a reload anyway (ADR-0013).

## Consequences
- The repository has a Node toolchain next to the Python one. `web/package.json` and its lock file pin the tool versions.
- GitHub Pages must be enabled for the repository, with GitHub Actions as the source. This is a manual step in the repository settings.
- The site is served under `/FocusTimer/`, so Vite's `base` and the PWA scope are set to that path.
- After a deploy, users get the new version only after their next start or reload.
- The desktop tests have run only locally until now. CI makes a failing test block a merge.
