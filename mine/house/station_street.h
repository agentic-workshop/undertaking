/* Only the opening street uses these ten slots. The Hours edition
 * draws in the instrument bank to leave room for its wider ledger. */
static void street_object(uint8_t i, uint8_t x, uint8_t y, uint8_t tile, uint8_t style)
{
    if (house.ward & 1u) {
        x = 152u - x;
        style ^= 0x20u;
    }
    hal_sprite(i,8u+x,16u+y,tile,style);
}

#ifdef MINE_HOURS
void station_street(void) MINE_BANKED
#else
static void station_street(void)
#endif
{
    /* Descent along the steps, a pause on the platform, then back up.
     * Touch down one stair at a time, with one pixel of heel lift. */
    uint8_t half = house_video.frame & 127u;
    uint8_t stride = half < 96u ? half : 96u;
    uint8_t facing = (house_video.frame & 128u) ? 0x21u : 1u;
    uint8_t step = (house_video.frame & 128u) ? 12u - (stride >> 3) : stride >> 3;
    uint8_t x = 74u + (step >> 1);
    uint8_t y = 44u + step*3u;
    uint8_t foot = 3u;
    if (stride & 4u) {
        --y;
        foot += (step & 1u) + 1u;
    }
    street_object(4,x,y,2u,facing);
    street_object(5,x,y+8u,foot,facing);
    for (uint8_t i=0;i<3u;++i) {
        uint8_t p = (house_video.frame + i*43u) & 127u;
        street_object(6u+i,144u-p,90u-i*19u-((p>>3)&3u),6u+((p>>4)%3u),2u);
    }
    if (!(house.ward & 2u)) {
        static const uint8_t sag[] = {0,2,3,4,5,5,5,5,4,3,2,1,0};
        uint8_t u = half < 96u ? half >> 3 : 12u;
        if (house_video.frame & 128u) u=12u-u;
        street_object(9,63u+u*2u,16u+sag[u],9u,1u);
    }
}
