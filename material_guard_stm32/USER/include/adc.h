#ifndef ADC_H
#define ADC_H
#include "stm32f4xx.h"

u32 get_adc1_ch3_average_value(void);
u32 get_adc1_ch3_value(void);
void adc1_ch3_init(void);

#endif
