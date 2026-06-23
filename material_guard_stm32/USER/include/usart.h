#ifndef USART_H
#define USART_H
#include "stm32f4xx.h"

extern u8 buff[100];
extern u8 flag;


u8 usart1_recv_byte(void);
void usart1_send_byte(u8 data);
void usart1_init(u32 bps);
void usart1_recv_string(u8 *data);
void usart1_send_string(u8 *data);

#endif
