#ifndef MATERIAL_SENSORS_H
#define MATERIAL_SENSORS_H

#include "stm32f4xx.h"

/* 初始化材料堆扩展传感器 IO。 */
void material_sensors_init(void);

/* 水面距离超声波模块小于等于 5cm 时，判定水位到达预警线并关闭盒盖。 */
#define WATER_WARN_DISTANCE_CM  5

/* 读取超声波测距值，单位 cm；返回 0 表示本次测距无效。 */
u16 ultrasonic_read_cm(void);

/* 将超声波距离换算为水位百分比。 */
u8 water_level_from_distance(u16 distance_cm);

#endif
