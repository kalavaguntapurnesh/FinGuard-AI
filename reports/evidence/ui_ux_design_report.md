# Phase 7 UI/UX Design and Accessibility Evidence

## Interface

The application presents a compact overview, explicit SMS analysis form, evidence-linked assessment, model-performance context, explanation of the processing pipeline, privacy limitations and project information. The visual treatment uses a dark high-contrast palette, teal navigation/action states, separate panels for evidence domains, and risk-specific status presentation. Persistent notices distinguish historical SMS spam classification from financial-fraud risk and state that the prototype is not a guarantee or a bank service.

The analysis flow does not submit examples automatically. Input is bounded to the backend's 2,000-character request contract, the counter reports the current length, and over-limit text remains visible but cannot be submitted. The result page keeps the backend risk decision separate from the model score, rules, URL structure and explanation contributions.

## Responsive and keyboard checks

- Browser checked the overview, analysis, performance, “How it works”, privacy and about routes at 375, 768 and 1440 CSS-pixel viewport widths.
- Across all 18 route/width combinations, `document.documentElement.scrollWidth` equalled `clientWidth` (360, 753 and 1425 pixels respectively, accounting for the browser's 15-pixel vertical scrollbar); no horizontal overflow was observed.
- The first Tab key focused the “Skip to content” link. In the actual feedback flow, Space toggled consent and Enter submitted the form.
- The React UI uses semantic headings, named navigation, labelled inputs, a main landmark, status/alert regions and non-interactive suspicious URLs. Reduced-motion CSS is included.
- Actual page captures are stored in `reports/phase7/screenshots/`, including a narrow viewport capture.

## Audit limits

These are representative browser checks, not a formal accessibility conformance result. No axe/WCAG automation, color-contrast calculation, screen-reader review, zoom test or broad device/browser matrix was run. An independent WCAG 2.2 AA and contrast review remains outstanding.
