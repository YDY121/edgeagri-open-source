#include "systic.h"
/*
函数功能：滴答定时器的us延迟
参数：u32 arr
返回值：无
*/
void systic_delay_us(u32 arr)
{
	
	SysTick_CLKSourceConfig(SysTick_CLKSource_HCLK_Div8);//使用外部时钟21m
	
	SysTick->LOAD = arr*21;//设置重装载值
	SysTick->VAL = 0;
	SysTick->CTRL |= SysTick_CTRL_ENABLE_Msk;//开启定时器
	while(!(SysTick->CTRL & (1<<16)));//清标志位了

}
/*
函数功能：滴答定时器的ms延迟
参数：u32 arr
返回值：无
*/
void systic_delay_ms(u32 arr)
{
	
	SysTick_CLKSourceConfig(SysTick_CLKSource_HCLK_Div8);//使用外部时钟21m
	
	SysTick->LOAD = arr*21*1000;//设置重装载值
	SysTick->VAL = 0;
	SysTick->CTRL |= SysTick_CTRL_ENABLE_Msk;//开启定时器
	while(!(SysTick->CTRL & (1<<16)));//清标志位了

}
