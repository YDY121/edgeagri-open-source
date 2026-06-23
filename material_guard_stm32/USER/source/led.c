#include "led.h"
/*
函数功能：初始化led
返回值：无
参数：无
备注：PC4-LED1  PC5-LED2   PA6-LED3  PA7-LED4
*/
void led_init(void)
{
	//定义GPIO结构体
	GPIO_InitTypeDef  InitTypeDef_GPIO;//声明GPIO结构体变量
	
	RCC_AHB1PeriphClockCmd(RCC_AHB1Periph_GPIOC, ENABLE);//GPIOC组时钟使能
	RCC_AHB1PeriphClockCmd(RCC_AHB1Periph_GPIOA, ENABLE);//GPIOA组时钟使能
	//PC4   PC5
	InitTypeDef_GPIO.GPIO_Mode = GPIO_Mode_OUT;//通用输出模式
	InitTypeDef_GPIO.GPIO_OType = GPIO_OType_PP;//推婉输出
	InitTypeDef_GPIO.GPIO_Pin = GPIO_Pin_4 | GPIO_Pin_5;//第4.5个管脚
	InitTypeDef_GPIO.GPIO_PuPd = GPIO_PuPd_NOPULL;//无上下拉
	InitTypeDef_GPIO.GPIO_Speed = GPIO_Speed_50MHz;//配置成50M
	GPIO_Init(GPIOC, &InitTypeDef_GPIO);//将声明好的结构体变量写入到寄存器
	
	GPIO_SetBits(GPIOC, GPIO_Pin_4 | GPIO_Pin_5);//初始化将LED灭灯
	//PA6   PA7
	InitTypeDef_GPIO.GPIO_Mode = GPIO_Mode_OUT;//通用输出模式
	InitTypeDef_GPIO.GPIO_OType = GPIO_OType_PP;//推婉输出
	InitTypeDef_GPIO.GPIO_Pin = GPIO_Pin_6 | GPIO_Pin_7;//第6,7个管脚
	InitTypeDef_GPIO.GPIO_PuPd = GPIO_PuPd_NOPULL;//无上下拉
	InitTypeDef_GPIO.GPIO_Speed = GPIO_Speed_50MHz;//配置成50M
	GPIO_Init(GPIOA, &InitTypeDef_GPIO);//将声明好的结构体变量写入到寄存器
	
	GPIO_SetBits(GPIOA, GPIO_Pin_6 | GPIO_Pin_7);//初始化将LED灭灯
	
	
}
/*
函数功能：点亮led
参数：u8 n---哪个灯
返回值：无
*/
void led_on(u8 n)
{
	switch(n)
	{
		case 1:GPIO_ResetBits(GPIOC, GPIO_Pin_4);break;
		case 2:GPIO_ResetBits(GPIOC, GPIO_Pin_5);break;
		case 3:GPIO_ResetBits(GPIOA, GPIO_Pin_6);break;
		case 4:GPIO_ResetBits(GPIOA, GPIO_Pin_7);break;
		case ALL:GPIO_ResetBits(GPIOC, GPIO_Pin_4);
				GPIO_ResetBits(GPIOC, GPIO_Pin_5);
				GPIO_ResetBits(GPIOA, GPIO_Pin_6);
				GPIO_ResetBits(GPIOA, GPIO_Pin_7);break;
	}
}
/*
函数功能：灭哪个led
参数：u8 n---哪个灯
返回值：无
*/
void led_off(u8 n)
{
	switch(n)
	{
		case 1:GPIO_SetBits(GPIOC, GPIO_Pin_4);break;
		case 2:GPIO_SetBits(GPIOC, GPIO_Pin_5);break;
		case 3:GPIO_SetBits(GPIOA, GPIO_Pin_6);break;
		case 4:GPIO_SetBits(GPIOA, GPIO_Pin_7);break;
		case ALL:GPIO_SetBits(GPIOC, GPIO_Pin_4);
				GPIO_SetBits(GPIOC, GPIO_Pin_5);
				GPIO_SetBits(GPIOA, GPIO_Pin_6);
				GPIO_SetBits(GPIOA, GPIO_Pin_7);break;
	}
}
/*
函数功能：延迟函数
参数：u32 n
返回值：无
*/
void delay(u32 n)
{
	while(n--)
	{
		
	}
}
/*
函数功能：流水灯
参数：u8 derect---方向
返回值：无
*/
void led_loop(u8 derect)
{
	u8 i;
	if(derect)
	{
		for(i=1;i<=4;i++)
		{
			led_on(i);
			delay(10000000);
			led_off(i);
			delay(10000000);
		}
	}
	else 
	{
		for(i=4;i>=1;i++)
		{
			led_on(i);
			delay(10000000);
			led_off(i);
			delay(10000000);
		}
	}
}
