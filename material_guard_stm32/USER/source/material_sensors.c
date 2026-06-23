#include "material_sensors.h"
#include "systic.h"

/* 超声波水位检测模块引脚定义。Trig 负责发射触发脉冲，Echo 负责接收回波宽度。 */
#define US_TRIG_PORT      GPIOB
#define US_TRIG_PIN       GPIO_Pin_10
#define US_ECHO_PORT      GPIOA
#define US_ECHO_PIN       GPIO_Pin_7

/*
 * 水位换算参数。
 * 传感器到水面距离越小，表示水位越高；可根据收集盒实际高度调整。
 */
#define WATER_FULL_CM     5
#define WATER_EMPTY_CM    18
#define US_MAX_VALID_CM   80
#define US_WAIT_TIMEOUT_US 10000
#define US_ECHO_TIMEOUT_US (US_MAX_VALID_CM * 58 + 1000)
#define US_SAMPLE_COUNT   3
#define US_SAMPLE_GAP_MS  5
#define US_INVALID_HOLD   5

static u16 ultrasonic_read_once_cm(void);

/* 产生 HC-SR04 触发脉冲，触发宽度保持在 10us 以上。 */
static void ultrasonic_trigger(void)
{
    GPIO_ResetBits(US_TRIG_PORT, US_TRIG_PIN);
    systic_delay_us(2);
    GPIO_SetBits(US_TRIG_PORT, US_TRIG_PIN);
    systic_delay_us(12);
    GPIO_ResetBits(US_TRIG_PORT, US_TRIG_PIN);
}

/* 初始化超声波模块 IO。Echo 接收脚使用下拉，减少悬空误触发。 */
void material_sensors_init(void)
{
    GPIO_InitTypeDef gpio;

    RCC_AHB1PeriphClockCmd(RCC_AHB1Periph_GPIOA | RCC_AHB1Periph_GPIOB, ENABLE);

    gpio.GPIO_Mode = GPIO_Mode_OUT;
    gpio.GPIO_OType = GPIO_OType_PP;
    gpio.GPIO_PuPd = GPIO_PuPd_DOWN;
    gpio.GPIO_Speed = GPIO_Speed_50MHz;
    gpio.GPIO_Pin = US_TRIG_PIN;
    GPIO_Init(US_TRIG_PORT, &gpio);
    GPIO_ResetBits(US_TRIG_PORT, US_TRIG_PIN);

    gpio.GPIO_Mode = GPIO_Mode_IN;
    gpio.GPIO_PuPd = GPIO_PuPd_DOWN;
    gpio.GPIO_Pin = US_ECHO_PIN;
    GPIO_Init(US_ECHO_PORT, &gpio);
}

/*
 * 单次超声波测距。
 * 返回值单位为 cm；返回 0 表示超时、无回波或超过有效测距范围。
 */
static u16 ultrasonic_read_once_cm(void)
{
    u32 timeout = 0;
    u32 pulse_us = 0;
    u16 distance_cm = 0;

    ultrasonic_trigger();

    while (GPIO_ReadInputDataBit(US_ECHO_PORT, US_ECHO_PIN) == RESET)
    {
        if (++timeout > US_WAIT_TIMEOUT_US)
        {
            return 0;
        }
        systic_delay_us(1);
    }

    while (GPIO_ReadInputDataBit(US_ECHO_PORT, US_ECHO_PIN) == SET)
    {
        if (++pulse_us > US_ECHO_TIMEOUT_US)
        {
            return 0;
        }
        systic_delay_us(1);
    }

    distance_cm = (u16)(pulse_us / 58);
    if (distance_cm == 0 || distance_cm > US_MAX_VALID_CM)
    {
        return 0;
    }

    return distance_cm;
}

/* 快速测距：每轮 3 次取中位数，并短时间保留最后一次有效距离。 */
u16 ultrasonic_read_cm(void)
{
    static u16 last_valid_cm = 0;
    static u8 invalid_count = 0;
    u16 samples[US_SAMPLE_COUNT] = {0};
    u8 count = 0;
    u8 i;
    u8 j;
    u16 temp;
    u16 value;

    for (i = 0; i < US_SAMPLE_COUNT; i++)
    {
        value = ultrasonic_read_once_cm();
        if (value > 0)
        {
            samples[count++] = value;
        }
        if (i + 1 < US_SAMPLE_COUNT)
        {
            systic_delay_ms(US_SAMPLE_GAP_MS);
        }
    }

    if (count == 0)
    {
        if (last_valid_cm > 0 && invalid_count < US_INVALID_HOLD)
        {
            invalid_count++;
            return last_valid_cm;
        }
        last_valid_cm = 0;
        return 0;
    }

    for (i = 0; i < count; i++)
    {
        for (j = i + 1; j < count; j++)
        {
            if (samples[j] < samples[i])
            {
                temp = samples[i];
                samples[i] = samples[j];
                samples[j] = temp;
            }
        }
    }

    last_valid_cm = samples[count / 2];
    invalid_count = 0;
    return last_valid_cm;
}

/* 将超声波距离换算为水位百分比，结果限制在 0 到 100。 */
u8 water_level_from_distance(u16 distance_cm)
{
    if (distance_cm == 0)
    {
        return 0;
    }
    if (distance_cm <= WATER_FULL_CM)
    {
        return 100;
    }
    if (distance_cm >= WATER_EMPTY_CM)
    {
        return 0;
    }

    return (u8)((WATER_EMPTY_CM - distance_cm) * 100 / (WATER_EMPTY_CM - WATER_FULL_CM));
}
