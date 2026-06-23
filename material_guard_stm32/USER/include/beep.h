#ifndef BEEP_H
#define BEEP_H
#include "stm32f4xx.h"
#include "io_bit.h"

#define BEEP PEout(0)

void beep_init(void);

#endif
