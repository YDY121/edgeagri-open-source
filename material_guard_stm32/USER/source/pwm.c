#include "pwm.h"
/*******************************************************************************************************
**** 程序名称：   TIM13_CH1_Init
**** 设计者:      Zhangxx     日期：2018年9月02日
**** 修改者:      Zhangxx     日期：2018年9月02日
**** 功  能：	    PWM初始化
**** 版本信息:    V0.1
**** 说  明：    
****编程思路：    psc是预分频值（1~65536）， arr是重装载值（0~65535）
                  PWM模式选择模式1：在递增计数模式下，只要 TIMx_CNT<TIMx_CCR1，通道 1 便为有效状态，否则为无效状态。
									输出极性选择有效电平为低电平则，低电平的占空比为  ccr1/arr ;PA6驱动舵机，低电平有效
****信盈达官网：  www.edu118.com   成才热线：18948782707
********************************************************************************************************/
void tim13_ch1_pwm(u32 arr,u32 ccr)
{
	GPIO_InitTypeDef GPIO_InitStruct;//声明GPIO结构体变量
	TIM_TimeBaseInitTypeDef TIM_TimeBaseInitStruct;//声明基本定时器结构体
	TIM_OCInitTypeDef TIM_OCInitStruct;//声明输出结构体
	
	RCC_AHB1PeriphClockCmd(RCC_AHB1Periph_GPIOA, ENABLE);//开启GPIO使能
	RCC_APB1PeriphClockCmd(RCC_APB1Periph_TIM13, ENABLE);//开启定时器时钟
	GPIO_PinAFConfig(GPIOA, GPIO_PinSource6,GPIO_AF_TIM13);//复用为TIM6
	//GPIO配置
	GPIO_InitStruct.GPIO_Mode=GPIO_Mode_AF;//复用功能
	GPIO_InitStruct.GPIO_Pin=GPIO_Pin_6;
	
	GPIO_Init(GPIOA, &GPIO_InitStruct);//初始化结构体
	
	//基本定时器配置
	TIM_TimeBaseInitStruct.TIM_CounterMode=TIM_CounterMode_Up;//向上模式计数
	TIM_TimeBaseInitStruct.TIM_Period=arr-1;//设置重装载值
	TIM_TimeBaseInitStruct.TIM_Prescaler=8400-1;//设置8400分频
	TIM_SetCounter(TIM13, 0);
	TIM_TimeBaseInit(TIM13, &TIM_TimeBaseInitStruct);//初始化基本定时器结构体
	TIM_UpdateRequestConfig(TIM13, TIM_UpdateSource_Global);
	
	//输出模式
	TIM_OCInitStruct.TIM_OCMode=TIM_OCMode_PWM1;//PWM模式
	TIM_OCInitStruct.TIM_OutputState=TIM_OutputState_Enable;//输出模式使能
	TIM_OCInitStruct.TIM_OCPolarity=TIM_OCPolarity_Low;//输出低电平有效
	
	//TIM_SetCompare1(TIM13, ccr);//比较寄存器的值，占空比
	TIM_OC1Init(TIM13, &TIM_OCInitStruct);//通道1使能
	TIM_OC1PreloadConfig(TIM13, TIM_OCPreload_Enable); //使能预装载寄存器
	TIM_ARRPreloadConfig(TIM13,ENABLE);//ARPE 使能
	TIM_Cmd(TIM13,ENABLE);//使能定时器
	
	TIM_SetCompare1(TIM13, ccr);//比较寄存器的值，占空比
	
}