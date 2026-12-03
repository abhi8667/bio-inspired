# Phase 6 Interactive helix

Built a rotating Three.js double helix with a complementary display strand, synchronized sequence strip, stage controls, viewport paging, zoom, drag rotation and base selection. The keyed shuffle view can replay the visible groups moving from their true source slots to their destination slots. Groups outside the viewport enter from the appropriate side. Selecting a destination reports its source group. Motion can be paused and the view respects reduced-motion preferences.

Substitution markers link to decoded byte copies and the vote. Verified runs mark repaired positions and display the authentication result. The sequence strip works with keyboard controls.

**Tests.** TypeScript and the production Vite build passed. The HTTP test compares the source and destination base at all 48 positions in a window that begins partway through a group. In the browser, opened a synthetic vault entry, triggered replay, selected the first base by keyboard and confirmed the origin label. With automatic rotation paused, dragging visibly changed the canvas. The previous recovery preview confirmed that successful runs expose a verified download and wrong-majority runs hide it.
