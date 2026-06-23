#include "hc_sr.h"
/*
 Out----PC1
 PC1 管脚低电平，则有火焰进入
 
*/
void HC_SR_init(void)
{
	//定义一个GPIO结构体指针
	GPIO_InitTypeDef  GPIO_InitStruct;
	//使能时钟
	RCC_AHB1PeriphClockCmd(RCC_AHB1Periph_GPIOC, ENABLE);//GPIOC组时钟使能
	
	//PC1
	GPIO_InitStruct.GPIO_Mode=GPIO_Mode_IN;//输入模式
	GPIO_InitStruct.GPIO_Pin=GPIO_Pin_1;
	GPIO_InitStruct.GPIO_PuPd=GPIO_PuPd_NOPULL;//无上下拉
	
	GPIO_Init(GPIOC, &GPIO_InitStruct);//初始化GPIO结构体
}

u8 HC_SR_input(void)
{
	if(GPIO_ReadInputDataBit(GPIOC, GPIO_Pin_1)==0)  //输入高电平
	{
		return 1;
	}	
	else   return 0;
}



