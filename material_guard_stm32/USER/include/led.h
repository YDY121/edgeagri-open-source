#ifndef LED_H
#define LED_H
#include "stm32f4xx.h"
#include "io_bit.h"    //位带操作头文件

#define ALL 0
#define LED1 PCout(4)
#define LED2 PCout(5)
#define LED3 PAout(6)
#define LED4 PAout(7)
#define RIGHT 1
#define LEFT 0

void led_init(void);
void led_on(u8 n);
void led_off(u8 n);
void delay(u32 n);
void led_loop(u8 derect);

#endif
