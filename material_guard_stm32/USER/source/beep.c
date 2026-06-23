#include"beep.h"
/*
函数功能：初始化蜂鸣器
返回值：无
参数：无
备注：PE0   高电平响
*/
void beep_init(void)
{
	GPIO_InitTypeDef GPIO_InitStruct;//初始化gpio结构体
	RCC_AHB1PeriphClockCmd(RCC_AHB1Periph_GPIOE, ENABLE);//GPIOE组时钟使能
	GPIO_InitStruct.GPIO_Mode = GPIO_Mode_OUT;//通用输出模式
	GPIO_InitStruct.GPIO_OType = GPIO_OType_PP;//推婉输出
	GPIO_InitStruct.GPIO_Pin = GPIO_Pin_0;//第0个管脚
	GPIO_InitStruct.GPIO_PuPd = GPIO_PuPd_NOPULL;//无上下拉
	GPIO_InitStruct.GPIO_Speed = GPIO_Speed_50MHz;//配置成50M
	GPIO_Init(GPIOE, &GPIO_InitStruct);//将声明好的结构体变量写入到寄存器
	
	GPIO_ResetBits(GPIOE, GPIO_Pin_0);//初始化不响
}
