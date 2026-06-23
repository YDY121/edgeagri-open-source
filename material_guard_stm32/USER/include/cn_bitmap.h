#ifndef CN_BITMAP_H
#define CN_BITMAP_H

#include "stm32f4xx.h"

/* TFT 中文界面使用的固定点阵标签。 */
typedef enum
{
    CN_TITLE,
    CN_SUBTITLE,
    CN_FIRE,
    CN_SAFE,
    CN_ALARM,
    CN_RAIN,
    CN_DRY,
    CN_RAINING,
    CN_LID,
    CN_OPEN,
    CN_CLOSED,
    CN_WATER,
    CN_DISTANCE,
    CN_FIRE_WARN,
    CN_RAIN_COLLECT,
    CN_TEXT_COUNT
} CnTextId;

/* 在指定坐标绘制中文点阵标签。 */
void cn_draw(CnTextId id, u16 x, u16 y, u16 color, u16 backcolor);

/* 查询点阵标签尺寸，用于后续扩展居中或布局计算。 */
u16 cn_width(CnTextId id);
u16 cn_height(CnTextId id);

#endif
