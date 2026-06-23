#include "PUMP.h"

#define PUMP_GPIO_PORT GPIOB
#define PUMP_GPIO_PIN  GPIO_Pin_12

static u8 PumpState = 0;

void PUMP_Init(void)
{
	GPIO_InitTypeDef GPIO_InitStructure;
	
	RCC_APB2PeriphClockCmd(RCC_APB2Periph_GPIOB, ENABLE);
	
	GPIO_InitStructure.GPIO_Mode = GPIO_Mode_Out_PP;
	GPIO_InitStructure.GPIO_Pin = PUMP_GPIO_PIN;
	GPIO_InitStructure.GPIO_Speed = GPIO_Speed_50MHz;
	GPIO_Init(PUMP_GPIO_PORT, &GPIO_InitStructure);
	
	PUMP_Off();
}


void PUMP_On(void)
{
	GPIO_ResetBits(PUMP_GPIO_PORT, PUMP_GPIO_PIN);  // Low level turns the relay on.
	PumpState = 1;
}

void PUMP_Off(void)
{
	GPIO_SetBits(PUMP_GPIO_PORT, PUMP_GPIO_PIN);    // High level turns the relay off.
	PumpState = 0;
}

u8 PUMP_GetState(void)
{
	return PumpState;
}
