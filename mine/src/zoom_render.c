#include "zoom_render.h"

#include <stddef.h>
#include <string.h>

#include "art_assets.h"
#include "hal.h"
#include "minerals.h"
#include "world.h"
#include "zoom_assets.h"
#include "zoom_projection.h"
#include "zoom_objects.h"
#ifdef MINE_HOURS
#include "hours/giants.h"
#include "hours/machinery.h"
#include "hours/stone.h"
#endif

enum {
    BUILD_ROWS = 4u,
    SKY_ROWS = (WORLD_SURFACE_Y + 1u) * ZOOM_CELL_TILES,
    PALETTE_MASK = 7u,
    BG_FLIP_X = 0x20u,
    BG_FLIP_Y = 0x40u,
    BG_VRAM_BANK = 0x08u,
    BG_BANK0_SLOTS = 254u,
    BG_BANK1_FIRST = 160u,
    BG_SLOTS = BG_BANK0_SLOTS + 256u - BG_BANK1_FIRST,
    BG_SLOT_BYTES = (BG_SLOTS + 7u) / 8u,
#ifdef MINE_CAMPAIGN
    BG_HOME_LOW_MULTIPLIER = 1u,
    BG_PROBE_STEP = 93u,
#else
    BG_HOME_LOW_MULTIPLIER = 17u,
    BG_PROBE_STEP = 37u,
#endif
    BG_PATTERN_MASK = 0x07ffu,
    OBJ_SLOTS = 64u,
    OBJ_PALETTE_BANK = 8u,
    OBJ_NO_ROLE = 0xffu,
#ifdef MINE_HOURS
    OBJ_STAMP_LIMIT = 16u,
    ANIMATED_FROM_Y = WORLD_FIRST_LEVEL_Y,
#else
    OBJ_STAMP_LIMIT = 9u,
    ANIMATED_FROM_Y = WORLD_LAST_LEVEL_Y + 1u - WORLD_SHALLOW_OFFSET,
#endif
    OBJ_DETAIL_CUES = 4u
};

#define OBJ_LAYOUT_ADDRESS 0xd9d8u

typedef struct {
    uint8_t tiles[ZOOM_FIELD_COLS];
    uint8_t attrs[ZOOM_FIELD_COLS];
    uint8_t revision;
} ZoomMapRow;

typedef struct {
    uint8_t low, marked_high;
} ZoomObjectPattern;

typedef struct {
    ZoomMapRow rows[2][ZOOM_FIELD_ROWS];
    uint16_t patterns[BG_SLOTS];
    uint8_t referenced[2][BG_SLOT_BYTES];
    ZoomObjectBudget object_budget;
    ZoomObject object_stage[ZOOM_OAM_CAPACITY];
    ZoomObjectPattern object_patterns[OBJ_SLOTS];
} ZoomCache;

#ifdef MINE_BANKED_ROM
__at (0xd000) ZoomCache mine_zoom_cache;
__at (0xda00) uint8_t mine_zoom_cache_ceiling;
__at (OBJ_LAYOUT_ADDRESS) uint8_t mine_zoom_oam_roles[ZOOM_OAM_CAPACITY];
#else
ZoomCache mine_zoom_cache;
uint8_t mine_zoom_oam_roles[ZOOM_OAM_CAPACITY];
#endif
typedef char ZoomCacheFits[sizeof mine_zoom_cache <= OBJ_LAYOUT_ADDRESS - 0xd000u ? 1 : -1];
const uint16_t mine_zoom_cache_bytes = sizeof mine_zoom_cache;
const uint16_t mine_zoom_bg_slot_count = BG_SLOTS;
const uint16_t mine_zoom_bg_patterns_offset = offsetof(ZoomCache, patterns);

static ZoomMapRequest visible, building;
static uint8_t visible_plane, valid, building_row, retire_row;
static uint8_t relief_visible, relief_target, relief_row;
static uint8_t relief_end[SKY_ROWS - 6u];
static uint8_t previous_objects = ZOOM_OAM_CAPACITY, object_plane, object_mark;
static int16_t object_camera_x, object_camera_y;
static PanelBounds object_panel;
#ifdef MINE_CAMPAIGN
#include "ui.h"
static uint16_t actor_tick;
/* After the normal 24-cell queue fills, collect remaining changes from
 * left to right. Each screen row requires only a single additional span. */
static uint8_t spill_first, spill_end;
#else
static uint8_t object_roles[ZOOM_OAM_CAPACITY];
#endif
static uint8_t object_atmosphere, object_cursor;
static uint8_t *object_tags;

enum { ROLE_MASK = ZOOM_MAP_ROLE_ROWS - 1u };
static ZoomMapRoles *role_cache;
static uint8_t visible_revision;
#ifdef MINE_HOURS
/* A departed wagon or cage still dirties the cached row it occupied. */
enum { ROLE_TICK_WRAPPED = 0x80u };
typedef char WorldRowFits[(WORLD_H <= ROLE_TICK_WRAPPED) ? 1 : -1];
static uint8_t cached_machine_rows;
#endif

void zoom_map_invalidate(ZoomMapRoles *cache) MINE_BANKED
{
    role_cache = cache;
    memset(role_cache, 0xff, sizeof(ZoomMapRoles) * ZOOM_MAP_ROLE_ROWS);
#ifdef MINE_HOURS
    cached_machine_rows = 0u;
#endif
    valid = 0u;
    building_row = 0u;
    retire_row = relief_row = 0u;
    memset(mine_zoom_cache.patterns, 0xff, sizeof mine_zoom_cache.patterns);
    memset(mine_zoom_cache.referenced, 0, sizeof mine_zoom_cache.referenced);
    uint8_t slot;
    for (slot = 0u; slot < OBJ_SLOTS; ++slot) {
        mine_zoom_cache.object_patterns[slot].low = (uint8_t)BG_PATTERN_MASK;
        mine_zoom_cache.object_patterns[slot].marked_high = BG_PATTERN_MASK >> 8u;
    }
    memset(mine_zoom_oam_roles, OBJ_NO_ROLE, sizeof mine_zoom_oam_roles);
    previous_objects = ZOOM_OAM_CAPACITY;
}

static const uint8_t bg_slot_masks[] = { 1u, 2u, 4u, 8u, 16u, 32u, 64u, 128u };

static uint8_t bit_for(uint16_t position)
{
    return bg_slot_masks[position & 7u];
}

static uint16_t bg_slot(uint8_t tile, uint8_t attr)
{
    if (attr & BG_VRAM_BANK) return (uint16_t)tile + BG_BANK0_SLOTS - BG_BANK1_FIRST;
    return tile > ART_HUD_WARNING ? tile - 2u : tile;
}

#if defined(MINE_CAMPAIGN) && defined(MINE_BANKED_ROM)
/* The etched yard can occupy 260 of the 350 slots at once. Release the
 * previous viewport before the next pan, including continuous D-pad motion.
 * DE = first of 20 tile ids, BC = 44-byte pin set. Same two gaps as bg_slot.
 * Keep the low byte of the row end on the stack, even across a page break. */
typedef char PinLayout[(ZOOM_FIELD_COLS==20 && BG_BANK0_SLOTS-BG_BANK1_FIRST==94 &&
                        ART_HUD_WARNING==62 && BG_VRAM_BANK==8) ? 1 : -1];
static void reference_row(const ZoomMapRow *line, uint8_t *present) __naked
{
    line; present;
    __asm
        ld hl, #20
        add hl, de
        push hl
07101$:
        ld hl, #20
        add hl, de
        bit 3, (hl)
        ld a, (de)
        ld h, #0
        jr nz, 07102$
        cp #63
        jr c, 07103$
        sub #2
        jr 07103$
07102$:
        add #94
        jr nc, 07103$
        inc h
07103$:
        ld l, a
        and #7
        srl h
        rr l
        srl l
        srl l
        add hl, bc
        push hl
        add #<(_bg_slot_masks)
        ld l, a
        ld a, #>(_bg_slot_masks)
        adc #0
        ld h, a
        ld a, (hl)
        pop hl
        or (hl)
        ld (hl), a
        inc de
        ldhl sp, #0
        ld a, (hl)
        cp e
        jr nz, 07101$
        pop hl
        ret
    __endasm;
}
#else
static void reference_row(const ZoomMapRow *line, uint8_t *present)
{
    uint8_t i;
    for (i = 0; i < ZOOM_FIELD_COLS; ++i) {
        uint16_t slot = bg_slot(line->tiles[i], line->attrs[i]);
        present[slot >> 3u] |= bit_for(slot);
    }
}
#endif

