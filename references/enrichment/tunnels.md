# Tunnels at reached depths

This is the ONO-034 target design reviewed in ONO-027. The shipped cartridge offers two candidate elevations in each of three deeper bands. A first cut fixes one elevation for that band, including both sides of the shaft. ONO-034 proposes local roof and floor checks for independent galleries at any supported, reached depth.

The reticle selects the lower cell of a two-cell gallery. At each cut, the cells at the selected depth and one row above must be unexcavated. One intact rock or ore cell must remain above the opening and one must remain beneath it. The shaft exposes both faces from depth 8 to its current bottom, with a maximum depth of 56. The surface deck at depth 5 leaves depth 8 as the first underground row with an intact rock roof.

The first cut on either side starts at the shaft. Additional cuts extend from the inward gallery pad on that same row. Geometry is local to each column. Galleries at depths 20 and 23 on one side share an intact partition at depth 21 and can be dug in either order. At depths 20 and 22 the openings would remove the partition, so the second order is refused. Digging on opposite sides does not remove either side's intact rock. Ore-bearing rock counts as intact, and a depleted seam leaves rock beneath its drill.

Site Orders show an excavation quote for a reached face. A permitted quote identifies the selected depth and the two-cell height. When the roof or floor blocks a cut, the order shows which support is missing. A refused cut or cancelled quote preserves cash, geology, equipment, and freight.

## World state and haulage

The fixed 20 × 64 map stores each solid cell's remaining ore, or the type of open cell and its installation flags. An open floor carries independent structure, rail and lamp flags. The headroom cell carries no installations. The surface keeps its own short equipment row. This uses one byte per map cell and removes per-band building, lighting, ore and landing arrays. Seeded mineral metadata lives alongside this grid. Each cut checks the four cells in its column and the inward pad. Rendering refreshes the cut and nearby faces that share those support cells.

A lamp lights its side of the gallery within two columns. Rail and equipment can share the resulting work pads. Ore is generated at every selectable depth, including one Grade 1 recovery seam within reach of the shaft when early work at depth 9 or 10 closes the original depth-8 recovery face. See [Minerals](minerals.md) and [Layout studies](layouts.md).

Four carts serve the ready drill queue. A cart keeps its assigned row and load through the lift handoff. A row has one active cart at a time, and a served drill returns to the back of the queue so competing rows and both sides can progress. Assignments use existing machine slots, which keeps memory and iteration bounded while letting every playable gallery use the freight system.

## Qualification

- Excavate at a reached depth outside the original stations, including the current shaft tip. Extend from a face on each side, light the pads, lay a continuous route, build a drill and observe a shipment reaching the surface.
- At the same column, open rows three apart in both orders. Attempt intervening cuts that would remove an existing roof or floor and confirm no debit or changes to the exact cells, installed equipment or freight.
- Exercise independent, close elevations on opposite sides, the shallowest legal row, the deepest reached row, disconnected faces, repeated cuts, and bounds and surface refusals.
- Run at least five productive elevations through the four-cart queue while tracking ore through the lift and accounts. Preserve the starter shift timing and exercise both the original and alternate recovery routes.
- Verify the integrated ROM's fixed WRAM margin, tick and input cadence, and native controller behavior on the exact linked image.
