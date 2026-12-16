#include "type.h"
#include "menu/layout.h"

void menu_guide(void) MINE_BANKED
{
    headline(1,"Journal");
    if (MN.intended==OPENING_CORE) {
        gold(2,house.condition<NEWS_RECEIVED ? "Saving opens after setup" : "Fit the lift to save");
        if (!U.leaf) {
            option(4,PG_MANUAL,HI_NAVIGATION,"[i] Menu controls");
            option(5,PG_MANUAL,HI_INDEX,"[i] Definitions");
            option(6,OP_CODEX,0,"Illustrated Codex");
            option(7,PG_TUTOR,0,"Tutorials");
        } else {
            option(4,OP_SOUND,0,R.muted ? "Sound   Off" : "Sound   On");
            option(5,OP_TUTOR,0,R.tutor[0] ? "Tutorial   On" : "Tutorial   Off");
        }
        return;
    }
    row(2,"Deed   "); seed_text(2);
    if (campaign_slot()) { add(2,"   Saved   "); num(2,campaign_saved_turn()); }
    if (!U.leaf) {
        option(4,OP_SAVE,0,campaign_volatile() ? "Set a bookmark" : "Save to cartridge");
        option(5,PG_GOAL,0,"Campaign objective");
        option(6,PG_MANUAL,HI_NAVIGATION,"[i] Menu controls");
        option(7,PG_MANUAL,HI_INDEX,"[i] Definitions");
        option(8,OP_CODEX,0,"Illustrated Codex");
        option(9,PG_TUTOR,0,"Tutorials");
    } else {
        option(4,OP_SOUND,0,R.muted ? "Sound   Off" : "Sound   On");
        option(5,OP_TUTOR,0,R.tutor[0] ? "Tutorial   On" : "Tutorial   Off");
        if (campaign_slot()) option(6,PG_RESTORE,0,"Load saved shift");
        option(7,PG_RESTART,0,"Start another deed");
    }
}
