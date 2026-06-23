#ifndef MATERIAL_UI_H
#define MATERIAL_UI_H

#include "stm32f4xx.h"

/* 初始化 TFT 中文状态界面。 */
void material_ui_init(void);

/* 刷新火灾、雨水、盒盖、水位和距离状态。 */
void material_ui_update(u32 rain_adc, u8 rain_wet, u8 collector_open, u8 flame_alarm,
                        u8 water_alert, u8 water_level, u16 water_distance_cm);

#endif
