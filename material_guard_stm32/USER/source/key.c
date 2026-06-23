#include "key.h"
#include "led.h"
/*
函数功能：初始化按键
返回值：无
参数：无
备注：PA0-KEY1   PE2-KAY2   PE3-KEY3  PE4-KEY4
*/
void kay_init(void)
{
	//定义一个GPIO结构体指针
	GPIO_InitTypeDef  GPIO_InitStruct;
	//使能时钟
	RCC_AHB1PeriphClockCmd(RCC_AHB1Periph_GPIOA, ENABLE);//GPIOA组时钟使能
	RCC_AHB1PeriphClockCmd(RCC_AHB1Periph_GPIOE, ENABLE);//GPIOE组时钟使能
	//PA0
	GPIO_InitStruct.GPIO_Mode=GPIO_Mode_IN;//输入模式
	GPIO_InitStruct.GPIO_Pin=GPIO_Pin_0;
	GPIO_InitStruct.GPIO_PuPd=GPIO_PuPd_NOPULL;//无上下拉
	
	GPIO_Init(GPIOA, &GPIO_InitStruct);//初始化GPIO结构体
	//PE2 PE3 PE4
	GPIO_InitStruct.GPIO_Mode=GPIO_Mode_IN;//输入模式
	GPIO_InitStruct.GPIO_Pin=GPIO_Pin_2 | GPIO_Pin_3 | GPIO_Pin_4;
	GPIO_InitStruct.GPIO_PuPd=GPIO_PuPd_NOPULL;//无上下拉
	
	GPIO_Init(GPIOE, &GPIO_InitStruct);//初始化GPIO结构体
	
}
/*
函数功能：按键扫描
返回值：u8 
参数：无
*/
u8 key_scan(void)
{
	static u8 flag=1;//标志位
	if((KEY1 || !KEY2 || !KEY3 || !KEY4) && flag)
	{
		delay(100000);
		if(KEY1)
		{
			flag=0;
			return 1;
		}
		else if(!KEY2)
		{
			flag=0;
			return 2;
		}
		else if(!KEY3)
		{
			flag=0;
			return 3;
		}
		else if(!KEY4)
		{
			flag=0;
			return 4;
		}
	}
	else if(!KEY1 && KEY2 && KEY3 && KEY4)//没有按键按下
	{
		flag=1;
	}
	return 0;
}
