#include "usart.h"
#include <stdio.h>
/*
函数功能：串口初始化
返回值：无
参数：u32 bps
*/
void usart1_init(u32 bps)
{
	GPIO_InitTypeDef GPIO_InitStruct;//声明GPIO结构体变量
	USART_InitTypeDef USART_InitStruct;//声USART结构体变量
	NVIC_InitTypeDef NVIC_InitStruct;//声明NVIC结构体变量
	
	RCC_AHB1PeriphClockCmd(RCC_AHB1Periph_GPIOA, ENABLE);//开启GPIOA组使能
	RCC_APB2PeriphClockCmd(RCC_APB2Periph_USART1,ENABLE);//开启USART1使能
	//GPIO_PinAFConfig(GPIOA,GPIO_PinSource9 | GPIO_PinSource10, GPIO_AF_USART1);//不能初始化一次
	GPIO_PinAFConfig(GPIOA,GPIO_PinSource9,GPIO_AF_USART1); //PA9 复用为 USART1
	GPIO_PinAFConfig(GPIOA,GPIO_PinSource10,GPIO_AF_USART1); //PA10复用为USART1
	GPIO_InitStruct.GPIO_Mode=GPIO_Mode_AF;//复用功能
	GPIO_InitStruct.GPIO_Pin=GPIO_Pin_9 | GPIO_Pin_10;//选择引脚
	
	GPIO_Init(GPIOA, &GPIO_InitStruct);//初始化GPIOA

	
	USART_InitStruct.USART_BaudRate=bps;//设置波特率
	USART_InitStruct.USART_HardwareFlowControl=USART_HardwareFlowControl_None;//不用硬件流
	USART_InitStruct.USART_Mode=USART_Mode_Rx | USART_Mode_Tx;//设置为接收和发送
	USART_InitStruct.USART_Parity=USART_Parity_No;//无奇偶校验
	USART_InitStruct.USART_StopBits=USART_StopBits_1;//设置停止位1
	USART_InitStruct.USART_WordLength=USART_WordLength_8b;//设置数据位长8位
	
	USART_Init(USART1, &USART_InitStruct);//初始化串口
	
	//中断配置
	USART_ITConfig(USART1, USART_IT_RXNE, ENABLE);//开启接收中断使能
	USART_ITConfig(USART1, USART_IT_IDLE, ENABLE);//开启空闲中断使能
	//USART1->CR1 |= 1<<4;//开启空闲中断使能
	NVIC_InitStruct.NVIC_IRQChannel=USART1_IRQn;//选择通道
	NVIC_InitStruct.NVIC_IRQChannelCmd=ENABLE;//使能NVIC控制器
	NVIC_InitStruct.NVIC_IRQChannelPreemptionPriority=2;//设置强制式优先级
	NVIC_InitStruct.NVIC_IRQChannelSubPriority=2;//设置响应式优先级
	NVIC_Init(&NVIC_InitStruct);//初始化NVIC结构体
	//NVIC_EnableIRQ(USART1_IRQn);//选择中断源
	
	USART_Cmd(USART1, ENABLE);//使能串口
	
}
/*
函数功能：中断服务函数
参数：无
返回值：无
备注：中断服务函数无返回值，无参数
*/
u8 buff[100];
u8 flag=0;
void USART1_IRQHandler(void)
{
	u8 data=0;
	static u8 cnt=0;//计算有多少个字节
	if(USART_GetITStatus(USART1, USART_IT_RXNE)==SET)//判断接收状态标志位是不是置1
	{
		USART_ClearFlag(USART1, USART_IT_RXNE);//清标志位
		//实现中断要干的事情
		//data=USART1->DR;
		data=USART_ReceiveData(USART1);
		if(flag)
		{
			return;
		}
		if(cnt<100)
		{
			buff[cnt++]=data;//将接收一个字节存储在数组里面
		}
	}
	if(USART_GetITStatus(USART1, USART_IT_IDLE)==SET)//检测接收状态是不是空闲
	{
		data=USART_ReceiveData(USART1);//清零
		buff[cnt]='\0';//保证字符串是以'\0'结尾
		flag=cnt;
		cnt=0;
	}
}
/*
函数功能：发送一个字符
返回值：无
参数：u8 data
*/
void usart1_send_byte(u8 data)
{
	while(!USART_GetFlagStatus(USART1,USART_FLAG_TXE))
	{
	
	}
	USART_SendData(USART1, data);//发送数据
}
/*
函数功能：接收一个字符
返回值：u8
参数：无
*/
u8 usart1_recv_byte(void)
{
	while(!USART_GetFlagStatus(USART1,USART_FLAG_RXNE))
	{
	
	}
	return USART_ReceiveData(USART1);//将接收的数据返回
}
/*
函数功能：发送字符串
返回值：无
参数：u8 *data
*/
void usart1_send_string(u8 *data)
{
	while(*data != '\0')
	{
		usart1_send_byte(*data);
		data++;
	}
	usart1_send_byte('\0');
}
/*
函数功能：接收字符串
返回值：无
参数：u8 *data
*/
void usart1_recv_string(u8 *data)
{
	u8 recv=0;
	while(1)
	{
		recv=usart1_recv_byte();
		if(recv == '\r' || recv == '\n')
		{
			break;
		}
		*data=recv;
		data++;
	}
	usart1_send_byte('\r');
	usart1_send_byte('\n');
}
/*
函数功能：重写printf底层函数
备注：底层函数声明已经写好了
int fputc( int ch, FILE *stream );
*/
int fputc( int ch, FILE *stream )
{
	usart1_send_byte(ch);
	return ch;
}
