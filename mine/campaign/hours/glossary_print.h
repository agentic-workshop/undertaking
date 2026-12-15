#ifndef HOURS_GLOSSARY_PRINT_H
#define HOURS_GLOSSARY_PRINT_H

/* Entries carry explicit line breaks, checked against native advances.
 * Read the ROM text in its own bank and copy only finished rows out. */
typedef struct {
    const char *title;
    const char *body;
} CodexArticle;

static void codex_body(const char *s)
{
    for (uint8_t y=4; *s && y<17u; ++y) {
        uint8_t n=0;
        while (*s && *s!='\n' && n<39u) U.line[y][n++]=*s++;
        U.line[y][n]=0;
        if (*s=='\n') ++s;
        else if (*s) { U.invalid=y+1u; return; }
    }
    if (*s) U.invalid=17;
}

static void codex_article(const CodexArticle *article,uint8_t label)
{
    if (label) add(label,article->title);
    else {
        headline(1,article->title);
        codex_body(article->body);
    }
}

void hours_codex_estate(uint8_t topic,uint8_t label) MINE_BANKED;
void hours_codex_study(uint8_t topic,uint8_t label) MINE_BANKED;

#endif