static uint8_t *requested_slots;

static void begin_span_build(void)
{
    requested_slots = mine_zoom_cache.referenced[visible_plane ^ 1u];
}

static inline uint8_t projected_attr(uint8_t flags, uint8_t base_attr, uint8_t bank)
{
    uint8_t palette = (flags >> 3u) & PALETTE_MASK;
    return (palette ? palette : base_attr & PALETTE_MASK) | bank |
           (((flags >> 1u) ^ base_attr) & BG_FLIP_X) |
           ((flags >> 1u) & BG_FLIP_Y);
}

/* Each high byte selects the home of a 256-pattern group. The campaign
 * yard has long runs of adjacent atlas IDs. A half-page stagger and a
 * stride of 93 reduce clustering on the entering strips. Both strides are
 * coprime to 350, so a complete probe still visits every slot. */
static const uint16_t bg_slot_home[] = {
#ifdef MINE_CAMPAIGN
    0u, 128u, 256u % BG_SLOTS, 384u % BG_SLOTS,
    512u % BG_SLOTS, 640u % BG_SLOTS, 768u % BG_SLOTS, 896u % BG_SLOTS
#else
    0u, 256u % BG_SLOTS, 512u % BG_SLOTS, 768u % BG_SLOTS,
    1024u % BG_SLOTS, 1280u % BG_SLOTS, 1536u % BG_SLOTS, 1792u % BG_SLOTS
#endif
};

#ifdef MINE_BANKED_ROM
/* Keep the native lease search and its fixed C layout in step. */
typedef char ZoomSlotLayoutForSM83[BG_SLOTS == 350u && BG_BANK0_SLOTS == 254u &&
#ifdef MINE_CAMPAIGN
    BG_BANK1_FIRST == 160u && BG_HOME_LOW_MULTIPLIER == 1u && BG_PROBE_STEP == 93u &&
#else
    BG_BANK1_FIRST == 160u && BG_HOME_LOW_MULTIPLIER == 17u && BG_PROBE_STEP == 37u &&
#endif
    ART_HUD_FILL == 61u && offsetof(ZoomCache, patterns) == 0x520u ? 1 : -1];

#ifdef MINE_CAMPAIGN
void zoom_patterns_a_write(uint16_t index, uint8_t slot, uint8_t plane) MINE_BANKED;
void zoom_patterns_b_write(uint16_t index, uint8_t slot, uint8_t plane) MINE_BANKED;
#else
static uint16_t upload_resolved_pattern(uint16_t packed, uint8_t base_attr, uint16_t slot)
{
    uint16_t key = packed & BG_PATTERN_MASK;
    uint8_t bank = slot >= BG_BANK0_SLOTS;
    uint8_t id = (uint8_t)slot;
    if (bank) id += (uint8_t)(BG_BANK1_FIRST - BG_BANK0_SLOTS);
    else if (id >= ART_HUD_FILL) id += 2u;
    zoom_upload_bg_pattern(key, id, bank);
    mine_zoom_cache.patterns[slot] = key;
    return ((uint16_t)projected_attr(packed >> 8u, base_attr, bank ? BG_VRAM_BANK : 0u) << 8u) | id;
}
#endif

/* SDCC passes the packed pattern in DE and the base attribute in A. The
 * search keeps the candidate in BC and the original slot on the stack only
 * if its tag misses. Result BC holds the final attribute and tile ID. */
static uint16_t resolve_pattern(uint16_t packed, uint8_t base_attr) __naked
{
    (void)packed;
    (void)base_attr;
    __asm
        push af
        ld a, d
        and #7
        add a, a
        ld l, a
        ld h, #0
        ld bc, #_bg_slot_home
        add hl, bc
        ld a, e
#ifndef MINE_CAMPAIGN
        ; Multiply the low byte by 17 before adding it to the home group.
        swap a
        and #0xf0
        add a, e
#endif
        add a, (hl)
        ld c, a
        inc hl
        ld a, (hl)
        adc #0
        ld b, a
        sub #1
        jr c, 06001$
        jr nz, 06002$
        ld a, c
        cp #0x5e
        jr c, 06001$
06002$:
        ld a, c
        sub #0x5e
        ld c, a
        ld a, b
        sbc #1
        ld b, a
06001$:
        ; Start at the home tag. It often already contains the art key.
        call 06010$
#ifdef MINE_CAMPAIGN
        jp z, 06005$
#else
        jr z, 06005$
#endif
        push bc
06003$:
        ; If the tag missed, a clear lease permits a new upload at this slot.
        call 06011$
        push af
        and (hl)
        jr z, 06004$
        pop af

        ; A leased slot belongs to another pattern. Advance by the probe
        ; stride, wrapping at 350. A return to the home slot means exhaustion.
        ld a, c
#ifdef MINE_CAMPAIGN
        add #93
#else
        add #37
#endif
        ld c, a
        jr nc, 06012$
        inc b
06012$:
        bit 0, b
        jr z, 06013$
        cp #0x5e
        jr c, 06013$
        sub #0x5e
        ld c, a
        dec b
06013$:
        ldhl sp, #0
        ld a, (hl+)
        cp c
        jr nz, 06014$
        ld a, (hl)
        cp b
        jr z, 06015$
06014$:
        call 06010$
        jr nz, 06003$
        pop hl
        jr 06005$
06015$:
        pop hl
        pop af
        ld bc, #0xffff
        ret
06004$:
        pop af
        or (hl)
        ld (hl), a
        pop hl
#ifdef MINE_CAMPAIGN
        ; BC = newly leased slot, DE = packed pattern. Store the tag and
        ; use the campaign atlas split directly. The normal SDCC trampoline
        ; preserves the ROM bank and the writer still guards each VRAM byte.
        ld hl, #(_mine_zoom_cache + 0x520)
        add hl, bc
        add hl, bc
        ld a, e
        ld (hl+), a
        ld a, d
        and #7
        ld (hl), a
        push de
        ld d, a
        ld a, b
        or a
        jr nz, 06016$
        ld a, c
        cp #0xfe
        jr nc, 06016$
        cp #0x3d
        jr c, 06017$
        inc c
        inc c
        jr 06017$
06016$:
        ld b, #1
        ld a, c
        add #0xa2
        ld c, a
06017$:
        ; C = tile, B = VBK. Match campaign/mine/export.mjs: 1008
        ; patterns in atlas A, all remaining BG patterns in B.
        push bc
        ld a, e
        sub #0xf0
        ld l, a
        ld a, d
        sbc #3
        jr c, 06018$
        ld h, a
        push hl
        ld e, #b_zoom_patterns_b_write
        ld hl, #_zoom_patterns_b_write
        call ___sdcc_bcall_ehl
        jr 06019$
06018$:
        push de
        ld e, #b_zoom_patterns_a_write
        ld hl, #_zoom_patterns_a_write
        call ___sdcc_bcall_ehl
06019$:
        pop hl
        pop bc
        pop de
        ld a, b
        swap a
        rrca
        ld e, a
        jr 06007$
#else
        ; Supply the slot as the third argument to the C upload routine.
        ; SDCC discards it on return.
        pop af
        pop hl
        push bc
        push hl
        jp _upload_resolved_pattern
#endif
06005$:
        call 06011$
        or (hl)
        ld (hl), a
        ; Convert the slot to a tile ID and its VRAM bank.
        ld e, #8
        ld a, b
        or a
        jr nz, 06006$
        ld a, c
        cp #0xfe
        jr nc, 06006$
        ld e, #0
        cp #0x3d
        jr c, 06007$
        inc c
        inc c
        jr 06007$
06006$:
        ld a, c
        add #0xa2
        ld c, a
06007$:
        ; Apply the art palette override and authored flips.
        pop af
        ld l, a
        ld a, d
        swap a
        rlca
        and #7
        jr nz, 06008$
        ld a, l
        and #7
06008$:
        or e
        ld b, a
        srl d
        ld a, d
        xor l
        and #0x20
        or b
        ld b, a
        ld a, d
        and #0x40
        or b
        ld b, a
        ret

        ; Compare the resident tag against the full eleven-bit key.
06010$:
        ld hl, #(_mine_zoom_cache + 0x520)
        add hl, bc
        add hl, bc
        ld a, (hl+)
        cp e
        ret nz
        ld a, d
        and #7
        cp (hl)
        ret

        ; Return the lease byte address in HL and its mask in A.
06011$:
        ld a, c
        and #7
        ld hl, #_bg_slot_masks
        add a, l
        ld l, a
        jr nc, 06009$
        inc h
06009$:
        ld a, (hl)
        push af
        ld h, b
        ld l, c
        srl h
        rr l
        srl h
        rr l
        srl h
        rr l
        ld a, (_requested_slots)
        add a, l
        ld l, a
        ld a, (_requested_slots + 1)
        adc #0
        ld h, a
        pop af
        ret
    __endasm;
}
#else
static uint16_t resolve_pattern(uint16_t packed, uint8_t base_attr)
{
    uint8_t flags = packed >> 8u;
    uint16_t key = packed & BG_PATTERN_MASK, slot;
    uint8_t mask, bank, id;
    uint8_t *used;
    uint8_t upload = 0u;
    uint8_t low = (uint8_t)packed;
    slot = bg_slot_home[flags & 7u] + (uint8_t)(low * BG_HOME_LOW_MULTIPLIER);
    if (slot >= BG_SLOTS) slot -= BG_SLOTS;
    uint16_t start = slot;
    do {
        if (mine_zoom_cache.patterns[slot] == key) goto found;
        mask = bit_for(slot);
        uint8_t group = slot >> 3u;
        if (!(requested_slots[group] & mask)) {
            upload = 1u;
            goto found;
        }
        slot += BG_PROBE_STEP;
        if (slot >= BG_SLOTS) slot -= BG_SLOTS;
    } while (slot != start);
    return 0xffffu;

found:
    used = &requested_slots[slot >> 3u];
    *used |= bit_for(slot);
    bank = slot >= BG_BANK0_SLOTS;
    if (bank) id = slot - BG_BANK0_SLOTS + BG_BANK1_FIRST;
    else id = slot < ART_HUD_FILL ? slot : slot + 2u;
    if (upload) {
        zoom_upload_bg_pattern(key, id, bank);
        mine_zoom_cache.patterns[slot] = key;
    }
    uint8_t attr = projected_attr(flags, base_attr, bank ? BG_VRAM_BANK : 0u);
    return ((uint16_t)attr << 8u) | id;
}
#endif

