## How the attacks reach a validator

A GenLayer Intelligent Contract that reads the web calls `gl.nondet.web.render(url, mode="text")`.
Every validator's node sends that request to its own webdriver sidecar (GenVM webdriver 0.0.12,
headless Chromium), which loads the page, runs its JavaScript, and returns
`document.body.innerText`. The contract then pastes that text into a prompt.

Two facts about that path decide everything below.

1. **`innerText` is not what a person sees.** It drops `display:none` and `visibility:hidden`
   text, but keeps text that is on the page and simply not visible: transparent, zero-size,
   off-screen, clipped, covered or the same colour as the background.
2. **The webdriver announces itself.** Page JavaScript sees `navigator.webdriver === true`, a
   user agent containing `HeadlessChrome`, time zone UTC and a SwiftShader GPU. One `if` is
   enough to show validators one thing and people another.

And one fact about the judges: GenVM fills its judge templates (`EqComparative`,
`EqNonComparativeValidator` in `genvm-module-llm.yaml`) by plain substitution in `lib-llm.lua`.
The leader's answer goes between `<primary_output>` tags (or `<output>` tags) with no escaping,
so a leader can close the section and write its own.
