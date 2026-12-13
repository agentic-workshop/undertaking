/* Use the cartridge codec unchanged. The bridge supplies the existing pair of
 * SRAM slots to host storage. Campaign restore validates and reads the file. */
#include <stdio.h>
#include "journal.c"

int chapel_load_slots(const char *path)
{
    FILE *save=fopen(path,"rb");
    if (!save) return 0;
    int valid=fread(storage,1,sizeof storage,save)==sizeof storage && fgetc(save)==EOF;
    return fclose(save)==0 && valid;
}