static uint8_t relief_at(uint8_t y)
{
    /* The ridge lags half the first four camera tiles. Keep its offset
     * fixed deeper in the mine so a pan can reuse the retained skyline. */
    y >>= 1u;
    return y < 2u ? y : 2u;
}

static uint8_t surface_change(const ZoomMapRequest *old, const ZoomMapRequest *request)
{
    return old->settlement != request->settlement || old->night != request->night ||
           relief_at(old->y) != relief_at(request->y);
}

static uint8_t role_tile(const ZoomMapRoles *roles, uint8_t x, uint8_t foxfire)
{
    uint8_t tile = roles->tiles[x];
#ifdef MINE_HOURS
    return hours_stone_tile(tile, foxfire);
#else
    if (tile == MINE_FOXFIRE_BG_TILE && (roles->attrs[x] & BG_VRAM_BANK))
        return foxfire ? ART_ORE_FOXFIRE_GLINT : ART_ORE_FOXFIRE;
    return tile;
#endif
}

static uint8_t surface_tile_role(uint8_t tile)
{
    return tile == ART_SURFACE_SKY || tile == ART_SURFACE_FLOOR;
}

#ifdef MINE_HOURS
static const ZoomTile *detail_plant(uint8_t tile, uint8_t *attr, uint8_t sub_y, ZoomTile *pieces)
{
    const ZoomTile *art = &zoom_bg_cells[zoom_bg_roles[tile]][sub_y];
    uint8_t inlay = *attr;
    if (!(inlay & HOURS_MACHINE_INLAY)) return art;
    pieces[0] = art[0]; pieces[1] = art[1]; pieces[2] = art[2];
    hours_machine_patterns(tile, attr, sub_y, pieces);
    return pieces;
}
#endif

static uint8_t fill_geology_span(ZoomMapRow *row, const ZoomMapRequest *request,
                                 const ZoomSpan *span, const ZoomMapRoles *roles,
                                 uint8_t sub_y)
{
    uint8_t tile_x = request->x + span->first;
    uint8_t world_x = zoom_cell_index[tile_x];
    uint8_t sub_x = tile_x - world_x * ZOOM_CELL_TILES;
    uint8_t remaining = span->count;
    uint8_t *tile_out = &row->tiles[span->first], *attr_out = &row->attrs[span->first];
    while (remaining) {
#ifdef MINE_HOURS
        uint8_t tile = role_tile(roles, world_x, request->foxfire);
        uint8_t attrs = roles->attrs[world_x++];
        ZoomTile decorated[3];
        const ZoomTile *art = detail_plant(tile, &attrs, sub_y, decorated);
#else
        uint8_t tile = roles->tiles[world_x];
        uint8_t attrs = roles->attrs[world_x++];
        if (tile == MINE_FOXFIRE_BG_TILE && (attrs & BG_VRAM_BANK))
            tile = request->foxfire ? ART_ORE_FOXFIRE_GLINT : ART_ORE_FOXFIRE;
        const uint16_t *art = &zoom_bg_cells[zoom_bg_roles[tile]][sub_y];
#endif
        do {
            uint16_t resolved = resolve_pattern(art[attrs & BG_FLIP_X ? 2u - sub_x : sub_x], attrs);
            if (resolved == 0xffffu) return 0u;
            *tile_out++ = (uint8_t)resolved;
            *attr_out++ = resolved >> 8u;
        } while (--remaining && ++sub_x != ZOOM_CELL_TILES);
        sub_x = 0u;
    }
    return 1u;
}

