# Window Ledger — UI design contract

Audience: a networking researcher inspecting admission-policy consequences. Single job: follow a saved scheduling trace and see why two correct queues admit different events.

## Direction

A slate-and-copper instrument desk, light by default, with a spacious asymmetric findings opening and a dense but readable physical-bank inspection surface. Signature: two labeled queue banks and a separate overflow lane, preserving actual absolute priorities and item identities. No generic card grid, stock illustration or decorative throughput claim.

Typography: licensed self-hosted Archivo Black for a short display heading, Public Sans for body and controls. Body16/1.6, label14/1.4, h3 25/1.2, h2 32/1.2, display50–64/1.1, all scaled by font variable. Number groups use tabular figures.

Tokens: background#edf1f2, surface#f9fbfb, ink#243842, muted#4c626b, line#70838b, slate#315868, copper#8e452f, lavender#65557d. Copper reserved for the admission-loss series and caution text, slate for selected controls and primary actions, lavender for overflow lane. Dark counterpart with light ink and borders. Named text/control contrast checks required.

Spacing:8,16,24,32,48,64px. Radius4px controls,12px desk surface; avoid repeated cards. Main width1280px, asymmetric hero55/45; inspector settings above bank diagram and chronological event controls. At<760px stack findings and physical banks; avoid diagram shrinking text below readable size. Bounded table scrollers have labels. Text200% and viewport390px must remain usable.

Content order: actual admission gains AND losses; explicit authored-trace scope; primary Inspect a capacity loss action; saved event desk; trace browser; progressive-disclosure methods and source. All26820cases accessible; no selected example masquerades as representative sample.

States: loading with textual status, checksum/HTTP failure hides evidence and provides Retry evidence; no search matches offers Clear search; empty queue says No pending items; unavailable action disabled; full/late/far-future/invalid/accepted/removed states text-labeled. Notes Save review, Undo view, Clear saved review; download exact verified trace with personal note separately. Nothing submitted.

Motion: user-triggered finite SVG replay, Next/Back/Stop and Motion off; no autoplay, no loops. Stop when hidden, workspace changes, trace changes or user disables motion. Reduced-motion CSS and static step controls. Subtle finite decorative SVG entry only.

Keyboard: native buttons/selects/range, visible focus, skip-to-desk; no custom listbox. Status on verified trace load and user actions, not every decorative animation. Full inherited local presentation editor including source/formatting/download; scientific desk outside editable intro. User-edited display is not scientific evidence.

Native desktop/phone, exports, notes persistence, controls, fault/retry, editor cancel/reopen and source checks required before publication. Manual spoken-reader and OS reduced-motion gaps must be reported honestly if untested.
