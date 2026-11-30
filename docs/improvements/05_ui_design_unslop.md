# UI design: CCTV Motion Monitor

Method: [unslop](https://github.com/heydamir/unslop) by Damir Sokolovsky ([@heydamir](https://x.com/heydamir)), licensed CC BY 4.0. This file follows its steps in order: audit, direction, then spacing, color, icons, copy, type, layout, details, visuals and motion. The credit stays in any copy or adaptation.

Status: proposed. The skill asks for the direction to be approved before the screens are built. Read section 2 first and change it if it is wrong. Everything after it follows from those five lines.

What was checked: the contrast ratios below were calculated, and every theme key in section 4 was confirmed to exist in Streamlit 1.67.0 with `streamlit config show`. What was not checked: how Streamlit draws button text on the chosen primary color, how a custom font loads, and the exact Material icon names. UI-01 covers those.

---

## 1. Audit of the current UI

Source: `app.py`. Three pages in a sidebar radio (Analyse, Events, Privacy & Help). The repo has no `.streamlit/config.toml` and no custom CSS, so the app is Streamlit's default theme.

**Result: very little slop, no design either.** The app has no emoji, gradients, glows, gradient text or hype copy. It has the "template look" the skill warns about: nobody made decisions about color, type, hierarchy or the product's own moments. So this is a design pass from a direction, not a clean-up.

| Sign | Where | Fix |
| --- | --- | --- |
| Default theme, default accent on every control | whole app | Own neutral ramp and one accent (section 3) |
| Large default title above every page | `st.title(...)` | Page name as the title, 28 px, name once in the sidebar |
| Two product names | title "CCTV Smart Home Security Monitor", tab "CCTV Motion Monitor" | Use one: "CCTV Motion Monitor" |
| Navigation is a bare radio with a "Navigation" header | `st.sidebar.radio` | Icon rows, one set, fixed column |
| Four sliders of equal weight, no grouping, no units | Analyse page | One Detection card, plain labels, units |
| "Sensitivity" slider works backwards | BUG-07 | Level scale where higher detects more |
| Pixel-based "Minimum motion area" | Analyse page | Percent of frame (TECH-02) |
| Preview appears only while processing, nothing after | Analyse page | Preview card with motion timeline, stays after the run |
| Raw ISO UTC time in event titles, hyphen separators | Events expander title | Local time `30 Nov, 10:41`, status as a dot |
| "Detections: 39" means confirmed frames, not events | Events detail | Clip range, duration, category |
| Event list is a stack of expanders | Events page | List with thumbnail rows and one detail pane |
| Help page is a bullet list of fragments | Privacy & Help | Three short headed paragraphs |
| No empty-state guidance beyond one line | Events page | Empty states with the next step |

---

## 2. Direction

- **Product.** A local tool that scans home camera footage for movement and saves short annotated clips, so a resident can review what happened while away.
- **Character.** Calm, exact, watchful.
- **World.** Night-shift monitoring: a dark room, instrument panels, one status lamp that is either off or lit. Graphite surfaces, an amber signal color.
- **Moments.** Two places carry the richness. First, the annotated video frame in the preview and clip player, which already has green detection boxes burned in. Second, the motion timeline under it, a thin bar of the source video with event segments drawn in the accent.
- **Signature.** The status lamp: one small dot in the sidebar footer that is grey when idle and amber while analysing or live. It appears once, in the same place on every page.

Words avoided on purpose: clean, modern, sleek, minimal, premium.

---

## 3. Tokens

### Spacing (4 px grid)

Scale: 4, 8, 12, 16, 20, 24, 32, 40, 48.

| Use | Value |
| --- | --- |
| Page padding | 32 desktop, 16 small screens |
| Content width cap | 1440 |
| Sidebar width | 240 |
| Gap between cards | 16 |
| Card padding | 16 (20 for the preview card) |
| Gap between sections | 32 |
| Row height, lists and nav | 36, gap 2 |
| Sidebar section label | 24 above, 8 below |
| Control height | 36 |

### Color (dark, graphite ramp)

Surfaces stay neutral. The world shows in the accent and the two moments, not in the backgrounds.

| Role | Value | Notes |
| --- | --- | --- |
| Sidebar | `#0f0f10` | deepest |
| Page | `#141415` | |
| Card | `#19191b` | |
| Raised (input, active row) | `#232325` | |
| Hairline | `#ededed` at 8% | about `#2a2a2c` on a card |
| Text primary | `#ededed` | 15.0:1 on card |
| Text secondary | `#a1a1a6` | 6.8:1 on card |
| Text muted | `#85858b` | 4.8:1 on card, 4.3:1 on raised |
| Accent (amber) | `#e5a445` | 8.1:1 on card, dark text on it 8.5:1 |
| Positive | `#4cc38a` | 7.9:1 on card |
| Negative | `#e5484d` | 4.49:1 on card |

Two contrast rules fall out of the numbers:
- Muted text is below 4.5:1 on the raised surface, so on raised surfaces use secondary text.
- Negative is 0.01 short of 4.5:1 as text. Use it for icons, borders and dots. Write error messages in primary text beside a red icon.

Accent budget, a few percent of the screen: the status lamp while active, event segments on the motion timeline, the selected event row marker, and the count of events found after a run. Nothing else.

No gradients, glows, colored shadows or color blobs. Depth is surface steps plus hairlines.

Light theme (optional, `[theme.light]`): page `#fafafa`, card `#ffffff`, raised `#f4f4f5`, text `#171717` / `#525252` / `#737373`. Accent as a fill stays `#e5a445` with `#171717` text (8.3:1). Accent as text on light surfaces needs the darker `#8a5a0a` (5.9:1 on white).

### Type

- Character: precise, technical, calm. Family: Geist, with Geist Mono for figures and meta. Both are free. Bundle the files with the app, because the tool is meant to run offline and the app's Help page tells users that processing stays on their computer. If bundling fails, fall back to Streamlit's default sans and keep everything else.
- Weights: 400 and 500 only.
- Sentence case everywhere. No uppercase tracked labels.
- Numbers use tabular figures. Durations are `mm:ss`, one decimal when under a minute of precision is needed.

| Use | Size / line height | Weight |
| --- | --- | --- |
| Page title | 28 / 32 | 500 |
| Card title | 16 / 24 | 500 |
| Body, controls | 14 / 20 | 400 |
| Meta, captions, mono figures | 12 / 16 | 400 |
| Headline figure (events found) | 28 / 32, mono | 500 |

Letter spacing 0 under 16 px.

### Radius

Controls 8. Cards 12. Media inside a card 4 (outer radius minus padding, never below 4). Small tags and keycaps 4.

### Icons

One set, one size, one stroke. The skill defaults to lucide, but it says to keep the set the project already has. Streamlit's built-in icon set is Material Symbols, so use `:material/name:` at 18 px, in secondary or muted text color, never colored. Names to confirm in UI-01: `video_file` (Analyse), `list_alt` (Events), `crop_free` (Zones and alerts), `videocam` (Live), `privacy_tip` (Help and privacy). No emoji anywhere.

### Motion

One easing curve: `cubic-bezier(0.22, 1, 0.36, 1)`.

| Use | Duration |
| --- | --- |
| Hover, press | 120 to 180 ms |
| Menus, popovers | 160 to 220 ms |
| Content entering | 300 ms, 8 px rise |

Transition color, background, border, opacity and transform only. The lamp pulses only in Live mode, because that is the one state that is live. Respect `prefers-reduced-motion`.

---

## 4. Streamlit implementation notes

Streamlit limits what config can do. Config sets colors, radius, border and heading sizes. Everything else (sidebar width, row heights, the timeline, the lamp) needs one small CSS file injected once with `st.markdown("<style>…</style>", unsafe_allow_html=True)`. Streamlit's internal selectors can change between versions, and the repo pins Streamlit 1.67.0. Keep all CSS in one file, `assets/theme.css`, so a version bump is a one-file fix.

Config file, `.streamlit/config.toml`. Every key below was confirmed present in 1.67.0:

```toml
[server]
maxUploadSize = 2048          # MB, matches the app limit (BUG-04)

[theme]
base = "dark"
primaryColor = "#ededed"      # neutral: sliders, radios and primary button stay quiet
backgroundColor = "#141415"
secondaryBackgroundColor = "#19191b"
textColor = "#ededed"
baseRadius = "0.5rem"         # 8 px controls
buttonRadius = "0.5rem"
borderColor = "#2a2a2c"
showWidgetBorder = true
baseFontSize = 14
headingFontSizes = ["1.75rem", "1.25rem", "1rem"]
headingFontWeights = 500
```

`primaryColor` is global in Streamlit, so an amber primary color would turn every slider and radio amber and break the accent budget. The primary button becomes an off-white fill with dark text, which the skill recommends for dark themes. UI-01 must verify that Streamlit draws readable text on it and override with CSS if not.

Layout building blocks: `st.container(border=True)` for cards, `st.columns` for the 8/4 splits, `st.navigation` with icons for the sidebar, `st.segmented_control` or `st.pills` for category filters, `st.html` for the motion timeline and lamp.

---

## 5. Screens

Desktop proportions: sidebar 240, content fluid up to 1440.

### Shell

```
┌ Sidebar 240 ───────┐
│ CCTV Motion Monitor │   wordmark 16/500, no tile, no glow
│                     │
│ ▣ Analyse           │   rows 36, gap 2, icons in one column
│ ▤ Events            │   selected row: raised surface + hairline + accent marker
│ ▢ Zones and alerts  │
│ ◉ Live              │
│ ▿ Help and privacy  │
│                     │
│ ───────────────     │
│ ● Idle              │   status lamp + word, mono 12 muted
│   Away mode off     │
└─────────────────────┘
```

Lamp states: grey `Idle`, amber `Analysing 42%`, amber pulsing `Live`. The word always sits beside the dot, so color is never the only cue.

### Analyse

```
Analyse
┌ Source ───────────────────────────────────────────────────────────┐
│  [ Choose a video ]   front-door.mp4 · 1280×720 · 00:42 · 25 fps    │
└────────────────────────────────────────────────────────────────────┘
┌ Preview (8/12) ──────────────────────────┐ ┌ Detection (4/12) ─────┐
│                                          │ │ Sensitivity           │
│      annotated frame, 16:9               │ │ [ Low | Medium | High]│
│                                          │ │ Minimum size          │
│                                          │ │ ──────●──  0.4% frame │
│  ──▮▮────────▮▮▮──────────  00:00 00:42  │ │ Pre-roll       2 s    │
│  Frame 412 of 1,260                      │ │ Quiet period   1.5 s  │
└──────────────────────────────────────────┘ │ ▸ More settings       │
                                             │ [ Start analysis ]    │
 3 events in 00:42        [ View events ]    └───────────────────────┘
```

- The preview with its timeline is the largest thing on the page and carries the moment. Settings are quiet.
- During a run the primary button becomes `Cancel` (BUG-03). The preview updates about ten times a second, as now.
- Under "More settings": confirmation frames, blur size.
- After a run the preview keeps the last frame and the full timeline. The result line uses the one allowed headline figure.

### Events

```
Events                        [ All | Human | Pet | Vehicle | Unknown ]
┌ List (4/12) ───────────┐ ┌ Detail (8/12) ───────────────────────────┐
│ ▭ Human · Front door   │ │                                          │
│   30 Nov, 10:41 · 3.3 s│ │          clip player, 16:9               │
│ ▭ Pet · Hallway        │ │                                          │
│   30 Nov, 09:12 · 5.0 s│ ├──────────────────────────────────────────┤
│ ▭ Unknown · Garden     │ │ Human · Front door                       │
│   29 Nov, 22:03 · 2.1 s│ │ Source front-door.mp4 · clip 00:12–00:15 │
│                        │ │ ──▮▮────────▮▮▮──────────  (this event   │
│                        │ │  accent, others neutral)                 │
│                        │ │ Light on 00:12 to 00:20 · Alert sent     │
│                        │ │ [ Download ]  [ Delete ]                 │
└────────────────────────┘ └──────────────────────────────────────────┘
```

- List rows are 56 tall with a 56 by 32 thumbnail (FEAT-07). Title is category and zone. Meta line is mono and muted.
- The selected row gets a raised surface and a 2 px accent marker. Status `failed` or `cancelled` shows a red or neutral dot and a one-line reason.
- Category is text, never only color.

### Zones and alerts

```
Zones and alerts
┌ Zones (8/12) ────────────────────────────┐ ┌ Alerts (4/12) ────────┐
│  frame with zone rectangles drawn         │ │ Away mode  [ on  ]    │
│  faint hairline, selected zone brighter   │ │ Rules                 │
│                                           │ │ Human in Front door   │
│  Front door   Include   x 10  y 20        │ │   → Light on, alert   │
│  Window       Exclude   x 60  y  0        │ │ Pet                   │
│  [ Add zone ]                             │ │   → Log only          │
└───────────────────────────────────────────┘ │ Light  ○ off          │
                                              └───────────────────────┘
```

Needs FEAT-01 and FEAT-03. Zone inputs are percent of frame width and height.

### Live

Needs FEAT-06. Camera picker, `Start camera`, a visible `Camera on` indicator, live preview, the lamp pulsing amber, current event state and the last five alerts. The camera never starts on page load.

### Help and privacy

Three short sections: "Where your footage goes" (stays on this computer), "What detection can and cannot do" (finds movement, does not identify people, can miss or over-report), "Supported formats". Full sentences with periods, since these are paragraphs.

---

## 6. The motion timeline

The one drawn element. Real data, no decoration.

- Data: each event's `started_at` and `ended_at` in source seconds, plus the source duration (stored with the event, TECH-03).
- Bar: full card width, 8 px tall, 4 px radius, track color is the raised surface.
- Event segments: amber, 8 px tall, minimum drawn width 4 px so short events stay visible.
- Light track (FEAT-03): a 4 px strip under the bar in secondary text color showing when the virtual light was on.
- Time labels: mono 12, muted, at the start, end and a few even steps.
- Hover: tooltip `Event 2 · Human · 00:12 to 00:15`.
- On the Events page only the selected event is amber. The others are neutral steps of the ramp.
- Build it with `st.html` (inline SVG or divs). Selection goes through the event list, since `st.html` is not clickable.

---

## 7. Copy

Rules: no exclamation marks, no greeting titles, no hype, no emoji. Short labels without trailing periods. Mock data uses plausible values.

| Element | Text |
| --- | --- |
| Page titles | Analyse, Events, Zones and alerts, Live, Help and privacy |
| Uploader label | Video |
| Uploader help | MP4, AVI, MOV, MKV or WebM, up to 2 GB |
| Sensitivity levels | Low, Medium, High |
| Minimum size | Minimum size, with value `0.4% of frame` |
| Primary action | Start analysis |
| While running | Cancel |
| Progress | Frame 412 of 1,260 |
| Result | 3 events in 00:42 |
| No motion | No motion found, then "Try higher sensitivity or a smaller minimum size" |
| Cancelled | Analysis cancelled, 1 event saved |
| Bad file | Can't open this file. Try MP4 or AVI |
| Empty events | No events yet, then "Analyse a video and its clips appear here" |
| Event row | Human · Front door, then `30 Nov, 10:41 · 3.3 s` |
| Light | Light on, Light off |
| Alert | Alert sent: human at Front door |
| Lamp | Idle, Analysing 42%, Live |

Times show in the local time zone, not UTC.

---

## 8. States

Each screen needs: empty, loading or processing, success, nothing found, cancelled and error. Error text is plain and says what to do next. Errors never show a raw exception message to the user. Details go to the log (TECH-05).

---

## 9. Accessibility

- Contrast values in section 3 meet 4.5:1 for text except negative red text and muted text on raised surfaces, which have rules above.
- Color is never the only cue: lamp has a word, categories are text, status dots sit beside text.
- Interactive rows are at least 36 px tall. Buttons 36 px.
- Streamlit's keyboard focus ring must remain visible after the CSS pass.
- Thumbnails have alt text such as `Frame from event 3`.
- Video uses the native player controls.

---

## 10. UI tickets

Priority, effort and dependencies follow the same scale as the other ticket files.

### UI-01: Theme config, tokens and font

- Priority: P2 · Effort: S · Rubric: Design
- [ ] `.streamlit/config.toml` from section 4 added.
- [ ] `assets/theme.css` defines the tokens as CSS variables and is injected once.
- [ ] Verified in a browser: primary button text is readable on the off-white fill. If not, override with CSS.
- [ ] Font mechanism chosen and tested (bundled Geist or default fallback). The app still works offline.
- [ ] Material icon names confirmed.
- [ ] Before and after screenshots saved for the report.

### UI-02: App shell and navigation

- Priority: P2 · Effort: S
- [ ] `st.navigation` with five pages and icons from one set, one size.
- [ ] One product name used everywhere.
- [ ] Sidebar rows 36 tall, section spacing as in section 3.
- [ ] Status lamp and word in the sidebar footer, reading real pipeline state.
- [ ] The large `st.title` is gone. Each page has its own 28 px title.

### UI-03: Analyse page

- Priority: P2 · Effort: M · Depends on: BUG-03, BUG-07, TECH-02
- [ ] Source card, Preview card and Detection card laid out as in section 5.
- [ ] Sensitivity uses levels. Minimum size is a percent of the frame.
- [ ] Preview stays after the run and shows the motion timeline.
- [ ] Start analysis turns into Cancel while running.
- [ ] Result line and View events link.

### UI-04: Events page and timeline

- Priority: P2 · Effort: M · Depends on: TECH-03
- [ ] Master-detail layout with category filter.
- [ ] 56 px rows with thumbnail, category, zone, local time, duration.
- [ ] Detail pane with player, metadata, timeline with the selected event in amber.
- [ ] Download and delete actions. Delete asks for confirmation and removes the clip and its row.
- [ ] Empty, failed and cancelled states.

### UI-05: Live page

- Priority: P3 · Effort: M · Depends on: FEAT-06
- [ ] Explicit start, visible camera indicator, pulsing lamp only while live.
- [ ] Live preview, current state, last five alerts.

### UI-06: Zones and alerts page

- Priority: P2 · Effort: M · Depends on: FEAT-01, FEAT-03
- [ ] Zone rectangles drawn over a frame, editable list with name, include or exclude, and percent values.
- [ ] Away mode toggle and rule list.
- [ ] Virtual light shown as a lamp with on or off text.

### UI-07: States and copy

- Priority: P2 · Effort: S
- [ ] Every string in section 7 applied, no exclamation marks, no emoji, no trailing periods on short labels.
- [ ] All six states exist on each page.
- [ ] Local time formatting everywhere.

### UI-08: Accessibility pass

- Priority: P2 · Effort: S
- [ ] Contrast checked again on the rendered screens, not only on the token table.
- [ ] Keyboard-only run through every page.
- [ ] Alt text on thumbnails.

### UI-09: Motion and final check

- Priority: P3 · Effort: S
- [ ] One easing curve, named transitions only (no `transition: all`).
- [ ] One entrance on load.
- [ ] Reduced-motion media query in place.
- [ ] Run the checklist in section 11 and keep screenshots for the report.

---

## 11. Checklist (adapted from unslop)

- [ ] The direction in section 2 is approved and every screen follows it
- [ ] Every spacing value is on the 4 px scale and equal things have equal sizes
- [ ] Icons, labels and numbers each sit in one aligned column
- [ ] One neutral ramp, three text roles, one accent used rarely
- [ ] No gradients, glows, colored shadows or color blobs
- [ ] No emoji
- [ ] One icon set at one size
- [ ] Weights 400 and 500, no uppercase tracked labels, no italic emphasis
- [ ] No exclamation marks, no greeting titles, no hype words
- [ ] Numbers use one format with tabular figures
- [ ] Inner radius equals outer radius minus padding
- [ ] The Analyse page has one clear main element (preview with timeline) and quiet settings
- [ ] No pulsing or looping motion outside Live mode
- [ ] Template check: swap the product name for another product's. If the screen still fits, push the direction harder in the copy and the timeline

---

## 12. Decisions to confirm before building

1. Dark theme by default, with light as an option? This spec assumes dark.
2. Amber as the accent? It reads as a signal lamp, and the green in the clips stays inside the video where it already means "detected".
3. Bundle Geist, or keep Streamlit's default font? Bundling adds a small asset folder.

---

Part of the unslop method by Damir Sokolovsky ([@heydamir](https://x.com/heydamir)), CC BY 4.0. This design file was written with AI assistance and is covered by the acknowledgement in DOC-04.
