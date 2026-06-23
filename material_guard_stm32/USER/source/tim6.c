#include "tim6.h"
/*
函数功能：定时器的微妙延迟
返回值：无
参数：u32 n
*/
void tim6_delay_us(u32 n)
{
	TIM_TimeBaseInitTypeDef TIM_TimeBaseInitStruct;//声明基本定时器的结构体变量
	
	RCC_APB1PeriphClockCmd(RCC_APB1Periph_TIM6, ENABLE);//开启定时器6时钟
	TIM_TimeBaseInitStruct.TIM_Period=n;//设置重装载值
	TIM_TimeBaseInitStruct.TIM_Prescaler=84-1;//设置分频系数
	TIM_TimeBaseInit(TIM6, &TIM_TimeBaseInitStruct);//初始化定时器6
	
	TIM_Cmd(TIM6,ENABLE);//使能定时器
	
	TIM_ClearFlag(TIM6,TIM_FLAG_Update);//清除上溢标志位
	TIM_ITConfig(TIM6, TIM_IT_Update,ENABLE);//开启中断标志位
	
	while(TIM_GetITStatus(TIM6,TIM_FLAG_Update)==RESET)
	{
		//等待时间到
	}
	TIM_ClearFlag(TIM6,TIM_FLAG_Update);//清除上溢标志位
	TIM_Cmd(TIM6,DISABLE);//失能定时器
}
/*
函数功能：定时器的毫妙延迟
返回值：无
参数：u32 n
*/
void tim6_delay_ms(u32 n)
{
	TIM_TimeBaseInitTypeDef TIM_TimeBaseInitStruct;//声明基本定时器的结构体变量
	
	RCC_APB1PeriphClockCmd(RCC_APB1Periph_TIM6, ENABLE);//开启定时器6时钟
	TIM_TimeBaseInitStruct.TIM_Period=n*10;//设置重装载值
	TIM_TimeBaseInitStruct.TIM_Prescaler=8400-1;//设置分频系数
	TIM_TimeBaseInit(TIM6, &TIM_TimeBaseInitStruct);//初始化定时器6
	
	TIM_Cmd(TIM6,ENABLE);//使能定时器
	
	TIM_ClearFlag(TIM6,TIM_FLAG_Update);//清除上溢标志位
	TIM_ITConfig(TIM6, TIM_IT_Update,ENABLE);//开启中断标志位
	
	while(TIM_GetITStatus(TIM6,TIM_FLAG_Update)==RESET)
	{
		//等待时间到
	}
	TIM_ClearFlag(TIM6,TIM_FLAG_Update);//清除上溢标志位
	TIM_Cmd(TIM6,DISABLE);//失能定时器
}
