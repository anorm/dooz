# Visual design

The visual design is derived from the logo in `artwork/logo.png`: a heavy,
rounded *dooz* wordmark in deep purple-black, with a crew of lavender Doozers
connected to a violet `</>` dome. A small yellow spark and pink cheeks are the
only warm accents.

The result should feel like the logo: calm and dark-on-light, with violet as
the one strong colour, and playfulness kept to small doses.

## Fonts

| Role    | Font                                                        | Weights            | Used for |
|---------|-------------------------------------------------------------|--------------------|----------|
| Display | [Fredoka](https://fonts.google.com/specimen/Fredoka)         | 600, 700           | The *dooz* wordmark next to the logo, page titles (`h1`), empty states |
| Text    | [Inter](https://fonts.google.com/specimen/Inter)             | 400, 500, 600, 700 | Everything else: navigation, headings below `h1`, body text, forms, buttons |
| Mono    | [JetBrains Mono](https://fonts.google.com/specimen/JetBrains+Mono) | 400, 700     | Project and issue keys (`DOOZ-42`), repository URLs, code |

- **Fredoka** has the same round, geometric letterforms and soft terminals as
  the wordmark. It is a display face: never use it for body text or for
  anything smaller than 20 px.
- **Inter** is neutral and very legible at small sizes, which matters in a
  dense kanban board. Use tabular figures (`font-variant-numeric:
  tabular-nums`) for counts and numbers in columns.
- **JetBrains Mono** echoes the `</>` in the logo and makes keys easy to scan
  and tell apart (`0` vs `O`, `1` vs `l`).

All three are open source (SIL Open Font License). The frontend self-hosts
them through Fontsource (`@fontsource/fredoka`,
`@fontsource-variable/inter`, `@fontsource-variable/jetbrains-mono`) instead of
loading them from Google.

### Type scale

| Token   | Size / line height | Font, weight     | Used for |
|---------|--------------------|------------------|----------|
| display | 30 / 36 px         | Fredoka 600      | Page title |
| title   | 20 / 28 px         | Inter 700        | Section title, dialog title |
| heading | 18 / 26 px         | Inter 700        | Card title, e.g. project name |
| body    | 14 / 22 px         | Inter 400        | Default text |
| small   | 12 / 16 px         | Inter 500        | Labels, metadata, counts |
| key     | 12 / 16 px         | JetBrains Mono 700 | Project and issue keys |

## Colour palette

### Primary: Violet

Taken from the dome and antennas in the logo (`#8D60FA` → `#6534EB`). Violet
is the brand and action colour: primary buttons, links, focus rings, the
selected item and the current stage.

| Token      | Hex       | Swatch | Contrast on white |
|------------|-----------|--------|-------------------|
| violet-50  | `#F6F2FF` | <span style="display:inline-block;width:64px;height:20px;border-radius:4px;background:#F6F2FF;border:1px solid #E2DEEB"></span> | |
| violet-100 | `#EEE6FE` | <span style="display:inline-block;width:64px;height:20px;border-radius:4px;background:#EEE6FE"></span> | |
| violet-200 | `#DED0FD` | <span style="display:inline-block;width:64px;height:20px;border-radius:4px;background:#DED0FD"></span> | |
| violet-300 | `#C4AEFC` | <span style="display:inline-block;width:64px;height:20px;border-radius:4px;background:#C4AEFC"></span> | |
| violet-400 | `#A385FA` | <span style="display:inline-block;width:64px;height:20px;border-radius:4px;background:#A385FA"></span> | 2.9 |
| violet-500 | `#8B60F8` | <span style="display:inline-block;width:64px;height:20px;border-radius:4px;background:#8B60F8"></span> | 4.1 |
| **violet-600** | `#7244EF` | <span style="display:inline-block;width:64px;height:20px;border-radius:4px;background:#7244EF"></span> | **5.5** |
| violet-700 | `#5E30D9` | <span style="display:inline-block;width:64px;height:20px;border-radius:4px;background:#5E30D9"></span> | 7.2 |
| violet-800 | `#4C27AF` | <span style="display:inline-block;width:64px;height:20px;border-radius:4px;background:#4C27AF"></span> | 9.5 |
| violet-900 | `#3D2287` | <span style="display:inline-block;width:64px;height:20px;border-radius:4px;background:#3D2287"></span> | 11.8 |
| violet-950 | `#26154F` | <span style="display:inline-block;width:64px;height:20px;border-radius:4px;background:#26154F"></span> | 16.1 |

- **violet-600** is *the* primary colour: buttons (white text), links and
  focus rings. Hover is violet-700.
- violet-500 is the logo's own violet. It is too light for small text on
  white; use it for large text, icons and illustrations.
- violet-50 to violet-200 are backgrounds for selected or highlighted
  things, such as the selected navigation item or a card being dragged.

### Neutral: Ink

Grays tinted towards the purple-black of the wordmark (`#1E1632`), so that
text and surfaces belong with the violet instead of looking cold.

| Token    | Hex       | Swatch | Contrast on white |
|----------|-----------|--------|-------------------|
| ink-50   | `#F8F7FB` | <span style="display:inline-block;width:64px;height:20px;border-radius:4px;background:#F8F7FB;border:1px solid #E2DEEB"></span> | |
| ink-100  | `#F0EEF5` | <span style="display:inline-block;width:64px;height:20px;border-radius:4px;background:#F0EEF5"></span> | |
| ink-200  | `#E2DEEB` | <span style="display:inline-block;width:64px;height:20px;border-radius:4px;background:#E2DEEB"></span> | |
| ink-300  | `#C9C3D7` | <span style="display:inline-block;width:64px;height:20px;border-radius:4px;background:#C9C3D7"></span> | |
| ink-400  | `#A39BB6` | <span style="display:inline-block;width:64px;height:20px;border-radius:4px;background:#A39BB6"></span> | 2.7 |
| ink-500  | `#746B8A` | <span style="display:inline-block;width:64px;height:20px;border-radius:4px;background:#746B8A"></span> | 5.0 |
| ink-600  | `#5F5675` | <span style="display:inline-block;width:64px;height:20px;border-radius:4px;background:#5F5675"></span> | 6.8 |
| ink-700  | `#463F5B` | <span style="display:inline-block;width:64px;height:20px;border-radius:4px;background:#463F5B"></span> | 9.9 |
| ink-800  | `#322B45` | <span style="display:inline-block;width:64px;height:20px;border-radius:4px;background:#322B45"></span> | 13.4 |
| ink-900  | `#251E38` | <span style="display:inline-block;width:64px;height:20px;border-radius:4px;background:#251E38"></span> | 15.9 |
| **ink-950** | `#1C1430` | <span style="display:inline-block;width:64px;height:20px;border-radius:4px;background:#1C1430"></span> | **17.6** |

| Use                         | Token   |
|-----------------------------|---------|
| Page background             | ink-50  |
| Cards, header, inputs       | white   |
| Borders and dividers        | ink-200 |
| Disabled text, placeholders | ink-400 |
| Secondary text, metadata    | ink-500 |
| Primary text, headings, the wordmark | ink-950 |

### Accents

The warm details of the logo. Use them sparingly, for small things that must
stand out: never as large areas or as a second brand colour.

| Token      | Hex       | Swatch | From the logo | Used for |
|------------|-----------|--------|---------------|----------|
| spark      | `#FDC656` | <span style="display:inline-block;width:64px;height:20px;border-radius:4px;background:#FDC656"></span> | The spark above the Doozers | Things waiting for a person: needs review, needs a decision |
| blush      | `#E58BF8` | <span style="display:inline-block;width:64px;height:20px;border-radius:4px;background:#E58BF8"></span> | The cheeks | Delight moments: empty states, illustrations, celebrations |
| periwinkle | `#9A8DFC` | <span style="display:inline-block;width:64px;height:20px;border-radius:4px;background:#9A8DFC"></span> | The lines between Doozers | Connections: issue relations, links between items |
| night      | `#27275C` | <span style="display:inline-block;width:64px;height:20px;border-radius:4px;background:#27275C"></span> | The Doozer faces | Dark surfaces, tooltips |

None of the accents can carry text on white. When an accent marks text, put
a dark version of it on a light tint:

| Pair               | Text      | Background | Contrast |
|--------------------|-----------|------------|----------|
| Spark label        | `#7A5200` | `#FFF3D6`  | 6.3 |
| Blush label        | `#9B2FB5` | `#FBEAFE`  | 5.3 |
| Violet label       | violet-700 | violet-100 | 6.0 |

## Accessibility

- Text must meet WCAG AA: 4.5:1 for normal text and 3:1 for large text
  (24 px, or 19 px bold). The contrast columns above are measured against
  white. ink-500 and violet-600 also pass on the ink-50 page background.
- Never use colour alone to carry meaning, e.g. a stage or an issue type.
  Always pair it with a label or an icon.
