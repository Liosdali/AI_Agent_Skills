# Wireframe prototype

A throwaway, clickable wireframe of one screen. It lets the user see each behaviour before the leaf requirements are written.

## When to offer it

- The branch changes something on a screen: a button, a form, a message, a list.
- Offer it after the scope question is answered and before you write the branch's leaves. Skip it for work with no screen.
- The user may decline. Then write no prototype and no `prototype:` key.

## How to fill the template

1. Copy `prototype.html` to `<req-root>/refine/<slug>/<nid>.html`: this refine file's slug and the node's ID (for example `refine/pay/N2.html`). Create the folder if needed.
2. Set `prototype: refine/<slug>/<nid>.html` on the node.
3. Replace each `<!-- REPLACE: ... -->` part: the title, the screen markup, and one scenario per behaviour the user chose, labelled `AC<n> · <short name>`.
4. Include the failure scenarios (declined, invalid input, no network, empty), not only the happy path.
5. Keep outcomes fixed. A scenario button resets the state and shows one outcome. Do not use randomness, timers that change the result, or network calls.
6. Use the real UI text in quotes from the answers. Put any user-typed text through `esc()`.
7. If a scenario shows a dialog, Escape closes it and focus returns to the control that opened it.
8. Open the file in a browser and click every scenario button.

## Approval

Show the file to the user and ask for approval. Write the leaf requirements only after they approve. Take each scenario label into the matching leaf's acceptance criteria. If the user changes the screen, change the file first.

## What it is not

Nothing in it is product code. Do not copy its markup, styles or script into the product, and do not treat it as a design system. The leaf requirements are the record; the prototype only helps people agree on them.
