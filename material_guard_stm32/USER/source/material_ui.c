#include "material_ui.h"
#include "lcd.h"
#include "cn_bitmap.h"
#include "stdio.h"
#include "string.h"

#define UI_BG          RGB(2, 8, 18)
#define UI_PANEL_2     RGB(4, 18, 32)
#define UI_PANEL_3     RGB(2, 13, 24)
#define UI_CYAN        RGB(0, 210, 255)
#define UI_CYAN_DARK   RGB(0, 80, 108)
#define UI_BLUE        RGB(18, 110, 255)
#define UI_GREEN       RGB(0, 220, 120)
#define UI_ORANGE      RGB(255, 145, 36)
#define UI_RED         RGB(255, 48, 48)
#define UI_MAGENTA     RGB(190, 58, 255)
#define UI_TEXT        RGB(218, 246, 255)
#define UI_MUTED       RGB(100, 150, 168)
#define UI_GRID        RGB(5, 38, 55)

/* 显示 ASCII 字符，用于 ADC、距离和百分比等动态数据。 */
static void ui_text(u16 x, u16 y, const char *text, u16 color, u16 back)
{
    LCD_Show_String(x, y, 230, 18, color, back, (u8 *)text);
}

/* 显示固定中文点阵，避免依赖外部中文字库。 */
static void ui_cn(CnTextId id, u16 x, u16 y, u16 color, u16 back)
{
    cn_draw(id, x, y, color, back);
}

/* 绘制低亮度网格背景，增强科幻监控屏质感。 */
static void ui_grid(void)
{
    u16 x;
    u16 y;

    for (x = 0; x < 240; x += 24)
    {
        lcd_draw_vertical_line(x, 48, 252, UI_GRID);
    }
    for (y = 52; y < 304; y += 20)
    {
        lcd_draw_level_line(0, y, 239, UI_GRID);
    }
}

static void ui_corner(u16 x, u16 y, u16 w, u16 h, u16 color)
{
    lcd_draw_level_line(x, y, 16, color);
    lcd_draw_vertical_line(x, y, 16, color);
    lcd_draw_level_line(x + w - 16, y, 16, color);
    lcd_draw_vertical_line(x + w, y, 16, color);
    lcd_draw_level_line(x, y + h, 16, color);
    lcd_draw_vertical_line(x, y + h - 16, 16, color);
    lcd_draw_level_line(x + w - 16, y + h, 16, color);
    lcd_draw_vertical_line(x + w, y + h - 16, 16, color);
}

/* 绘制状态面板边框和基础背景。 */
static void ui_panel(u16 x, u16 y, u16 w, u16 h, u16 color)
{
    u16 gy;

    lcd_fill(x, y, x + w, y + h, UI_PANEL_3);
    lcd_fill(x + 2, y + 2, x + w - 2, y + h - 2, UI_PANEL_2);
    LCD_Draw_Rectangle(x, y, x + w, y + h, color);
    LCD_Draw_Rectangle(x + 3, y + 3, x + w - 3, y + h - 3, UI_CYAN_DARK);
    ui_corner(x, y, w, h, color);
    lcd_draw_level_line(x + 24, y + 8, w - 48, RGB(15, 62, 82));

    for (gy = y + 18; gy < y + h - 8; gy += 16)
    {
        lcd_draw_level_line(x + 8, gy, w - 16, RGB(6, 30, 46));
    }
}

/* 绘制水位进度条，percent 超过 100 时自动限幅。 */
static void ui_bar(u16 x, u16 y, u16 w, u16 h, u8 percent, u16 color)
{
    u16 fill_w;
    u16 tick;

    if (percent > 100)
    {
        percent = 100;
    }

    fill_w = (u16)((u32)(w - 4) * percent / 100);
    lcd_fill(x, y, x + w, y + h, UI_PANEL_3);
    LCD_Draw_Rectangle(x, y, x + w, y + h, UI_MUTED);
    lcd_draw_level_line(x + 2, y + 2, w - 4, UI_CYAN_DARK);

    for (tick = 1; tick < 5; tick++)
    {
        lcd_draw_vertical_line(x + (u16)((u32)w * tick / 5), y + 3, h - 6, RGB(12, 55, 72));
    }

    if (fill_w > 0)
    {
        lcd_fill(x + 2, y + 2, x + 2 + fill_w, y + h - 2, color);
        lcd_draw_level_line(x + 3, y + 4, fill_w > 4 ? fill_w - 2 : fill_w, RGB(190, 255, 255));
    }
}

