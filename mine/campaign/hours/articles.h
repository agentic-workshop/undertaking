#ifndef HOURS_ARTICLES_H
#define HOURS_ARTICLES_H

#include "campaign.h"

enum { HOURS_ARTICLE_ORDER=0x40, HOURS_ARTICLE_COUNT=4 };

void hours_page_articles(void) MINE_BANKED;
void hours_article_caption(uint8_t y) MINE_BANKED;
uint8_t hours_article_review(uint8_t arg) MINE_BANKED;
void hours_article_receipt(uint8_t arg) MINE_BANKED;
uint8_t hours_article_order(uint8_t arg) MINE_BANKED;
uint8_t hours_active_article(uint8_t filed) MINE_BANKED;
int8_t hours_article_terms(uint8_t article,uint8_t hazard) MINE_BANKED;

#endif
