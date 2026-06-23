#ifndef SYSTIC_H
#define SYSTIC_H
#include "stm32f4xx.h"
#include "core_cm4.h"

void systic_delay_us(u32 arr);
void systic_delay_ms(u32 arr);

#endif
