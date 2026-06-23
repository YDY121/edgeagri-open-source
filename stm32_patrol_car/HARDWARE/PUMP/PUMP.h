#ifndef __PUMP_H
#define __PUMP_H

#include "stm32f10x.h"

void PUMP_Init(void);
void PUMP_On(void);
void PUMP_Off(void);
u8 PUMP_GetState(void);

#endif