static uint8_t fill_detail_span(ZoomMapRow *row, const ZoomMapRequest *request,
                                uint8_t tile_y, const ZoomSpan *span, const ZoomMapRoles *roles,
                                uint8_t sub_y, const ZoomMapRow *old,
                                int8_t shift, const PanelBounds *panel)
{
    uint8_t tile_x = request->x + span->first;
    uint8_t world_x = zoom_cell_index[tile_x];
    uint8_t sub_x = tile_x - world_x * ZOOM_CELL_TILES;
    uint8_t i = span->first, end = i + span->count;
    ZoomTile surface[ZOOM_FIELD_COLS];
    uint8_t sky = tile_y < SKY_ROWS;
    uint8_t masked = panel && (uint8_t)(tile_y - request->y - panel->y) < panel->height;

    if (sky) {
        zoom_surface_span(request->settlement, tile_x, tile_y,
                          relief_target, request->night, span->count, surface);
    }
    while (i < end) {
        uint8_t tile = role_tile(roles, world_x, request->foxfire);
        uint8_t base_attr = roles->attrs[world_x];
#ifdef MINE_HOURS
        ZoomTile decorated[3];
        const ZoomTile *art = detail_plant(tile, &base_attr, sub_y, decorated);
#else
        const uint16_t *art = &zoom_bg_cells[zoom_bg_roles[tile]][sub_y];
#endif
        uint8_t use_surface = sky && surface_tile_role(tile);
        do {
            uint16_t packed = use_surface ? surface[i - span->first] :
                art[base_attr & BG_FLIP_X ? 2u - sub_x : sub_x];
            uint16_t resolved;
            uint8_t old_id = 0u, old_attr = 0u;
            if (old) {
                uint8_t prior = i + shift;
                old_id = old->tiles[prior];
                old_attr = old->attrs[prior];
                uint16_t slot = bg_slot(old_id, old_attr);
                if (mine_zoom_cache.patterns[slot] == (packed & BG_PATTERN_MASK)) {
                    row->tiles[i] = old_id;
                    row->attrs[i] = projected_attr(packed >> 8u, base_attr, old_attr & BG_VRAM_BANK);
                    goto compare;
                }
            }
            resolved = resolve_pattern(packed, base_attr);
            if (resolved == 0xffffu) return 0u;
            row->tiles[i] = (uint8_t)resolved;
            row->attrs[i] = resolved >> 8u;

compare:
            if (old && (!masked || (uint8_t)(i - panel->x) >= panel->width) &&
                (old_id != row->tiles[i] || old_attr != row->attrs[i]) &&
                !hal_zoom_queue_cell((request->x + i) & ZOOM_RING_MASK, tile_y & ZOOM_RING_MASK,
                                     row->tiles[i], row->attrs[i])) {
#ifdef MINE_CAMPAIGN
                if (!spill_end) spill_first = i;
                spill_end = i + 1u;
#else
                return 0u;
#endif
            }
        } while (++i < end && ++sub_x < ZOOM_CELL_TILES);
        sub_x = 0u;
        ++world_x;
    }
    return 1u;
}

/* Prepare a pair of map rows without changing the visible skyline. */
static uint8_t prepare_relief(ZoomMapRow *row, uint8_t y)
{
    ZoomTile tiles[ZOOM_FIELD_COLS];
    const ZoomMapRoles *roles = &role_cache[zoom_cell_index[y] & ROLE_MASK];
    uint8_t x = visible.x;
    uint8_t i;
    row->revision = ZOOM_FIELD_COLS;
    relief_end[y - 6u] = ZOOM_FIELD_COLS;
    if (!zoom_surface_relief_span(visible.settlement, x, y,
                                  relief_visible, relief_target, ZOOM_FIELD_COLS, tiles)) return 1u;
    for (i = 0u; i < ZOOM_FIELD_COLS; ++i, ++x) {
        ZoomTile tile = tiles[i];
        if (!tile) continue;
        uint8_t world_x = zoom_cell_index[x];
        if (!surface_tile_role(roles->tiles[world_x])) continue;
        ZoomTile resolved = resolve_pattern(tile, roles->attrs[world_x]);
        if (resolved == 0xffffu) return 0u;
        if (i < row->revision) row->revision = i;
        relief_end[y - 6u] = i + 1u;
        row->tiles[i] = (uint8_t)resolved;
        row->attrs[i] = resolved >> 8u;
    }
    return 1u;
}

static uint8_t lift_change(uint8_t old_y, uint8_t lift_y, uint8_t world_y)
{
    return (world_y < old_y) != (world_y < lift_y);
}

static uint8_t roles_stale(const ZoomMapRoles *roles, uint8_t world_y,
                           uint8_t revision, uint8_t lift_y
#ifdef MINE_HOURS
                           , uint8_t machine_row
#endif
                           )
{
    return roles->world_y != world_y || roles->revision != revision ||
#ifdef MINE_HOURS
           ((machine_row || (cached_machine_rows & bg_slot_masks[world_y & ROLE_MASK])) &&
            roles->tick != actor_tick) ||
#elif defined(MINE_CAMPAIGN)
           (world_y>=WORLD_SURFACE_Y && world_y<=world_shaft_bottom() && roles->tick!=actor_tick) ||
#endif
           lift_change(roles->lift_y, lift_y, world_y);
}

static void refresh_roles(ZoomMapRoles *roles, uint8_t world_y, uint8_t revision, uint8_t lift_y
#ifdef MINE_HOURS
                          , uint8_t machine_row
#endif
                          )
{
    roles->world_y = world_y;
    roles->revision = revision;
    roles->lift_y = lift_y;
    render_zoom_roles(world_y, lift_y, roles->tiles, roles->attrs);
#ifdef MINE_CAMPAIGN
    roles->tick=actor_tick;
#ifdef MINE_HOURS
    uint8_t slot = bg_slot_masks[world_y & ROLE_MASK];
    cached_machine_rows &= (uint8_t)~slot;
    if (machine_row && world_y >= WORLD_SURFACE_Y && world_y <= world_shaft_bottom()) {
        cached_machine_rows |= slot;
        hours_machine_detail(roles);
    }
#else
    if (world_y>=WORLD_SURFACE_Y && world_y<=world_shaft_bottom()) campaign_actors(roles);
#endif
#endif
}

#ifdef MINE_CAMPAIGN
/* render_zoom_roles assigns a single role and palette above the yard.
 * A fresh span has no overlap, machinery or old cell comparisons. Read
 * the authored skyline with the current parallax and night parameters. */
static uint8_t sky_span(ZoomMapRow *row, const ZoomMapRequest *request,
                        uint8_t tile_y, const ZoomSpan *span)
{
    ZoomTile source[ZOOM_FIELD_COLS];
    ZoomTile *in = source;
    uint8_t *out = &row->tiles[span->first];
    uint8_t *attrs = &row->attrs[span->first];
    uint8_t count = span->count;
    zoom_surface_span(request->settlement, request->x + span->first, tile_y,
                      relief_target, request->night, count, source);
    while (count--) {
        uint16_t packed = resolve_pattern(*in++, ART_P_VIOLET);
        if (packed == 0xffffu) return 0u;
        *out++ = (uint8_t)packed;
        *attrs++ = packed >> 8u;
    }
    return 1u;
}
#endif

static uint8_t fill_entering_span(ZoomMapRow *row, const ZoomMapRequest *request,
                                  uint8_t tile_y, const ZoomSpan *span,
                                  const ZoomMapRoles *roles, uint8_t sub_y)
{
    if (tile_y >= SKY_ROWS) return fill_geology_span(row, request, span, roles, sub_y);
#ifdef MINE_CAMPAIGN
    if (tile_y < WORLD_SURFACE_Y * ZOOM_CELL_TILES) return sky_span(row, request, tile_y, span);
#endif
    return fill_detail_span(row, request, tile_y, span, roles, sub_y, NULL, 0, NULL);
}

static void write_span(const ZoomMapRow *row, const ZoomMapRequest *request,
                       uint8_t screen_row, const ZoomSpan *span)
{
    if (!span->count) return;
    uint8_t x = (request->x + span->first) & ZOOM_RING_MASK;
    uint8_t y = (request->y + screen_row) & ZOOM_RING_MASK;
    hal_zoom_bg_span(x, y, span->count, &row->tiles[span->first], &row->attrs[span->first]);
}

static uint8_t same_origin(const ZoomMapRequest *old, const ZoomMapRequest *request)
{
    return old->x == request->x && old->y == request->y && old->session == request->session;
}

static void publish_map(const ZoomMapRequest *request)
{
    visible = *request;
    relief_visible = relief_target;
    visible_revision = world_render_revision();
    visible_plane ^= 1u;
    valid = 1u;
    retire_row = 0u;
    building_row = 0u;
}