static void ui_vertical_tank(u16 x, u16 y, u16 w, u16 h, u8 percent, u16 color)
{
    u16 fill_h;
    u16 top;
    u16 tick;

    if (percent > 100)
    {
        percent = 100;
    }

    fill_h = (u16)((u32)(h - 4) * percent / 100);
    top = y + h - 2 - fill_h;

    lcd_fill(x, y, x + w, y + h, UI_PANEL_3);
    LCD_Draw_Rectangle(x, y, x + w, y + h, UI_MUTED);
    LCD_Draw_Rectangle(x + 3, y + 3, x + w - 3, y + h - 3, UI_CYAN_DARK);

    for (tick = 1; tick < 4; tick++)
    {
        lcd_draw_level_line(x + w + 2, y + (u16)((u32)h * tick / 4), 8, UI_MUTED);
    }

    if (fill_h > 0)
    {
        lcd_fill(x + 2, top, x + w - 2, y + h - 2, color);
        lcd_draw_level_line(x + 4, top + 2, w - 8, RGB(220, 255, 255));
    }
}

static void ui_status_chip(u16 x, u16 y, u16 w, u16 h, const char *text, u16 color)
{
    u16 text_w = (u16)strlen(text) * 8;
    u16 text_x = x + 4;

    if (text_w < w)
    {
        text_x = x + (w - text_w) / 2;
    }

    lcd_fill(x, y, x + w, y + h, color);
    LCD_Draw_Rectangle(x, y, x + w, y + h, RGB(210, 250, 255));
    LCD_Show_String(text_x, y + 6, w - 8, 16, BLACK, color, (u8 *)text);
}

/* 初始化 TFT 布局，只绘制固定标题和面板框架。 */
void material_ui_init(void)
{
    lcd_init();
    LCD_Display_Dir(0);
    lcd_clear(UI_BG);
    ui_grid();

    lcd_fill(0, 0, 239, 46, RGB(0, 18, 34));
    lcd_fill(0, 40, 239, 46, RGB(0, 42, 58));
    lcd_draw_level_line(0, 47, 239, UI_CYAN);
    lcd_draw_level_line(0, 49, 239, UI_BLUE);
    lcd_draw_vertical_line(232, 7, 28, UI_MAGENTA);
    lcd_draw_vertical_line(235, 7, 28, UI_CYAN);
    ui_cn(CN_TITLE, 10, 5, UI_CYAN, RGB(0, 18, 34));
    ui_cn(CN_SUBTITLE, 10, 24, UI_TEXT, RGB(0, 18, 34));
    LCD_Show_String(176, 9, 50, 16, UI_MUTED, RGB(0, 18, 34), (u8 *)"CORE");
    LCD_Show_String(176, 25, 50, 16, UI_CYAN, RGB(0, 18, 34), (u8 *)"ONLINE");

    ui_panel(8, 54, 224, 42, UI_CYAN);
    ui_panel(8, 104, 224, 42, UI_BLUE);
    ui_panel(8, 154, 224, 132, UI_GREEN);

    lcd_draw_level_line(12, 300, 216, UI_CYAN_DARK);
    LCD_Show_String(68, 306, 112, 12, UI_MUTED, UI_BG, (u8 *)"MATERIAL GUARD");
}

/*
 * 根据当前采集状态刷新界面。
 * 为减少闪烁，仅擦除并重绘动态区域；标题和面板框架只在初始化阶段绘制。
 */
