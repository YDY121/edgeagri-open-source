#ifndef SYSTICK_COMPAT_H
#define SYSTICK_COMPAT_H

#include "systic.h"

#define delay_ms(ms)  systic_delay_ms(ms)
#define delay_us(us)  systic_delay_us(us)

#endif