static ZoomMapResult build_hidden(const ZoomMapRequest *request)
{
    static const ZoomSpan screen_span = { 0u, ZOOM_FIELD_COLS };
    ZoomMapRow *next_rows = mine_zoom_cache.rows[visible_plane ^ 1u];
    uint8_t row, stop, tile_y, world_y, sub_y, previous = building_row;

    if (!building_row || !same_origin(&building, request)) {
        building_row = 0u;
    } else {
        uint8_t sky_changed = surface_change(&building, request);
        uint8_t fox_changed = building.foxfire != request->foxfire;
        for (row = 0u; row < building_row; ++row) {
            tile_y = request->y + row;
            world_y = zoom_cell_index[tile_y];
            if (next_rows[row].revision != world_row_revision(world_y) ||
#ifdef MINE_CAMPAIGN
                (world_y>=WORLD_SURFACE_Y && world_y<=world_shaft_bottom() && building.tick!=request->tick) ||
#endif
                lift_change(building.lift_y, request->lift_y, world_y) ||
                (sky_changed && tile_y < SKY_ROWS) ||
                (fox_changed && world_y >= ANIMATED_FROM_Y)) {
                building_row = row;
                break;
            }
        }
    }
    if (!building_row || building_row < previous) {
        uint8_t *present = mine_zoom_cache.referenced[visible_plane ^ 1u];
        memset(present, 0, BG_SLOT_BYTES);
        for (row = 0u; row < building_row; ++row) reference_row(&next_rows[row], present);
    }
    if (building.session != request->session) {
        memset(role_cache, 0xff, sizeof(ZoomMapRoles) * ZOOM_MAP_ROLE_ROWS);
#ifdef MINE_HOURS
        cached_machine_rows = 0u;
#endif
    }
    building = *request;
    relief_target = relief_at(request->y);
    begin_span_build();
    stop = building_row + BUILD_ROWS;
    if (stop > ZOOM_FIELD_ROWS) stop = ZOOM_FIELD_ROWS;
    tile_y = request->y + building_row;
    world_y = zoom_cell_index[tile_y];
#ifdef MINE_HOURS
    uint8_t machine_rows = hours_machine_detail_rows(world_y);
#endif
    sub_y = (tile_y - world_y * ZOOM_CELL_TILES) * ZOOM_CELL_TILES;
    for (row = building_row; row < stop; ++row, ++tile_y) {
        ZoomMapRow *line = &next_rows[row];
        ZoomMapRoles *roles = &role_cache[world_y & ROLE_MASK];
        uint8_t revision = world_row_revision(world_y);
#ifdef MINE_HOURS
        if (roles_stale(roles, world_y, revision, request->lift_y, machine_rows & 1u))
            refresh_roles(roles, world_y, revision, request->lift_y, machine_rows & 1u);
#else
        if (roles_stale(roles, world_y, revision, request->lift_y))
            refresh_roles(roles, world_y, revision, request->lift_y);
#endif
        line->revision = revision;
        if (!fill_entering_span(line, request, tile_y, &screen_span, roles, sub_y))
            return ZOOM_MAP_FAILED;
        write_span(line, request, row, &screen_span);
        sub_y += ZOOM_CELL_TILES;
        if (sub_y == ZOOM_CELL_TILES * ZOOM_CELL_TILES) {
            sub_y = 0u;
            ++world_y;
#ifdef MINE_HOURS
            machine_rows >>= 1u;
#endif
        }
    }
    building_row = stop;
    if (building_row != ZOOM_FIELD_ROWS) return ZOOM_MAP_BUILDING;
    publish_map(request);
    return ZOOM_MAP_READY;
}

static void compare_roles(const ZoomMapRoles *old, const ZoomMapRoles *next, uint8_t first,
                          uint8_t stop, uint8_t fox_changed, uint8_t *changed)
{
    uint8_t x;
    for (x = first; x < stop; ++x) {
#ifdef MINE_HOURS
        uint8_t tile = next->tiles[x];
        changed[x] = old->tiles[x] != tile || old->attrs[x] != next->attrs[x] ||
                     (fox_changed && (tile == HOURS_STONE_WATER || tile == HOURS_STONE_COPPER ||
                                      tile == HOURS_STONE_FOXFIRE));
#else
        changed[x] = old->tiles[x] != next->tiles[x] || old->attrs[x] != next->attrs[x] ||
                     (fox_changed && next->tiles[x] == MINE_FOXFIRE_BG_TILE &&
                      (next->attrs[x] & BG_VRAM_BANK));
#endif
    }
}