void material_ui_update(u32 rain_adc, u8 rain_wet, u8 collector_open, u8 flame_alarm,
                        u8 water_alert, u8 water_level, u16 water_distance_cm)
{
    char line[32];
    u16 fire_color = flame_alarm ? UI_RED : UI_GREEN;
    u16 rain_color = rain_wet ? UI_BLUE : UI_GREEN;
    u16 lid_color = water_alert ? UI_ORANGE : (collector_open ? UI_CYAN : UI_MUTED);
    u16 water_color = water_alert ? UI_ORANGE : (water_level > 80 ? UI_ORANGE : UI_CYAN);

    /* 火灾预警状态：绿色表示安全，红色表示报警。 */
    lcd_fill(18, 62, 222, 86, UI_PANEL_2);
    ui_cn(CN_FIRE_WARN, 18, 66, UI_TEXT, UI_PANEL_2);
    ui_status_chip(100, 62, 62, 24, flame_alarm ? "ALARM" : "SAFE", fire_color);
    LCD_Draw_Rectangle(180, 60, 214, 88, fire_color);
    lcd_fill(184, 64, 210, 84, flame_alarm ? UI_RED : UI_GREEN);
    lcd_draw_vertical_line(190, 64, 20, RGB(255, 255, 255));
    lcd_draw_vertical_line(198, 64, 20, RGB(255, 255, 255));
    lcd_draw_vertical_line(206, 64, 20, RGB(255, 255, 255));

    /* 雨水收集状态：同步显示雨滴 ADC 原始值，便于现场调阈值。 */
    lcd_fill(18, 112, 222, 136, UI_PANEL_2);
    ui_cn(CN_RAIN_COLLECT, 18, 116, UI_TEXT, UI_PANEL_2);
    ui_status_chip(100, 112, 62, 24, rain_wet ? "RAIN" : "DRY", rain_color);
    sprintf(line, "%lu", rain_adc);
    LCD_Show_String(172, 112, 48, 12, UI_MUTED, UI_PANEL_2, (u8 *)"ADC");
    ui_text(172, 124, line, UI_TEXT, UI_PANEL_2);

    /* 盒盖状态：由雨水检测结果决定，反映舵机当前目标位置。 */
    lcd_fill(18, 162, 222, 268, UI_PANEL_2);
    ui_cn(CN_LID, 18, 164, UI_MUTED, UI_PANEL_2);
    ui_status_chip(64, 162, 68, 24, collector_open ? "OPEN" : "CLOSE", lid_color);
    ui_status_chip(142, 162, 70, 24, water_alert ? "LOCK" : "AUTO", water_alert ? UI_ORANGE : UI_CYAN);

    /* 水位状态：百分比来自超声波换算，无有效回波时由主程序提供模拟兜底值。 */
    ui_cn(CN_WATER, 18, 196, water_alert ? UI_ORANGE : UI_TEXT, UI_PANEL_2);
    sprintf(line, "%3u%%", water_level);
    ui_text(58, 197, line, water_alert ? UI_ORANGE : UI_TEXT, UI_PANEL_2);
    ui_bar(104, 198, 68, 16, water_level, water_color);
    ui_vertical_tank(186, 192, 22, 58, water_level, water_color);

    ui_cn(CN_DISTANCE, 18, 222, UI_MUTED, UI_PANEL_2);
    sprintf(line, "%3ucm", water_distance_cm);
    ui_text(58, 223, line, water_alert ? UI_ORANGE : UI_MUTED, UI_PANEL_2);
    LCD_Show_String(104, 224, 70, 16, UI_MUTED, UI_PANEL_2, (u8 *)"LIMIT 5cm");

    lcd_fill(18, 248, 176, 268, water_alert ? RGB(58, 28, 0) : RGB(0, 24, 34));
    LCD_Draw_Rectangle(18, 248, 176, 268, water_alert ? UI_ORANGE : UI_CYAN_DARK);
    LCD_Show_String(24, 253, 146, 14, water_alert ? UI_ORANGE : UI_CYAN,
                    water_alert ? RGB(58, 28, 0) : RGB(0, 24, 34),
                    (u8 *)(water_alert ? "WATER ALERT CLOSE" : "WATER LEVEL NORMAL"));

    lcd_draw_level_line(12, 300, 216, flame_alarm ? UI_RED : (water_alert ? UI_ORANGE : UI_CYAN));
}
