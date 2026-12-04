# Optional NexusTek demo branding

This pack captures the practical styling used in Bill McIntyre's demo, not a new official
corporate design standard. Enable it by choosing `--brand nexustek` during project configuration.
That selection records intent; it does not automatically rewrite an application's UI.

## Included

- [tokens.json](tokens.json): colors, gradient, font stacks and chart semantics.
- [brand.example.json](brand.example.json): organization/product labels and optional link configuration.
- [Primary wordmark](assets/nexustek-wordmark-primary.svg): navy/blue for light surfaces.
- [Reversed wordmark](assets/nexustek-wordmark-reversed.svg): white for dark surfaces.
- [NOTICE.md](NOTICE.md): source, limitations and replacement requirements.

## Applying the pack

1. Copy approved assets into the frontend's public/static asset directory.
2. Map JSON tokens into your design system (CSS variables, Tailwind, native UI or document theme).
3. Use DM Sans for body copy and Familjen Grotesk for headings as demo font choices.
   Fonts are not bundled here; obtain them from an approved source and retain their license notices.
4. Keep business labels, support/privacy links and accessibility needs project-specific.
5. Use distinct actual/forecast/reference chart styles; never rely only on color.
6. Preserve logo proportions and clear space. Review keyboard access and WCAG AA contrast.

Use blue/teal/violet/ember as a series palette, crimson for risk and gold for warnings.
Check actual contrast for the chosen light/dark background rather than assuming a brand color
is accessible at every text size. Use concise, helpful UI labels.

## Provisional versus official

Bill's wordmarks are approximate outlined artwork. Familjen Grotesk is a stand-in for
commercial AT Aero, not an assertion of visual equivalence or a license to AT Aero.
Do not extract embedded commercial fonts from a brand-book PDF.

Replace the SVGs and font choices when marketing supplies licensed, approved assets.
Update the notice, source hashes and `official_assets_approved` only after actual approval.
Do not distribute the internal brand-book PDF. Brand selection grants no cloud permissions,
does not add domain-wide access and does not select a deployment project.