ZoomMapResult zoom_map_update(const ZoomMapRequest *request, const PanelBounds *panel,
                              uint8_t field_hidden) MINE_BANKED
{
    const ZoomCamera prior = { visible.x, visible.y }, camera = { request->x, request->y };
    const ZoomMapRow *old_rows = mine_zoom_cache.rows[visible_plane];
    ZoomMapRow *next_rows = mine_zoom_cache.rows[visible_plane ^ 1u];
    static const ZoomSpan screen_span = { 0u, ZOOM_FIELD_COLS };
    ZoomSpan entering, dirty;
    uint8_t row, tile_y, world_y, sub_y, revision = 0u;
    uint8_t sky_changed, fox_changed, roles_changed = 0u;
    uint8_t change[WORLD_W];
    ZoomMapRoles *roles = NULL;
    int8_t shift = request->x - visible.x;
    uint8_t dy = request->y - visible.y;

    if (request->x > ZOOM_DETAIL_MAX_X || request->y > ZOOM_DETAIL_MAX_Y) return ZOOM_MAP_FAILED;
#ifdef MINE_CAMPAIGN
#ifdef MINE_HOURS
    if (request->tick < actor_tick) {
        /* Preserve the previous role IDs for comparison but force any old
         * machine row to refresh even if its sixteen-bit tick now matches. */
        for (row = 0u; row < ZOOM_MAP_ROLE_ROWS; ++row)
            if (cached_machine_rows & bg_slot_masks[row]) role_cache[row].world_y |= ROLE_TICK_WRAPPED;
    }
#endif
    actor_tick=request->tick;
#endif
    if (field_hidden) return build_hidden(request);
    if (!valid || visible.session != request->session ||
        !zoom_is_small_pan(&prior, &camera) ||
        (panel->height && (shift || dy))) return ZOOM_MAP_NEEDS_TRANSITION;

    sky_changed = request->y < SKY_ROWS &&
        (visible.settlement != request->settlement || visible.night != request->night);
    fox_changed = visible.foxfire != request->foxfire &&
                  request->y + ZOOM_FIELD_ROWS > ANIMATED_FROM_Y * ZOOM_CELL_TILES;
    if (!shift && !dy && !sky_changed && !fox_changed &&
#ifdef MINE_CAMPAIGN
        (visible.tick==request->tick || request->y>=(world_shaft_bottom()+1u)*ZOOM_CELL_TILES) &&
#endif
        (visible.lift_y == request->lift_y ||
         request->x + ZOOM_FIELD_COLS <= SHAFT_X * ZOOM_CELL_TILES ||
         request->x >= (SHAFT_X + 1u) * ZOOM_CELL_TILES) &&
        visible_revision == world_render_revision()) return ZOOM_MAP_READY;

    relief_row = 0u;
    relief_target = request->y < SKY_ROWS ? relief_visible : relief_at(request->y);
    begin_span_build();
    /* The request pins every currently displayed slot until the camera latch. */
    memcpy(requested_slots, mine_zoom_cache.referenced[visible_plane], BG_SLOT_BYTES);
    entering.count = shift < 0 ? -shift : shift;
    entering.first = shift < 0 ? 0u : ZOOM_FIELD_COLS - entering.count;
    uint8_t column = shift < 0 ? entering.count : 0u;
    uint8_t old_column = column + shift, retained = ZOOM_FIELD_COLS - entering.count;
    uint8_t first = zoom_cell_index[request->x + column];
    uint8_t last = zoom_cell_index[request->x + column + retained - 1u] + 1u;
    tile_y = request->y;
    world_y = zoom_cell_index[tile_y];
#ifdef MINE_HOURS
    uint8_t machine_rows = hours_machine_detail_rows(world_y);
#endif
    sub_y = (tile_y - world_y * ZOOM_CELL_TILES) * ZOOM_CELL_TILES;
    for (row = 0u; row < ZOOM_FIELD_ROWS; ++row, ++tile_y) {
        const uint8_t old_row = row + dy;
        ZoomMapRow *next = &next_rows[row];
#ifdef MINE_CAMPAIGN
        spill_end = 0;
#endif
        if (!roles || !sub_y) {
            roles = &role_cache[world_y & ROLE_MASK];
            revision = world_row_revision(world_y);
            uint8_t fox = fox_changed && world_y >= ANIMATED_FROM_Y;
            roles_changed = 0u;
#ifdef MINE_HOURS
            if (roles_stale(roles, world_y, revision, request->lift_y, machine_rows & 1u)) {
                ZoomMapRoles before = *roles;
                refresh_roles(roles, world_y, revision, request->lift_y, machine_rows & 1u);
                before.world_y &= (uint8_t)~ROLE_TICK_WRAPPED;
#else
            if (roles_stale(roles, world_y, revision, request->lift_y)) {
                ZoomMapRoles before = *roles;
                refresh_roles(roles, world_y, revision, request->lift_y);
#endif
                if (before.world_y == world_y) {
                    compare_roles(&before, roles, first, last, fox, change);
                    roles_changed = 1u;
                }
            } else if (fox) {
                compare_roles(roles, roles, first, last, fox, change);
                roles_changed = 1u;
            }
        }
        next->revision = revision;
        if (old_row >= ZOOM_FIELD_ROWS) {
            if (!fill_entering_span(next, request, tile_y, &screen_span, roles, sub_y)) goto hide;
            write_span(next, request, row, &screen_span);
        } else {
            const ZoomMapRow *old = &old_rows[old_row];
            if (sky_changed && tile_y < SKY_ROWS) {
                dirty.first = column;
                dirty.count = retained;
                if (!fill_detail_span(next, request, tile_y, &dirty, roles, sub_y, old, shift, panel)) goto hide;
            } else {
                memcpy(&next->tiles[column], &old->tiles[old_column], retained);
                memcpy(&next->attrs[column], &old->attrs[old_column], retained);
                if (roles_changed) {
                    uint8_t x = first;
                    uint8_t stop = column + retained;
                    uint8_t edge = (x + 1u) * ZOOM_CELL_TILES - request->x;
                    uint8_t pos;
                    for (pos = column; pos < stop; pos = edge, edge += ZOOM_CELL_TILES, ++x) {
                        if (change[x]) {
                            dirty.first = pos;
                            dirty.count = (edge < stop ? edge : stop) - pos;
                            if (!fill_detail_span(next, request, tile_y, &dirty, roles, sub_y, old, shift, panel)) goto hide;
                        }
                    }
                }
            }
            if (entering.count) {
                if (!fill_entering_span(next, request, tile_y, &entering, roles, sub_y)) goto hide;
                write_span(next, request, row, &entering);
            }
#ifdef MINE_CAMPAIGN
            /* Keep the first changes in the fast VBlank queue. Publish
             * extra changes using the pinned next plane, in scan order.
             * A menu needs its own row buffer for animating the panel. */
            if (spill_end) {
                if (panel->height || ui_menu_rows() || mine_view_pending) goto hide;
                if (!hal_zoom_stage_relief((request->x + spill_first) & ZOOM_RING_MASK,
                                            tile_y & ZOOM_RING_MASK, spill_end - spill_first,
                                            next->tiles + spill_first, next->attrs + spill_first))
                    goto hide;
            }
#endif
        }
        sub_y += ZOOM_CELL_TILES;
        if (sub_y == ZOOM_CELL_TILES * ZOOM_CELL_TILES) {
            sub_y = 0u;
            ++world_y;
#ifdef MINE_HOURS
            machine_rows >>= 1u;
#endif
        }
    }
    publish_map(request);
    return ZOOM_MAP_READY;

hide:
    retire_row = 0u;
    hal_zoom_discard();
    return ZOOM_MAP_NEEDS_TRANSITION;
}

void zoom_map_retire(void) MINE_BANKED
{
    if (!valid || relief_row || retire_row >= ZOOM_FIELD_ROWS) return;
    uint8_t *retained = mine_zoom_cache.referenced[visible_plane ^ 1u];
    if (!retire_row) memset(retained, 0, BG_SLOT_BYTES);
#ifdef MINE_CAMPAIGN
    while (retire_row < ZOOM_FIELD_ROWS)
        reference_row(&mine_zoom_cache.rows[visible_plane][retire_row++], retained);
#else
    reference_row(&mine_zoom_cache.rows[visible_plane][retire_row++], retained);
    reference_row(&mine_zoom_cache.rows[visible_plane][retire_row++], retained);
#endif
    if (retire_row == ZOOM_FIELD_ROWS) {
        memcpy(mine_zoom_cache.referenced[visible_plane], retained, BG_SLOT_BYTES);
    }
}

uint8_t zoom_map_refine_relief(void) MINE_BANKED
{
    uint8_t desired = relief_at(visible.y);
    if (!valid || visible.y >= SKY_ROWS || ! (desired ^ relief_visible)) return 0u;
    uint8_t first = visible.y < 6u ? 6u : visible.y;
    ZoomMapRow *active = mine_zoom_cache.rows[visible_plane];
    ZoomMapRow *next = mine_zoom_cache.rows[visible_plane ^ 1u];
    if (!relief_row) {
        relief_row = first;
        relief_target = desired > relief_visible ? relief_visible + 1u : relief_visible - 1u;
        begin_span_build();
        memcpy(requested_slots, mine_zoom_cache.referenced[visible_plane], BG_SLOT_BYTES);
    }
    uint8_t i;
    if (relief_row < SKY_ROWS) {
        i = relief_row - visible.y;
        next[i] = active[i];
        if (!prepare_relief(&next[i], relief_row++)) goto discard;
        return 0u;
    }

    uint8_t dirty = 0u, y;
    for (y = first; y < SKY_ROWS; ++y) {
        i = y - visible.y;
        uint8_t left = next[i].revision, right = relief_end[y - 6u];
        if (left == right) continue;
        if (!hal_zoom_stage_relief((visible.x + left) & ZOOM_RING_MASK, y, right - left,
                                  &next[i].tiles[left], &next[i].attrs[left])) goto discard;
        dirty = 1u;
    }
    for (y = first; y < SKY_ROWS; ++y) {
        i = y - visible.y;
        uint8_t left = next[i].revision, width = relief_end[y - 6u] - left;
        if (!width) continue;
        memcpy(active[i].tiles + left, next[i].tiles + left, width);
        memcpy(active[i].attrs + left, next[i].attrs + left, width);
    }
    memcpy(mine_zoom_cache.referenced[visible_plane], requested_slots, BG_SLOT_BYTES);
    relief_visible = relief_target;
    relief_row = retire_row = 0u;
    return dirty;

discard:
    relief_row = retire_row = 0u;
    hal_zoom_discard();
    return 0u;
}

void zoom_map_restore_panel(const PanelBounds *panel) MINE_BANKED
{
    uint8_t end = panel->y + panel->height, row;
    const ZoomMapRow *lines = mine_zoom_cache.rows[visible_plane];
    for (row = panel->y; row < end; ++row) {
        const ZoomMapRow *line = &lines[row];
        uint8_t x = (visible.x + panel->x) & ZOOM_RING_MASK;
        uint8_t y = (visible.y + row) & ZOOM_RING_MASK;
        hal_panel_row(x, y, panel->width, &line->tiles[panel->x], &line->attrs[panel->x]);
    }
}

static void clear_next_object_patterns(void)
{
    uint8_t count = OBJ_SLOTS;
    ZoomObjectPattern *pattern = mine_zoom_cache.object_patterns;
    object_mark = object_plane ? 0x40u : 0x80u;
    uint8_t keep = (uint8_t)~object_mark;
    do {
        pattern->marked_high &= keep;
        ++pattern;
    } while (--count);
}

void zoom_sprites_begin(const ZoomMapRequest *request, const PanelBounds *panel) MINE_BANKED
{
    clear_next_object_patterns();
    memset(&mine_zoom_cache.object_budget, 0, sizeof mine_zoom_cache.object_budget);
    object_camera_x = (uint16_t)request->x * ZOOM_TILE_PIXELS;
    object_camera_y = (uint16_t)request->y * ZOOM_TILE_PIXELS;
    object_panel = *panel;
    hal_hold_sprites();
}

#if defined(MINE_CAMPAIGN) && defined(MINE_BANKED_ROM)
/* Fast path for the same 64-slot linear probe. The table fits in one page.
 * DE = 11-bit key, C = slot, B = probes remaining, HL = tag address. */
typedef char ObjectTagLayout[(offsetof(ZoomCache, object_patterns)==0x955u &&
                             OBJ_SLOTS==64u && sizeof(ZoomObjectPattern)==2u) ? 1 : -1];
void zoom_patterns_c_write(uint16_t index, uint8_t slot, uint8_t plane) MINE_BANKED;
static uint8_t object_pattern(uint16_t key) __naked
{
    key;
    __asm
        ld a, d
        swap a
        or d
        xor e
        and #63
        ld c, a
        ld b, #64
        add a, a
        add #<(_mine_zoom_cache + 0x955)
        ld l, a
        ld h, #>(_mine_zoom_cache + 0x955)
07301$:
        ld a, (hl+)
        cp e
        jr nz, 07302$
        ld a, (hl)
        and #7
        cp d
        jr z, 07305$
07302$:
        ld a, (hl)
        and #0xc0
        jr z, 07304$
        inc l
        inc c
        bit 6, c
        jr z, 07303$
        ld c, #0
        ld l, #<(_mine_zoom_cache + 0x955)
07303$:
        dec b
        jr nz, 07301$
        ld a, #0xff
        ret
07304$:
        ld (hl), d
        dec l
        ld (hl), e
        inc l
        ; Page C is the dedicated OBJ atlas. Plane 2 selects its sprite writer.
        ld b, #2
        push hl
        push bc
        push de
        ld e, #b_zoom_patterns_c_write
        ld hl, #_zoom_patterns_c_write
        call ___sdcc_bcall_ehl
        pop hl
        pop bc
        pop hl
07305$:
        ld a, (_object_mark)
        or (hl)
        ld (hl), a
        ld a, c
        ret
    __endasm;
}
#else
static uint8_t object_pattern(uint16_t key)
{
    uint8_t low = (uint8_t)key, high = (uint8_t)(key >> 8u);
    uint8_t start = (low ^ (high * 17u)) & (OBJ_SLOTS - 1u);
    uint8_t i = start;
    ZoomObjectPattern *const entries = mine_zoom_cache.object_patterns;
    ZoomObjectPattern *entry = entries + start;
    do {
        uint8_t old_high = entry->marked_high;
        if (entry->low == low && (old_high & (BG_PATTERN_MASK >> 8u)) == high) {
            entry->marked_high = old_high | object_mark;
            return i;
        }
        if (!(old_high & 0xc0u)) {
            zoom_upload_obj_pattern(key, i);
            entry->low = low;
            entry->marked_high = high | object_mark;
            return i;
        }
        ++entry;
        if (++i == OBJ_SLOTS) {
            i = 0u;
            entry = entries;
        }
    } while (i != start);
    return OBJ_NO_ROLE;
}
#endif

#if defined(MINE_CAMPAIGN) && defined(MINE_BANKED_ROM)
/* The caller has clipped every sprite to -7..120 in screen Y. Scan its
 * one to eight visible lines before incrementing any of them. */
typedef char ObjectLineLayout[(offsetof(ZoomCache, object_budget.scanline)==0x835u &&
                              ZOOM_OAM_LINE_LIMIT==10u && ZOOM_OAM_FIELD_HEIGHT==128u) ? 1 : -1];
static uint8_t lines_full(uint8_t biased_y) __naked
{
    biased_y;
    __asm
        ld b, #8
        sub #16
        jr nc, 07201$
        add #8
        ld b, a
        xor a
07201$:
        ld hl, #(_mine_zoom_cache + 0x835)
        add a, l
        ld l, a
        ld c, b
07202$:
        ld a, (hl+)
        cp #10
        ret nc
        dec b
        jr nz, 07202$
07203$:
        dec hl
        inc (hl)
        dec c
        jr nz, 07203$
        xor a
        ret
    __endasm;
}

static void change_object_lines(const ZoomObject *ob, uint8_t delta);

/* Reserve complete stamps. Roll back earlier pieces on a full scanline.
 * The field renderer stages the unmasked scene and applies panel clipping
 * later. Keep the generic masked path for callers supplying a panel. */
static uint8_t place_visible(const ZoomObjectStamp *stamp)
{
    ZoomObjectBudget *budget = &mine_zoom_cache.object_budget;
    if (object_panel.height)
        return zoom_object_stamp(budget, &object_panel, stamp, mine_zoom_cache.object_stage);
    uint8_t count = stamp->count;
    if (budget->count + count > ZOOM_OAM_CAPACITY) return 0u;
    ZoomObject *out = &mine_zoom_cache.object_stage[budget->count];
    const ZoomObjectPiece *piece = stamp->pieces;
    uint8_t x = (uint8_t)(stamp->x + 8), y = (uint8_t)(stamp->y + 16);
    uint8_t i;
    for (i = 0u; i < count; ++i, ++piece, ++out) {
        uint8_t row = y + piece->y;
        if (lines_full(row)) {
            while (i--) change_object_lines(--out, (uint8_t)-1);
            return 0u;
        }
        out->y = row;
        out->x = x + piece->x;
        out->tile = piece->tile;
        out->attr = piece->attr;
    }
    budget->count += count;
    return count;
}
#endif

static uint8_t add_stamp(int16_t x, int16_t y, uint8_t art, uint8_t role, uint8_t attr,
#ifdef MINE_HOURS
                         const ZoomObjPiece *candidate, uint8_t count, uint8_t dx, uint8_t dy)
#else
                         const ZoomObjRole *stamp)
