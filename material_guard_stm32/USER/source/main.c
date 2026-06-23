#include "stm32f4xx.h"
#include "led.h"
#include "key.h"
#include "beep.h"
#include "usart.h"
#include "stdio.h"
#include "systic.h"
#include "tim6.h"
#include "pwm.h"
#include "adc.h"
#include "hc_sr.h"
#include "material_ui.h"
#include "material_sensors.h"

/*
 * 材料堆防雨防火独立控制程序。
 * 功能包括雨滴检测、舵机开盖、超声波水位检测、火焰报警和 TFT 状态显示。
 *
 * 硬件连接：
 *   雨滴传感器 AO  -> PA3 / ADC1_CH3
 *   火焰传感器 DO  -> PC1，低电平表示检测到火焰
 *   舵机信号线     -> PA6 / TIM13_C
 *   超声波 Trig    -> PB10
 *   超声波 Echo    -> PA7
 *   蜂鸣器         -> PE0，高电平响
 *   报警指示灯     -> PC4 / PC5，低电平亮
 */

/* TIM13 周期为 20ms 左右，CCR 用于调整舵机角度。184 约对应开盖 100 度，可按实物微调。 */
#define SERVO_OPEN_CCR          184
#define SERVO_CLOSE_CCR         195

/* 雨滴模拟量阈值。低于湿阈值判定有雨，高于干阈值判定恢复干燥，中间区间用于防抖。 */
#define RAIN_WET_THRESHOLD      2500
#define RAIN_DRY_THRESHOLD      3000
#define RAIN_HOLD_COUNT         3

static void servo_set(u16 ccr)
{
    TIM_SetCompare1(TIM13, ccr);
}

/* 火灾报警输出：蜂鸣器持续响，两个板载 LED 同步点亮。 */
static void alarm_on(void)
{
    BEEP = 1;
    LED1 = 0;
    LED2 = 0;
}

/* 恢复安全状态：关闭蜂鸣器与报警灯。 */
static void alarm_off(void)
{
    BEEP = 0;
    LED1 = 1;
    LED2 = 1;
}

int main(void)
{
    u32 rain_value = 0;
    u8 flame_alarm = 0;
    u8 rain_wet_count = 0;
    u8 collector_open = 0;
    u8 water_level = 0;
    u8 water_level_sim = 0;
    u8 rain_is_wet = 0;
    u8 water_alert = 0;
    u16 water_decay_count = 0;
    u16 water_distance_cm = 0;

    led_init();
    kay_init();
    beep_init();
    usart1_init(115200);
    adc1_ch3_init();
    HC_SR_init();
    material_sensors_init();
    material_ui_init();

    /* 上电后先将收集盒盖复位到关闭位置。 */
    tim13_ch1_pwm(200, SERVO_CLOSE_CCR);
    alarm_off();

    printf("Material guard start. Rain AO=PA3, Flame DO=PC1, Servo=PA6\r\n");

    while (1)
    {
        rain_value = get_adc1_ch3_average_value();
        flame_alarm = HC_SR_input();
        water_distance_cm = ultrasonic_read_cm();

        /* 雨滴 ADC 数值越低表示水滴越明显，连续多次满足阈值后才确认有雨。 */
        if (rain_value < RAIN_WET_THRESHOLD)
        {
            if (rain_wet_count < RAIN_HOLD_COUNT)
            {
                rain_wet_count++;
            }
        }
        else if (rain_value > RAIN_DRY_THRESHOLD)
        {
            rain_wet_count = 0;
        }

        rain_is_wet = (rain_wet_count >= RAIN_HOLD_COUNT) ? 1 : 0;
        water_alert = (water_distance_cm > 0 && water_distance_cm <= WATER_WARN_DISTANCE_CM) ? 1 : 0;

        /* 水位到达 5cm 预警线时优先关盖；否则有雨开盖，雨干立即关盖。 */
        if (water_alert)
        {
            collector_open = 0;
        }
        else if (rain_is_wet)
        {
            collector_open = 1;
        }
        else
        {
            collector_open = 0;
        }

        servo_set(collector_open ? SERVO_OPEN_CCR : SERVO_CLOSE_CCR);

        /*
         * 超声波读数有效时使用真实水位；无有效回波时使用模拟水位作为演示兜底，
         * 避免水面反射失败导致界面水位直接丢失。
         */
        if (collector_open && rain_is_wet)
        {
            if (water_level_sim < 100)
            {
                water_level_sim++;
            }
            water_decay_count = 0;
        }
        else if (water_level_sim > 0)
        {
            water_decay_count++;
            if (water_decay_count >= 20)
            {
                water_level_sim--;
                water_decay_count = 0;
            }
        }

        water_level = water_distance_cm > 0 ? water_level_from_distance(water_distance_cm) : water_level_sim;

        material_ui_update(rain_value, rain_is_wet, collector_open, flame_alarm,
                           water_alert, water_level, water_distance_cm);

        /* 火灾报警优先级最高；短延时循环，避免阻塞超声波实时刷新。 */
        if (flame_alarm)
        {
            alarm_on();
            tim6_delay_ms(60);
        }
        else
        {
            alarm_off();
            tim6_delay_ms(40);
        }

        printf("rain_adc=%lu, rain=%s, collector=%s, flame=%s, water=%u%%, dist=%ucm, water_alert=%s\r\n",
               rain_value,
               rain_is_wet ? "wet" : "dry",
               collector_open ? "open" : "closed",
               flame_alarm ? "alarm" : "safe",
               water_level,
               water_distance_cm,
               water_alert ? "on" : "off");
    }
}