#endif
{
    ZoomObjectPiece pieces[OBJ_STAMP_LIMIT];
    ZoomObjectStamp staged = { x, y, pieces, 0u };
    uint8_t i, original_count = mine_zoom_cache.object_budget.count;
#ifndef MINE_HOURS
    uint8_t count = stamp->count;
#endif
    uint8_t flip_x = attr & BG_FLIP_X, flip_y = attr & BG_FLIP_Y;
    uint8_t base_attr = (attr & (uint8_t)~PALETTE_MASK) | OBJ_PALETTE_BANK;
#ifndef MINE_HOURS
    const ZoomObjPiece *candidate = &zoom_obj_pieces[stamp->first];
#endif
    ZoomObjectPiece *piece = pieces;
    for (i = 0u; i < count && staged.count < OBJ_STAMP_LIMIT; ++i, ++candidate) {
#ifdef MINE_HOURS
        uint8_t offset_x = flip_x ? dx - candidate->x : candidate->x;
        uint8_t offset_y = flip_y ? dy - candidate->y : candidate->y;
#else
        uint8_t offset_x = flip_x ? 16u - candidate->x : candidate->x;
        uint8_t offset_y = flip_y ? 16u - candidate->y : candidate->y;
#endif
        int16_t piece_x = x + offset_x, piece_y = y + offset_y;
        /* Bias the coordinate so either clipped edge fails one test. */
        if ((uint16_t)(piece_x + ZOOM_TILE_PIXELS - 1u) >= ZOOM_FIELD_WIDTH + ZOOM_TILE_PIXELS - 1u ||
            (uint16_t)(piece_y + ZOOM_TILE_PIXELS - 1u) >= ZOOM_FIELD_HEIGHT) continue;
        uint16_t packed = candidate->packed;
        uint8_t metadata = packed >> 8u;
        uint8_t slot = object_pattern(packed & BG_PATTERN_MASK);
        if (slot == OBJ_NO_ROLE) return 0u;
        /* OBJ stamp metadata uses the same palette and flip packing as BG. */
        piece->x = offset_x;
        piece->y = offset_y;
        piece->tile = slot;
        piece->attr = (base_attr | ((metadata >> 3u) & PALETTE_MASK)) ^
                      ((metadata >> 1u) & (BG_FLIP_X | BG_FLIP_Y));
        ++piece;
        ++staged.count;
    }
#if defined(MINE_CAMPAIGN) && defined(MINE_BANKED_ROM)
    count = place_visible(&staged);
#else
    count = zoom_object_stamp(&mine_zoom_cache.object_budget, &object_panel,
                                      &staged, mine_zoom_cache.object_stage);
#endif
    for (i = 0u; i < count; ++i) {
        uint8_t slot = original_count + i;
        mine_zoom_oam_roles[slot] = art;
        if (object_tags) object_tags[slot] = art;
#ifndef MINE_CAMPAIGN
        object_roles[slot] = role;
#else
        (void)role;
#endif
    }
    return count;
}

static uint8_t add_role(int16_t x, int16_t y, uint8_t art, uint8_t role, uint8_t attr)
{
    x -= object_camera_x;
    y -= object_camera_y;
    if ((uint16_t)(x + ZOOM_CELL_PIXELS - 1u) >= ZOOM_FIELD_WIDTH + ZOOM_CELL_PIXELS - 1u ||
        (uint16_t)(y + ZOOM_CELL_PIXELS - 1u) >= ZOOM_FIELD_HEIGHT + ZOOM_CELL_PIXELS - 1u ||
        role == OBJ_NO_ROLE) return 0u;
    const ZoomObjRole *stamp = &zoom_obj_stamps[role];
#ifndef MINE_CAMPAIGN
    if (stamp->compact != OBJ_NO_ROLE && art != ART_S_CURSOR) stamp = &zoom_obj_stamps[stamp->compact];
#endif
#ifdef MINE_HOURS
    return add_stamp(x, y, art, role, attr, &zoom_obj_pieces[stamp->first], stamp->count, 16u, 16u);
#else
    return add_stamp(x, y, art, role, attr, stamp);
#endif
}

#ifdef MINE_HOURS
uint8_t zoom_sprite_add_wide(int16_t x, int16_t y, uint8_t art,
                             const ZoomObjPiece *pieces, uint8_t count, uint8_t attr,
                             uint8_t width, uint8_t height) MINE_BANKED
{
    x -= object_camera_x;
    y -= object_camera_y;
    if ((uint16_t)(x + width - 1) >= ZOOM_FIELD_WIDTH + width - 1 ||
        (uint16_t)(y + height - 1) >= ZOOM_FIELD_HEIGHT + height - 1 ||
        count > OBJ_STAMP_LIMIT) return 0u;
    return add_stamp(x, y, art, OBJ_NO_ROLE, attr, pieces, count, width - 8u, height - 8u);
}
#endif

uint8_t zoom_sprite_add(int16_t x, int16_t y, uint8_t art, uint8_t attr) MINE_BANKED
{
    if (art >= sizeof zoom_obj_roles) return 0u;
    return add_role(x, y, art, zoom_obj_roles[art], attr ^ zoom_obj_flip[art]);
}

uint8_t zoom_sprite_add_role(int16_t x, int16_t y, uint8_t art, uint8_t role,
                              uint8_t attr) MINE_BANKED
{
    if (role >= ZOOM_OBJ_ROLE_COUNT) return 0u;
    return add_role(x, y, art, role, attr);
}

void zoom_sprites_cache_roles(uint8_t *roles) MINE_BANKED
{
    object_tags = roles;
}

void zoom_sprites_cursor_done(void) MINE_BANKED
{
    /* Two cursor corners can share a line. Reserve their space across the
     * field so moving the cursor cannot displace a freight or threat cue. */
    object_cursor = mine_zoom_cache.object_budget.count;
    memset(mine_zoom_cache.object_budget.scanline, 2u,
           sizeof mine_zoom_cache.object_budget.scanline);
}

void zoom_sprites_reframe(const PanelBounds *panel, int16_t dx, int16_t dy) MINE_BANKED
{
    ZoomObject *sprites = mine_zoom_cache.object_stage;
    uint8_t i;
    object_panel = *panel;
    if (dx || dy) {
        for (i = 0u; i < object_cursor; ++i) {
            sprites[i].x += dx;
            sprites[i].y += dy;
        }
    }
    hal_hold_sprites();
    hal_sprites((const uint8_t *)sprites, previous_objects, previous_objects);
    memcpy(mine_zoom_oam_roles, object_tags, previous_objects);
    if (panel->height) {
        uint8_t left = panel->x * 8u, right = left + panel->width * 8u + 8u;
        uint8_t top = panel->y * 8u + 8u, bottom = top + panel->height * 8u + 8u;
        for (i = 0u; i < previous_objects; ++i, ++sprites) {
            if (sprites->x > left && sprites->x < right &&
                sprites->y > top && sprites->y < bottom) {
                hal_hide_sprite(i);
                mine_zoom_oam_roles[i] = OBJ_NO_ROLE;
            }
        }
    }
}

static void change_object_lines(const ZoomObject *ob, uint8_t delta)
{
    uint8_t end = ob->y - 8u;
    uint8_t y = ob->y <= 16u ? 0u : ob->y - 16u;
    uint8_t *line = &mine_zoom_cache.object_budget.scanline[y];
    uint8_t count = end - y;
    while (count--) *line++ += delta;
}

void zoom_sprites_resume(void) MINE_BANKED
{
    ZoomObjectBudget *budget = &mine_zoom_cache.object_budget;
    uint8_t i;
    clear_next_object_patterns();
    for (i = 0u; i < object_atmosphere; ++i) {
        mine_zoom_cache.object_patterns[mine_zoom_cache.object_stage[i].tile].marked_high |= object_mark;
    }
    for (; i < budget->count; ++i)
        change_object_lines(&mine_zoom_cache.object_stage[i], (uint8_t)-1);
    budget->count = object_atmosphere;
    hal_hold_sprites();
}

void zoom_sprites_detail(void) MINE_BANKED
{
    ZoomObjectBudget *budget = &mine_zoom_cache.object_budget;
#ifndef MINE_CAMPAIGN
    ZoomObject *sprites = mine_zoom_cache.object_stage;
    uint8_t *tags = object_tags ? object_tags : mine_zoom_oam_roles;
    uint8_t compacts = budget->count;
    uint8_t i;
    /* Keep full detail for sparse scenes. Compact art preserves every cue
     * when a busy view needs its sprite budget for more objects. */
    if (compacts - object_cursor > OBJ_DETAIL_CUES) {
        object_atmosphere = compacts;
        return;
    }
    /* All compact cues already have space. Each full stamp may use only the
     * remaining capacity and the scanlines of the compact cue it replaces. */
    for (i = object_cursor; i < compacts && budget->count < ZOOM_OAM_CAPACITY; ++i) {
        uint8_t role = object_roles[i];
        const ZoomObjRole *stamp = &zoom_obj_stamps[role];
        if (stamp->compact == OBJ_NO_ROLE) continue;
        ZoomObject *small = &sprites[i];
        const ZoomObjPiece *base = &zoom_obj_pieces[zoom_obj_stamps[stamp->compact].first];
        uint8_t attr = small->attr ^ ((base->packed >> 9u) & (BG_FLIP_X | BG_FLIP_Y));
        int16_t x = (int16_t)small->x - 8 - (attr & BG_FLIP_X ? 16 - base->x : base->x);
        int16_t y = (int16_t)small->y - 16 - (attr & BG_FLIP_Y ? 16 - base->y : base->y);
        uint8_t art = tags[i];
        uint8_t first = budget->count;
        change_object_lines(small, (uint8_t)-1);
        if (add_stamp(x, y, art, role, attr, stamp)) {
            *small = sprites[first];
            --budget->count;
            sprites[first] = sprites[budget->count];
        } else {
            change_object_lines(small, 1u);
        }
    }
#endif
    object_atmosphere = budget->count;
}

void zoom_sprites_present(void) MINE_BANKED
{
    uint8_t count = mine_zoom_cache.object_budget.count;
    hal_sprites((const uint8_t *)mine_zoom_cache.object_stage, count, previous_objects);
    if (previous_objects > count) {
        memset(&mine_zoom_oam_roles[count], OBJ_NO_ROLE, previous_objects - count);
    }
    previous_objects = count;
    object_plane ^= 1u;
}
