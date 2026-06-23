#include "lcd.h"
#include "Systick.h"
#include <string.h>
#include "ascii.h"
#include "stdio.h"
#include "w25qxx.h"
#include "math.h"

//管理LCD重要参数
//默认为竖屏
_lcd_dev lcddev;
u8 dir_flag=0;

#if !LCD_USER_FSMC //是否使用FSMC驱动LCD
/********************************************************************
* Function：   lcd_port_init
* Description: 初始化lcd引脚
* Others:  这个函数必须要调用才可以正常操LCD

*********************************************************************/
void lcd_port_init(void)
{
	//1、开引脚时钟 PD PE PG PB PF
	RCC->AHB1ENR |= (1<<3);//开PD
	RCC->AHB1ENR |= (1<<4);//开PE
	RCC->AHB1ENR |= (1<<6);//开PG
	RCC->AHB1ENR |= (1<<1);//开PB
	RCC->AHB1ENR |= (1<<5);//开PF
	//2、配置引脚
	// 数据线：-----推挽输出  时钟50M
	// DB0---PD14
	// DB1---PD15
	// DB2---PD0
	// DB3---PD1
	GPIOD->MODER |=(0X1ul<<(2*14))|(0X1ul<<(2*15));  //配置成通用输出  
	GPIOD->OSPEEDR |=(0X2ul<<(2*14))|(0X2ul<<(2*15));   //配置成输出速率50M 		

	GPIOD->MODER |=(0X1<<(2*0))|(0X1<<(2*1));  //配置成通用输出  
	GPIOD->OSPEEDR |=(0X2<<(2*0))|(0X2<<(2*1));   //配置成输出速率50M
	
	// DB4---PE7
	// DB5---PE8
	// DB6---PE9
	// DB7---PE10
	// DB8---PE11
	// DB9---PE12
	// DB10---PE13
	// DB11---PE14
	// DB12---PE15
	GPIOE->MODER   |=0x55554000;  //配置成通用输出  
	GPIOE->OTYPER  |= 0;  //配置成输出推挽
	GPIOE->OSPEEDR |=0x55554000;  //配置成输出速率50M

	// DB13---PD8
	// DB14---PD9
	// DB15---PD10
	GPIOD->MODER   |=(0X1<<(2*8))|(0X1<<(2*9))|(0X1<<(2*10));  //配置成通用输出  
	GPIOD->OSPEEDR |=(0X2<<(2*1))|(0X2<<(2*1))|(0X2<<(2*1));   //配置成输出速率50M
	// 控制线：-----推挽输出  时钟50M 空闲为高电平
	// WR：PD5
	// RD：PD4
	GPIOD->MODER   |=(0X1<<(2*4))|(0X1<<(2*5));  //配置成通用输出  
	GPIOD->OSPEEDR |=(0X2<<(2*4))|(0X2<<(2*5));
	GPIOD->ODR     |= (1<<4)|(1<<5);
	// CE：PG12  改 PD7
//	GPIOG->MODER |=(0X1<<(2*12));  //配置成通用输出  
//	GPIOG->OSPEEDR |=(0X2<<(2*12));
//	GPIOG->ODR |= (1<<12);
	GPIOD->MODER   |=(0X1<<(2*7));  //配置成通用输出  
	GPIOD->OSPEEDR |=(0X2<<(2*7));
	GPIOD->ODR     |= (1<<7);
	// RS：PF12  改PD11
//	GPIOF->MODER   |=(0X1<<(2*12));  //配置成通用输出  
//	GPIOF->OSPEEDR |=(0X2<<(2*12));
//	GPIOF->ODR     |= (1<<12);
	GPIOD->MODER   |=(0X1<<(2*11));  //配置成通用输出  
	GPIOD->OSPEEDR |=(0X2<<(2*11));
	GPIOD->ODR     |= (1<<11);
	//LCD的背光 BL--PB15 1亮  三极管
	GPIOB->MODER   |=(0X1<<(2*15));  //配置成通用输出  
	GPIOB->OSPEEDR |=(0X2ul<<(2*15));
	GPIOB->ODR     &=~(1<<15);//关闭背光，在LCD初始化完后再打开
}


/********************************************************************
* Function：   lcd_output_data
* Description: 往LCD8080数据总线输出数据

* Others:  因为它的数据脚，并没有接在同一个端口而是接到硬件FSMC的数据线去了
           所以我们软件模拟8080时序，不能直接赋值

为什么要进行移位？要知道输出数据其实就是对IO口进行赋值，
正常情况直接把data赋值给IO口就可以了

假如发送的是																	0x2A 
那么二进制为   												0   0  	1  	0   1   0    1    0
如果用的是8080-I 接口，则对应为;				D7  D6	D5	D4	D3	D2	 D1		D0
如果用的是8080-II 接口，则对应为;				D8														D1
现在硬件设计为 DB0---PD14；
							DB1---PD15；
				      DB2---PD0	；
							……
下面程序用的是
*********************************************************************/
void lcd_output_data(u16 data)
{
	// DB0---PD14
	// DB1---PD15
	if(data&(1<<0)) GPIOD->BSRRL = (1<<14);//GPIOD->ODR |= 1<<14;
	else GPIOD->BSRRH = (1<<14); //GPIOD->ODR &= ~(1<<14);
	if(data&(1<<1)) GPIOD->BSRRL = (1<<15);
	else GPIOD->BSRRH = (1<<15);
	// DB2---PD0
	// DB3---PD1	
	if(data&(1<<2)) GPIOD->BSRRL = (1<<0);
	else GPIOD->BSRRH = (1<<0);
	if(data&(1<<3)) GPIOD->BSRRL = (1<<1);
	else GPIOD->BSRRH = (1<<1);	
	// DB4---PE7	
	if(data&(1<<4)) GPIOE->BSRRL = (1<<7);
	else GPIOE->BSRRH = (1<<7);		
	// DB5---PE8
	// DB6---PE9
	// DB7---PE10
	// DB8---PE11
	// DB9---PE12
	// DB10---PE13
	// DB11---PE14
	// DB12---PE15
	if(data&(1<<5)) GPIOE->BSRRL = (1<<8);
	else GPIOE->BSRRH = (1<<8);	
	if(data&(1<<6)) GPIOE->BSRRL = (1<<9);
	else GPIOE->BSRRH = (1<<9);	
	if(data&(1<<7)) GPIOE->BSRRL = (1<<10);
	else GPIOE->BSRRH = (1<<10);	
	if(data&(1<<8)) GPIOE->BSRRL = (1<<11);
	else GPIOE->BSRRH = (1<<11);	
	if(data&(1<<9)) GPIOE->BSRRL = (1<<12);
	else GPIOE->BSRRH = (1<<12);	
	if(data&(1<<10)) GPIOE->BSRRL = (1<<13);
	else GPIOE->BSRRH = (1<<13);	
	if(data&(1<<11)) GPIOE->BSRRL = (1<<14);
	else GPIOE->BSRRH = (1<<14);	
	if(data&(1<<12)) GPIOE->BSRRL = (1<<15);
	else GPIOE->BSRRH = (1<<15);	
	// DB13---PD8
	// DB14---PD9
	// DB15---PD10
	if(data&(1<<13)) GPIOD->BSRRL = (1<<8);
	else GPIOD->BSRRH = (1<<8);
	if(data&(1<<14)) GPIOD->BSRRL = (1<<9);
	else GPIOD->BSRRH = (1<<9);	
	if(data&(1<<15)) GPIOD->BSRRL = (1<<10);
	else GPIOD->BSRRH = (1<<10);		
}

/********************************************************************
* Function：   LCD_Write_CMD
* Description: LCD写命令函数
* Input：  cmd--要写的命令
*********************************************************************/
void LCD_Write_CMD(u16 cmd)
{
//	GPIOF->ODR &= ~(1<<12); //D/C = 0;//命令
//	GPIOG->ODR &= ~(1<<12); //CS = 0;
	GPIOD->ODR &= ~(1<<11); //D/C = 0;//命令
	GPIOD->ODR &= ~(1<<7); //CS = 0;
	GPIOD->ODR &= ~(1<<5);  //WR = 0;

	lcd_output_data(cmd);//准备数据
	GPIOD->ODR |=  (1<<5); //WR = 1;
//	GPIOG->ODR |=  (1<<12);//CS = 1;
	GPIOD->ODR |=  (1<<7);//CS = 1;
}

/********************************************************************
* Function：   LCD_Write_Parameter
* Description: LCD写数据函数
* Input：  data--要写的数据

*********************************************************************/
void LCD_Write_Parameter(u16 data)
{
//	GPIOF->ODR |=  (1<<12); //D/C = 1;//数据
//	GPIOG->ODR &= ~(1<<12);//CS = 0;
	GPIOD->ODR |=  (1<<11); //D/C = 1;//数据
	GPIOD->ODR &= ~(1<<7);//CS = 0;
	GPIOD->ODR &= ~(1<<5); //WR = 0;

	lcd_output_data(data);
	GPIOD->ODR |=  (1<<5); //WR = 1;
//	GPIOG->ODR |=  (1<<12);//CS = 1;	
	GPIOD->ODR |=  (1<<7);//CS = 1;	
}
#else
/***
以下是FSMC驱动LCD的代码
***/
void lcd_port_init (void)
{
		
//	RCC->AHB1ENR |=0X01<<1 |0X01<<3 |0X01<<4 |0X01<<5 |0X01<<6;//端口时钟使能 PB D E F G
//  
//	//配置PB口 LCD的背光 BL--PB15
//	GPIOB->MODER &=~(0x03u<<30);    //先清空
//	GPIOB->MODER |=(0x01u<<30);     //设置为通用输出模式
//	GPIOB->OTYPER  &= ~(0X01<<15);  //设置为推挽式输出 
//	GPIOB->OSPEEDR|=(0x03u<<30);    //输出100MHZ
//	GPIOB->PUPDR  |=(0x01u<<30);    //设置为上拉
//	GPIOB->ODR  &= ~(1<<15);        //输出低
//	
//	//配置PD口
//	//模式----复用模式（02） PD0-FSMC_D2 PD1-FSMC_D3 PD4-FSMC_NOE PD5-FSMC_NWE  PD8-FSMC_D13  PD9-FSMC_D14  PD10--FSMC_D15  PD14--FSMC_D0  PD15--FSMC_D1 
//	GPIOD->MODER &=~(0x03<<0 |0x03<<2 | 0x03<<8 | 0x03<<10 | 0x03<<16 | 0x03<<18 | 0x03<<20 | 0x03<<28 | 0x03U<<30);
//	GPIOD->MODER |= (0x02<<0 |0x02<<2 | 0x02<<8 | 0x02<<10 | 0x02<<16 | 0x02<<18 | 0x02<<20 | 0x02<<28 | 0x02U<<30);	
//	GPIOD->OTYPER &= ~(0X01<<0 | 0X01<<1 | 0X01<<4 | 0X01<<5 | 0X01<<8 | 0X01<<9 | 0X01<<10 | 0X01<<14 | 0X01<<15);	//输出类型----推挽
//	GPIOD->OSPEEDR |= (0x03<<0 |0x03<<2 | 0x03<<8 | 0x03<<10 | 0x03<<16 | 0x03<<18 | 0x03<<20 | 0x03<<28 | 0x03U<<30);//输出速度----100M
//	
//	//配置PE口
//	//模式----复用模式（02）PE7--FSMC_D4  PE8--FSMC_D5  PE9--FSMC_D6  PE0--FSMC_D7  PE11--FSMC_D8  PE12--FSMC_D9  PE13--FSMC_D10  PE14--FSMC_D11  PE15--FSMC_D12  
//	GPIOE->MODER &=~(0x03<<14 |0x03<<16 | 0x03<<18 | 0x03<<20 | 0x03<<22 | 0x03<<24 | 0x03<<26 | 0x03<<28 | 0x03U<<30);
//	GPIOE->MODER |= (0x02<<14 |0x02<<16 | 0x02<<18 | 0x02<<20 | 0x02<<22 | 0x02<<24 | 0x02<<26 | 0x02<<28 | 0x02U<<30);
//	GPIOE->OTYPER &= ~(0X01<<7| 0X01<<8 | 0X01<<9 | 0X01<<10 | 0X01<<11 | 0X01<<12 | 0X01<<13 | 0X01<<14 | 0X01<<15);	//输出类型----推挽
//	GPIOE->OSPEEDR |=(0x03<<14 |0x03<<16 | 0x03<<18 | 0x03<<20 | 0x03<<22 | 0x03<<24 | 0x03<<26 | 0x03<<28 | 0x03U<<30);	//输出速度----100M
//	//配置PF口
////	GPIOF->MODER &=~(0X03<<24);
////	GPIOF->MODER |=0X02<<24;
////	GPIOF->OTYPER &=~(0X01<<12);
////	GPIOF->OSPEEDR |=0x03<<24;
//	GPIOD->MODER &=~(0X03<<22);
//	GPIOD->MODER |=0X02<<22;
//	GPIOD->OTYPER &=~(0X01<<11);
//	GPIOD->OSPEEDR |=0x03<<22;
//	//配置PG口
////	GPIOG->MODER &=~(0X03<<24);
////	GPIOG->MODER |=0X02<<24;
////	GPIOG->OTYPER &=~(0X01<<12);
////	GPIOG->OSPEEDR |=0x03<<24;
//	GPIOD->MODER &=~(0X03<<14);
//	GPIOD->MODER |=0X02<<14;
//	GPIOD->OTYPER &=~(0X01<<7);
//	GPIOD->OSPEEDR |=0x03<<14;
//	
//	
//	
//	Set_GPIO_AF(GPIOD,0,12);	//PD0,AF12
// 	Set_GPIO_AF(GPIOD,1,12);	//PD1,AF12
// 	Set_GPIO_AF(GPIOD,4,12);	//PD4,AF12
// 	Set_GPIO_AF(GPIOD,5,12);	//PD5,AF12 
// 	Set_GPIO_AF(GPIOD,8,12);	//PD8,AF12
// 	Set_GPIO_AF(GPIOD,9,12);	//PD9,AF12
// 	Set_GPIO_AF(GPIOD,10,12);	//PD10,AF12 
// 	Set_GPIO_AF(GPIOD,14,12);	//PD14,AF12
// 	Set_GPIO_AF(GPIOD,15,12);	//PD15,AF12
//	
// 	Set_GPIO_AF(GPIOE,7,12);	//PE7,AF12
// 	Set_GPIO_AF(GPIOE,8,12);	//PE8,AF12
// 	Set_GPIO_AF(GPIOE,9,12);	//PE9,AF12
// 	Set_GPIO_AF(GPIOE,10,12);	//PE10,AF12
// 	Set_GPIO_AF(GPIOE,11,12);	//PE11,AF12
// 	Set_GPIO_AF(GPIOE,12,12);	//PE12,AF12
// 	Set_GPIO_AF(GPIOE,13,12);	//PE13,AF12
// 	Set_GPIO_AF(GPIOE,14,12);	//PE14,AF12
// 	Set_GPIO_AF(GPIOE,15,12);	//PE15,AF12
//	
// 	Set_GPIO_AF(GPIOD,11,12);	//PF12,AF12
// 	Set_GPIO_AF(GPIOD,7, 12);	//PG12,AF12

	//端口时钟使能PB PD PE PF PG
	RCC->AHB1ENR |= 1 << 1;
	RCC->AHB1ENR |= 1 << 3;
	RCC->AHB1ENR |= 1 << 4;
	RCC->AHB1ENR |= 1 << 5;
	RCC->AHB1ENR |= 1 << 6;
	
	/****************数据线***********/
	//模式配置   
	//PD0,AF12 
	//PD1,AF12 
	//PD4,AF12 
	//PD5,AF12 
	//PD8,AF12 
	//PD9,AF12 
	//PD10,AF12
	//PD14,AF12
	//PD15,AF12
	
	//PD0 PD1
	GPIOD->MODER &= ~(0XF << 0);
	GPIOD->MODER |= 0XA << 0;
	GPIOD->AFR[0] &= ~(0XFF << 0);
	GPIOD->AFR[0] |= 0XCC << 0;
	GPIOD->OTYPER &= ~(3 << 0);			//推挽
	GPIOD->OSPEEDR &= ~(0XF << 0);
	GPIOD->OSPEEDR |= (0XF << 0);			//100M
	//PD4 PD5
	GPIOD->MODER &= ~(0XF << 8);
	GPIOD->MODER |= 0XA << 8;
	GPIOD->AFR[0] &= ~(0XFF << 16);
	GPIOD->AFR[0] |= 0XCC << 16;
	GPIOD->OTYPER &= ~(3 << 4);			//推挽
	GPIOD->OSPEEDR &= ~(0XF << 8);
	GPIOD->OSPEEDR |= (0XF << 8);			//100M
	
	//PD8 PD9 PD10
	GPIOD->MODER &= ~(0X3F << 16);
	GPIOD->MODER |= 0X2A << 16;
	GPIOD->AFR[1] &= ~(0XFFF << 0);
	GPIOD->AFR[1] |= 0XCCC << 0;
	GPIOD->OTYPER &= ~(7 << 8);
	GPIOD->OSPEEDR &= ~(0X3F << 16);
	GPIOD->OSPEEDR |= 0X3F << 16;
	
	//PD14 PD15
	GPIOD->MODER &= ~(0XF << 28);
	GPIOD->MODER |= 0XA << 28;
	GPIOD->AFR[1] &= ~(0XFF << 24);
	GPIOD->AFR[1] |= 0XCC << 24;
	GPIOD->OTYPER &= ~(3 << 14);			//推挽
	GPIOD->OSPEEDR &= ~(0XF << 28);
	GPIOD->OSPEEDR |= (0XF << 28);			//100M
	
	//PE7,AF12 
	//PE8,AF12 
	//PE9,AF12 
	//PE10,AF12
	//PE11,AF12
	//PE12,AF12
	//PE13,AF12
	//PE14,AF12
	//PE15,AF12
	GPIOE->MODER &= ~(0XFFFFC000);      //清零
	GPIOE->MODER |= 0XAAAA8000;
	GPIOE->AFR[0] &= ~(0XF << 28);
	GPIOE->AFR[0] |= 0XC << 28;
	GPIOE->AFR[1] &= ~(0XFFFFFFFF);
	GPIOE->AFR[1] |= 0XCCCCCCCC;
	GPIOE->OTYPER |= 0;
	GPIOE->OSPEEDR &= ~(0XFFFFC000);
	GPIOE->OSPEEDR |= 0XFFFFC000;
	
	//PD11
	GPIOD->MODER   &= ~(3 << 22);
	GPIOD->MODER   |= 2 << 22;
	GPIOD->AFR[1]  &= ~(0XF << 16);
	GPIOD->AFR[1]  |= 0XC << 16;
	GPIOD->OTYPER  &= ~(1 << 11);
	GPIOD->OSPEEDR &= ~(3 << 22); 
	GPIOD->OSPEEDR |= 3 << 22;
	
	//PD7
	GPIOD->MODER   &= ~(3 << 14);
	GPIOD->MODER   |= 2 << 14;
	GPIOD->AFR[1]  &= ~(0XF << 16);
	GPIOD->AFR[1]  |= 0XC << 16;
	GPIOD->OTYPER  &= ~(1 << 7);
	GPIOD->OSPEEDR &= ~(3 << 14); 
	GPIOD->OSPEEDR |= 3 << 14;
	
	//PB15
	GPIOB->MODER &= ~(3 << 30);
	GPIOB->MODER |= 1 << 30;
	GPIOB->OTYPER &= ~(1 << 15);
	GPIOB->OSPEEDR &= ~(3 << 30);
	GPIOB->OSPEEDR |= 3 << 30;
	GPIOB->ODR &= ~(1 << 15);				//初始化时关闭背光
	
	
}

/********************************************************************
* Function：   fsmc_lcd_init
* Description: 初始化lcd的fsmc块
* Others:  如果使用fsmc操作LCD，这个函数必须要调用才可以正常操LCD
*********************************************************************/
void fsmc_lcd_init(void)
{
	RCC->AHB3ENR|=1<<0;     	//使能FSMC时钟  
	//寄存器清零
	//bank1有NE1~4,每一个有一个BCR+TCR，所以总共八个寄存器。
	//这里我们使用NE1 ，也就对应BTCR[0],[1]。				    
	FSMC_Bank1->BTCR[0]=0X00000000;
	FSMC_Bank1->BTCR[1]=0X00000000;
	FSMC_Bank1E->BWTR[0]=0X00000000;
	//操作BCR寄存器	使用异步模式
	FSMC_Bank1->BTCR[0]|=1<<12;		//存储器写使能
	FSMC_Bank1->BTCR[0]|=1<<14;		//读写使用不同的时序
	FSMC_Bank1->BTCR[0]|=1<<4; 		//存储器数据宽度为16bit 	    
	//操作BTR寄存器	
	//读时序控制寄存器 							    
	FSMC_Bank1->BTCR[1]|=0<<28;		//模式A 	 						  	 
	FSMC_Bank1->BTCR[1]|=0XF<<0; 	//地址建立时间(ADDSET)为15个HCLK 1/168M=6ns*15=90ns	
	//因为液晶驱动IC的读数据的时候，速度不能太快,尤其是个别奇葩芯片。
	FSMC_Bank1->BTCR[1]|=60<<8;  	//数据保存时间(DATAST)为60个HCLK	=6*60=360ns
	//写时序控制寄存器  
	FSMC_Bank1E->BWTR[0]|=0<<28; 	//模式A 	 							    
	FSMC_Bank1E->BWTR[0]|=9<<0;		//地址建立时间(ADDSET)为9个HCLK=54ns
 	//9个HCLK（HCLK=168M）,某些液晶驱动IC的写信号脉宽，最少也得50ns。  	 
	FSMC_Bank1E->BWTR[0]|=8<<8; 	//数据保存时间(DATAST)为6ns*9个HCLK=54ns
	//使能BANK1,区域4
	FSMC_Bank1->BTCR[0]|=1<<0;		//使能BANK1，区域1	    
	
}
/********************************************************************
* Function：   LCD_Write_CMD
* Description: LCD写命令函数
* Input：  cmd--要写的命令
volatile的作用是： 作为指令关键字，确保本条指令不会因编译器的优化而省略，且要求每次直接读值.
 地址说明看lcd.h最下面
*********************************************************************/
void LCD_Write_CMD(u16 cmd)
{
	//*(volatile u16 *)0X6C00007E = cmd; //0111 1111 1111 右移位 011 1111 1111  "0"的位置刚了是 RS的引脚处.所以这相当于RS =0
	LCD->CMD=cmd;
}

/********************************************************************
* Function：   LCD_Write_Parameter
* Description: LCD写数据函数
* Input：  data--要写的数据
*********************************************************************/
void LCD_Write_Parameter(u16 data)
{
	//*(volatile u16 *)0x6c000080 = data;// 1000 0000 0000 右移一位 0100 0000 0000 "1"的位置刚了是 RS的引脚处.所以这相当于RS =1
	LCD->Parameter=data;
}

#endif
/********************************************************************
* Function：   LCD_EnterSleep
* Description: LCD驱动器进入睡眠状态

*********************************************************************/
void LCD_EnterSleep(void)
{
    LCD_Write_CMD(0x28); // Display off
    delay_ms(20);
    LCD_Write_CMD(0x10); // Enter Sleep mode
}

/********************************************************************
* Function：   LCD_ExitSleep
* Description: LCD驱动器退出睡眠状态

*********************************************************************/
void LCD_ExitSleep(void)
{
    LCD_Write_CMD(0x11); // Sleep out
    delay_ms(120);
    LCD_Write_CMD(0x29); // Display on
}

//LCD写寄存器
//Reg:寄存器地址
//Reg_Value:要写入寄存器的数据
void LCD_Write_Reg(vu16 Reg, vu16 Reg_Value)
{	
	LCD->CMD = Reg;					//写入要写的寄存器序号	 
	delay_ms(1);	
	LCD->Parameter = Reg_Value; //写入寄存器数据	    		 
}	 

//LCD读寄存器
//Reg:寄存器地址
//返回值:读到的数据
u16 LCD_Read_Reg(vu16 Reg)
{										   
	LCD->CMD=Reg;		//写入要读的寄存器序号
	delay_ms(1);		  
	return LCD->Parameter;		//返回读到的值
} 

/********************************************************************
* Function：   lcd_init
* Description: LCD驱动器初始化函数
* Others:  初始化代码由LCD厂商提供

*********************************************************************/
void lcd_init(void)
{
	lcd_port_init();//初始化引脚
	#if LCD_USER_FSMC
    fsmc_lcd_init();
 #endif
	//读取LCD控制芯片ID
	//学习FSMC后再讲
	//……。
	lcddev.type=0;
	if(lcddev.type==0x9341)
	{
		LCD_Write_CMD(0xCF);  
		LCD_Write_Parameter(0x00); 
		LCD_Write_Parameter(0xC1); 
		LCD_Write_Parameter(0X30); 
		LCD_Write_CMD(0xED);  
		LCD_Write_Parameter(0x64); 
		LCD_Write_Parameter(0x03); 
		LCD_Write_Parameter(0X12); 
		LCD_Write_Parameter(0X81); 
		LCD_Write_CMD(0xE8);  
		LCD_Write_Parameter(0x85); 
		LCD_Write_Parameter(0x10); 
		LCD_Write_Parameter(0x7A); 
		LCD_Write_CMD(0xCB);  
		LCD_Write_Parameter(0x39); 
		LCD_Write_Parameter(0x2C); 
		LCD_Write_Parameter(0x00); 
		LCD_Write_Parameter(0x34); 
		LCD_Write_Parameter(0x02); 
		LCD_Write_CMD(0xF7);  
		LCD_Write_Parameter(0x20); 
		LCD_Write_CMD(0xEA);  
		LCD_Write_Parameter(0x00); 
		LCD_Write_Parameter(0x00); 
		LCD_Write_CMD(0xC0);    //Power control 
		LCD_Write_Parameter(0x1B);   //VRH[5:0] 
		LCD_Write_CMD(0xC1);    //Power control 
		LCD_Write_Parameter(0x01);   //SAP[2:0];BT[3:0] 
		LCD_Write_CMD(0xC5);    //VCM control 
		LCD_Write_Parameter(0x30); 	 //3F
		LCD_Write_Parameter(0x30); 	 //3C
		LCD_Write_CMD(0xC7);    //VCM control2 
		LCD_Write_Parameter(0XB7); 
		LCD_Write_CMD(0x36);    // Memory Access Control 
		LCD_Write_Parameter(0x48); 
		LCD_Write_CMD(0x3A);   
		LCD_Write_Parameter(0x55);  //设置色深
		LCD_Write_CMD(0xB1);   
		LCD_Write_Parameter(0x00);   
		LCD_Write_Parameter(0x1A); 
		LCD_Write_CMD(0xB6);    // Display Function Control 
		LCD_Write_Parameter(0x0A); 
		LCD_Write_Parameter(0xA2); 
		LCD_Write_CMD(0xF2);    // 3Gamma Function Disable 
		LCD_Write_Parameter(0x00); 
		LCD_Write_CMD(0x26);    //Gamma curve selected 
		LCD_Write_Parameter(0x01); 
		LCD_Write_CMD(0xE0);    //Set Gamma 
		LCD_Write_Parameter(0x0F); 
		LCD_Write_Parameter(0x2A); 
		LCD_Write_Parameter(0x28); 
		LCD_Write_Parameter(0x08); 
		LCD_Write_Parameter(0x0E); 
		LCD_Write_Parameter(0x08); 
		LCD_Write_Parameter(0x54); 
		LCD_Write_Parameter(0XA9); 
		LCD_Write_Parameter(0x43); 
		LCD_Write_Parameter(0x0A); 
		LCD_Write_Parameter(0x0F); 
		LCD_Write_Parameter(0x00); 
		LCD_Write_Parameter(0x00); 
		LCD_Write_Parameter(0x00); 
		LCD_Write_Parameter(0x00); 		 
		LCD_Write_CMD(0XE1);    //Set Gamma 
		LCD_Write_Parameter(0x00); 
		LCD_Write_Parameter(0x15); 
		LCD_Write_Parameter(0x17); 
		LCD_Write_Parameter(0x07); 
		LCD_Write_Parameter(0x11); 
		LCD_Write_Parameter(0x06); 
		LCD_Write_Parameter(0x2B); 
		LCD_Write_Parameter(0x56); 
		LCD_Write_Parameter(0x3C); 
		LCD_Write_Parameter(0x05); 
		LCD_Write_Parameter(0x10); 
		LCD_Write_Parameter(0x0F); 
		LCD_Write_Parameter(0x3F); 
		LCD_Write_Parameter(0x3F); 
		LCD_Write_Parameter(0x0F); 
		LCD_Write_CMD(0x2B); 
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x01);
		LCD_Write_Parameter(0x3f);
		LCD_Write_CMD(0x2A); 
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xef);	 
		LCD_Write_CMD(0x11); //Exit Sleep
		delay_ms(120);
		LCD_Write_CMD(0x29); //display on	

		/* 由我们添加 */
		LCD_Write_CMD(0X3A);       //设定16BPP
		LCD_Write_Parameter(0X05);	//P134
	}
	else if(lcddev.type==0x5310)
	{
	// VCI=2.8V
	//************* Reset LCD Driver ****************//
	//复位信号接到MCU的复位引脚
		delay_ms(120); // Delay 120 ms
	//************* Start Initial Sequence **********//
		LCD_Write_CMD(0xED);
		LCD_Write_Parameter(0x01);
		LCD_Write_Parameter(0xFE);

		LCD_Write_CMD(0xEE);
		LCD_Write_Parameter(0xDE);
		LCD_Write_Parameter(0x21);

		LCD_Write_CMD(0xF1);
		LCD_Write_Parameter(0x01);
		LCD_Write_CMD(0xDF);
		LCD_Write_Parameter(0x10);

		//VCOMvoltage//
		LCD_Write_CMD(0xC4);
		LCD_Write_Parameter(0x8F);	  //5f

		LCD_Write_CMD(0xC6);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xE2);
		LCD_Write_Parameter(0xE2);
		LCD_Write_Parameter(0xE2);
		LCD_Write_CMD(0xBF);
		LCD_Write_Parameter(0xAA);

		LCD_Write_CMD(0xB0);
		LCD_Write_Parameter(0x0D);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x0D);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x11);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x19);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x21);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x2D);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x3D);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x5D);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x5D);
		LCD_Write_Parameter(0x00);

		LCD_Write_CMD(0xB1);
		LCD_Write_Parameter(0x80);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x8B);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x96);
		LCD_Write_Parameter(0x00);

		LCD_Write_CMD(0xB2);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x02);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x03);
		LCD_Write_Parameter(0x00);

		LCD_Write_CMD(0xB3);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);

		LCD_Write_CMD(0xB4);
		LCD_Write_Parameter(0x8B);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x96);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xA1);
		LCD_Write_Parameter(0x00);

		LCD_Write_CMD(0xB5);
		LCD_Write_Parameter(0x02);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x03);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x04);
		LCD_Write_Parameter(0x00);

		LCD_Write_CMD(0xB6);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);

		LCD_Write_CMD(0xB7);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x3F);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x5E);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x64);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x8C);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xAC);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xDC);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x70);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x90);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xEB);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xDC);
		LCD_Write_Parameter(0x00);

		LCD_Write_CMD(0xB8);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);

		LCD_Write_CMD(0xBA);
		LCD_Write_Parameter(0x24);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);

		LCD_Write_CMD(0xC1);
		LCD_Write_Parameter(0x20);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x54);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xFF);
		LCD_Write_Parameter(0x00);

		LCD_Write_CMD(0xC2);
		LCD_Write_Parameter(0x0A);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x04);
		LCD_Write_Parameter(0x00);

		LCD_Write_CMD(0xC3);
		LCD_Write_Parameter(0x3C);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x3A);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x39);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x37);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x3C);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x36);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x32);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x2F);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x2C);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x29);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x26);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x24);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x24);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x23);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x3C);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x36);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x32);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x2F);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x2C);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x29);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x26);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x24);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x24);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x23);
		LCD_Write_Parameter(0x00);

		LCD_Write_CMD(0xC4);
		LCD_Write_Parameter(0x62);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x05);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x84);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xF0);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x18);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xA4);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x18);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x50);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x0C);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x17);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x95);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xF3);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xE6);
		LCD_Write_Parameter(0x00);

		LCD_Write_CMD(0xC5);
		LCD_Write_Parameter(0x32);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x44);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x65);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x76);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x88);
		LCD_Write_Parameter(0x00);

		LCD_Write_CMD(0xC6);
		LCD_Write_Parameter(0x20);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x17);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x01);
		LCD_Write_Parameter(0x00);

		LCD_Write_CMD(0xC7);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);

		LCD_Write_CMD(0xC8);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);

		LCD_Write_CMD(0xC9);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);

		LCD_Write_CMD(0xE0);
		LCD_Write_Parameter(0x16);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x1C);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x21);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x36);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x46);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x52);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x64);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x7A);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x8B);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x99);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xA8);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xB9);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xC4);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xCA);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xD2);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xD9);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xE0);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xF3);
		LCD_Write_Parameter(0x00);

		LCD_Write_CMD(0xE1);
		LCD_Write_Parameter(0x16);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x1C);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x22);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x36);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x45);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x52);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x64);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x7A);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x8B);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x99);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xA8);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xB9);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xC4);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xCA);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xD2);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xD8);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xE0);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xF3);
		LCD_Write_Parameter(0x00);

		LCD_Write_CMD(0xE2);
		LCD_Write_Parameter(0x05);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x0B);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x1B);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x34);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x44);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x4F);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x61);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x79);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x88);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x97);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xA6);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xB7);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xC2);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xC7);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xD1);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xD6);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xDD);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xF3);
		LCD_Write_Parameter(0x00);
		LCD_Write_CMD(0xE3);
		LCD_Write_Parameter(0x05);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xA);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x1C);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x33);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x44);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x50);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x62);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x78);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x88);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x97);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xA6);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xB7);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xC2);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xC7);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xD1);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xD5);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xDD);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xF3);
		LCD_Write_Parameter(0x00);

		LCD_Write_CMD(0xE4);
		LCD_Write_Parameter(0x01);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x01);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x02);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x2A);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x3C);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x4B);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x5D);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x74);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x84);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x93);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xA2);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xB3);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xBE);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xC4);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xCD);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xD3);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xDD);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xF3);
		LCD_Write_Parameter(0x00);
		LCD_Write_CMD(0xE5);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x02);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x29);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x3C);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x4B);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x5D);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x74);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x84);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x93);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xA2);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xB3);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xBE);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xC4);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xCD);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xD3);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xDC);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xF3);
		LCD_Write_Parameter(0x00);

		LCD_Write_CMD(0xE6);
		LCD_Write_Parameter(0x11);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x34);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x56);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x76);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x77);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x66);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x88);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x99);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xBB);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x99);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x66);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x55);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x55);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x45);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x43);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x44);
		LCD_Write_Parameter(0x00);

		LCD_Write_CMD(0xE7);
		LCD_Write_Parameter(0x32);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x55);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x76);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x66);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x67);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x67);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x87);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x99);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xBB);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x99);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x77);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x44);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x56);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x23); 
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x33);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x45);
		LCD_Write_Parameter(0x00);

		LCD_Write_CMD(0xE8);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x99);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x87);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x88);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x77);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x66);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x88);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xAA);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0xBB);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x99);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x66);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x55);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x55);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x44);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x44);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x55);
		LCD_Write_Parameter(0x00);

		LCD_Write_CMD(0xE9);
		LCD_Write_Parameter(0xAA);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);

		LCD_Write_CMD(0x00);
		LCD_Write_Parameter(0xAA);

		LCD_Write_CMD(0xCF);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);

		LCD_Write_CMD(0xF0);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x50);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);
		LCD_Write_Parameter(0x00);

		LCD_Write_CMD(0xF3);
		LCD_Write_Parameter(0x00);

		LCD_Write_CMD(0xF9);
		LCD_Write_Parameter(0x06);
		LCD_Write_Parameter(0x10);
		LCD_Write_Parameter(0x29);
		LCD_Write_Parameter(0x00);

		LCD_Write_CMD(0x3A);
		LCD_Write_Parameter(0x55);	//66

		LCD_Write_CMD(0x11);
		delay_ms(100);
		LCD_Write_CMD(0x29);
		LCD_Write_CMD(0x35);
		LCD_Write_Parameter(0x00);

		LCD_Write_CMD(0x51);
		LCD_Write_Parameter(0xFF);
		LCD_Write_CMD(0x53);
		LCD_Write_Parameter(0x2C);
		LCD_Write_CMD(0x55);
		LCD_Write_Parameter(0x82);
		LCD_Write_CMD(0x2c);
		printf("type=0x5310\r\n");
	}
	

	LCD_Write_CMD(0xE0); 
	LCD_Write_Parameter(0x00); 
	LCD_Write_Parameter(0x07); 
	LCD_Write_Parameter(0x0f); 
	LCD_Write_Parameter(0x0D); 
	LCD_Write_Parameter(0x1B); 
	LCD_Write_Parameter(0x0A); 
	LCD_Write_Parameter(0x3c); 
	LCD_Write_Parameter(0x78); 
	LCD_Write_Parameter(0x4A); 
	LCD_Write_Parameter(0x07); 
	LCD_Write_Parameter(0x0E); 
	LCD_Write_Parameter(0x09); 
	LCD_Write_Parameter(0x1B); 
	LCD_Write_Parameter(0x1e); 
	LCD_Write_Parameter(0x0f);  
	
	LCD_Write_CMD(0xE1); 
	LCD_Write_Parameter(0x00); 
	LCD_Write_Parameter(0x22); 
	LCD_Write_Parameter(0x24); 
	LCD_Write_Parameter(0x06); 
	LCD_Write_Parameter(0x12); 
	LCD_Write_Parameter(0x07); 
	LCD_Write_Parameter(0x36); 
	LCD_Write_Parameter(0x47); 
	LCD_Write_Parameter(0x47); 
	LCD_Write_Parameter(0x06); 
	LCD_Write_Parameter(0x0a); 
	LCD_Write_Parameter(0x07); 
	LCD_Write_Parameter(0x30); 
	LCD_Write_Parameter(0x37); 
	LCD_Write_Parameter(0x0f); 
	
	LCD_Write_CMD(0xC0); 
	LCD_Write_Parameter(0x10); 
	LCD_Write_Parameter(0x10); 
	
	LCD_Write_CMD(0xC1); 
	LCD_Write_Parameter(0x41); 
	
	LCD_Write_CMD(0xC5); 
	LCD_Write_Parameter(0x00); 
	LCD_Write_Parameter(0x22); 
	LCD_Write_Parameter(0x80); 
	
	LCD_Write_CMD(0x36); 
	LCD_Write_Parameter(0x48); 
	
	LCD_Write_CMD(0x3A); //Interface Mode Control
	LCD_Write_Parameter(0x55);
		
	LCD_Write_CMD(0XB0);  //Interface Mode Control  
	LCD_Write_Parameter(0x00); 
	LCD_Write_CMD(0xB1);   //Frame rate 70HZ  
	LCD_Write_Parameter(0xB0); 
	LCD_Write_Parameter(0x11); 
	LCD_Write_CMD(0xB4); 
	LCD_Write_Parameter(0x02);   
	LCD_Write_CMD(0xB6); //RGB/MCU Interface Control
	LCD_Write_Parameter(0x02); 
	LCD_Write_Parameter(0x02); 
	
	LCD_Write_CMD(0xB7); 
	LCD_Write_Parameter(0xC6); 
	
	//WriteComm(0XBE);
	//WriteData(0x00);
	//WriteData(0x04);
	
	LCD_Write_CMD(0xE9); 
	LCD_Write_Parameter(0x00);
	
	LCD_Write_CMD(0XF7);    
	LCD_Write_Parameter(0xA9); 
	LCD_Write_Parameter(0x51); 
	LCD_Write_Parameter(0x2C); 
	LCD_Write_Parameter(0x82);
	
	LCD_Write_CMD(0x11); 
	delay_ms(120); 
	LCD_Write_CMD(0x29); 

//	//以下代码由我们添加
	LCD_Write_CMD(0X3A);       //设定16BPP
	LCD_Write_Parameter(0X55);	//P134
	LCD_Display_Dir(0);    //0 竖屏 1 横屏
	LCD_ExitSleep();    //退出睡眠状态		,开启显示
	lcddev.width=320;   //设置宽高
	lcddev.height=480;
	lcd_clear(WHITE);          //把LCD清成白屏 
	GPIOB->ODR |=  (0X1 << 15);  //开启背光
}


//设置LCD显示方向
//dir:0,竖屏；1,横屏
//0x36 该指令为存储访问控制指令
//0xB6 扫描方式为 从下到上,从左到右，
//0X80 BGR 位为1 
void LCD_Display_Dir(u8 mode)
{
	if(mode==0)			//竖屏
	{
		dir_flag=0;   // 竖屏标志
		if(lcddev.type==0x9341)
		{
			lcddev.width=240;
			lcddev.height=320;
		}
		else if(lcddev.type==0x5310)
		{
			lcddev.width=320;
			lcddev.height=480;
		}
	}
	else 				//横屏
	{	 
		dir_flag=1;		// 横屏标志
		if(lcddev.type==0x9341)
		{
			lcddev.width=320;
			lcddev.height=240;
		}
		else if(lcddev.type==0x5310)
		{
			lcddev.width=480;
			lcddev.height=320;
		}
	}
	
	LCD_Scan_Dir(L2R_U2D);	//扫描方向
}

//////////////////////////////////////////////////////////////////////	 
//设置LCD的扫描方向
 	   
void LCD_Scan_Dir(u8 dir)
{
	u16 regval=0;
	u8 dirreg=0; 
	if(dir_flag==1)//横屏时
	{		
	   regval|=(1<<7)|(0<<6)|(1<<5); //从下到上,从左到右 扫描
	}
	else
	{
		regval|=(0<<7)|(1<<6)|(0<<5); 
	}
		
		dirreg=0X36;
		if(lcddev.type!=0X5310)
		{
			regval|=0X08;	//5310不需要BGR   
		}
		LCD_Write_CMD(dirreg);
		LCD_Write_Parameter(regval);
		
		LCD_Write_CMD(0x2a); 
		LCD_Write_Parameter(0);
		LCD_Write_Parameter(0);
		LCD_Write_Parameter((lcddev.width)>>8);
		LCD_Write_Parameter((lcddev.width)&0XFF);
		
		
		LCD_Write_CMD(0x2b); 
		LCD_Write_Parameter(0);
		LCD_Write_Parameter(0);
		LCD_Write_Parameter((lcddev.height)>>8);
		LCD_Write_Parameter((lcddev.height)&0XFF); 		
} 

/********************************************************************
* Function：   lcd_draw_point
* Description: LCD打点函数
* Input：  xpos--点的横坐标 ypos--点的纵坐标 color--点的颜色

*********************************************************************/
void lcd_draw_point(u16 xpos, u16 ypos, u16 color)
{	   
	  LCD_Write_CMD(0x2a);//设置X坐标
    LCD_Write_Parameter(xpos >> 8);//取出高位，右移8个字节 得到起始列号高字节
    LCD_Write_Parameter(xpos);     //得到起始列号低字节
    LCD_Write_Parameter(xpos >> 8);//得到结束列号高字节
    LCD_Write_Parameter(xpos);     //得到结束列号低字节
	
		LCD_Write_CMD(0x2b); //设置Y坐标
    LCD_Write_Parameter(ypos>> 8);
    LCD_Write_Parameter(ypos);
    LCD_Write_Parameter(ypos>> 8);
    LCD_Write_Parameter(ypos);
	
	  //写入颜色数据
    LCD_Write_CMD(0x2c);
    LCD_Write_Parameter(color);
}

/********************************************************************
* Function：   lcd_clear
* Description: LCD清屏函数
* Input：  color--屏幕的颜色
*********************************************************************/
void lcd_clear(u16 color)
{
    u32 i;
    LCD_Write_CMD(0x2a);
    LCD_Write_Parameter(0 >> 8);
    LCD_Write_Parameter(0 & 0xff);
    LCD_Write_Parameter((lcddev.width & 0xff00) >> 8);
    LCD_Write_Parameter(lcddev.width & 0xff);
	
    LCD_Write_CMD(0x2b);
    LCD_Write_Parameter((0 & 0xff00) >> 8);
    LCD_Write_Parameter(0 & 0xff);
	LCD_Write_Parameter((lcddev.height & 0xff00) >> 8);
	LCD_Write_Parameter(lcddev.height & 0xff);

    LCD_Write_CMD(0x2c);
    for(i = 0; i <lcddev.width*lcddev.height; i++)
    {
        LCD_Write_Parameter(color);
    }
}


/****************************************************************** 
*  在指定位置显示一个字符
* 扫描方式：阴码，逐列扫描，顺向 （高位在前）
* x,y:起始坐标
* num:要显示的字符在数组中的位置,显示的字符在ASCII码表的位置
* color :字体显示颜色
* backcolor :背景色'A'
*******************************************************************/
void LCD_Show_Char(u16 x,u16 y,u8 num,u16 color,u16 backcolor)
{  							  
  u8 temp,t1,t;
	u16 y0=y;  
	for(t=0;t<16;t++)
	  {   
				temp=ASCII[num][t];		 				
				for(t1=0;t1<8;t1++)
				{			    
						if(temp&0x80)
						{
							lcd_draw_point(x,y,color); 
						}
						else
						{
							lcd_draw_point(x,y,backcolor); 
						}
						temp<<=1;
						y++;						
						if((y-y0)==16)
						{
							y=y0;
							x++;				
						}
				}  	 
	    }        	   	 	  
} 

void lcd_show_one_char (u16 x,u16 y,u16 color)
{
	u8 i,t1;
	u8 temp;
	u16 y0=y;
	u8 buff[16]={0x00,0x04,0x00,0x3C,0x03,0xC4,0x1C,0x40,
				 0x07,0x40,0x00,0xE4,0x00,0x1C,0x00,0x04};
	for(i=0;i<16;i++)
	{
		temp=buff[i];
		for(t1=0;t1<8;t1++)
		{
			if(temp&0x80) 
			{
				lcd_draw_point(x,y,color); 
			}
			temp<<=1;
			y++;
			if(y-y0==16)
			{
				x++;
				y=y0;
			}
		}
	}
}
/**********************************************************************
*  显示字符串
*  x,y:起点坐标
*  width,height:区域大小  
*  size:字体大小
*  color:字体颜色
*  p:字符串起始地址	
***************************************************************************/
void LCD_Show_String(u16 x,u16 y,u16 width,u16 height,u16 color,u16 backcolor,u8 *p)
{         
	u8 x0=x;
	width+=x;
	height+=y;
	while(*p)//判断是不是非法字符!
    {       
        if(x>=width){x=x0;y+=16;}
        if(y>=height)break;//退出
        LCD_Show_Char(x,y,*p,color,backcolor);
        x+=8;
        p++;
    }  
}




//////////////////////////////////////////////////////////////////////	 
//在指定位置显示一个汉字
//扫描方式：阴码，逐列扫描，顺向 （高位在前）
//x,y:起始坐标
//num:要显示的字符在数组中的位置
//color :字体显示颜色
//backcolor :背景色
void LCD_Show_hanzi(u16 x,u16 y,u8 num,u16 color,u16 backcolor)
{  		  
    u8 temp,t1,t;
	u16 y0=y;     			       
	for(t=0;t<32;t++)
	{   
		temp=hanzi_1616[num][t];	                          
		for(t1=0;t1<8;t1++)
		{			    
			if(temp&0x80)
			{
				lcd_draw_point(x,y,color); 
			}
			else
			{
				lcd_draw_point(x,y,backcolor); 
			}
			temp<<=1;
			y++;			
			if((y-y0)==16)
			{
				y=y0;
				x++;
			}
		}  	         
	}    	   	 	  
} 

/********************************************************************
*  Function   : show_pic_rgb565()
*  Description: 在指定位置显示指定大小的的rgb565图片;
*  Input      : x,y图片在LCD上的起始坐标;
*               X1：图片数据宽度; Y1：图片数据的高度;
*               dat:图片数据指针;
*  Others     :1. 图片数据是16BPP,RGB565取模式方式;
*              2. 图片取模软件是Image2lcd2.9
*********************************************************************/
void show_pic_rgb565(u32 x, u32 y,u32 x1,  u32 y1,  const unsigned char *dat)
{
    u32 x0, y0;
    for(y0 = y; y0 < (y1 + y); y0++)
    {
        for(x0 = x; x0 < (x1 + x); x0++)
        {
            lcd_draw_point(x0, y0, (*(dat + 1) << 8 |  *dat ));
            dat += 2;
        }
    }
}

//显示大字体字符函数
void LCD_Show_Big_Char(u16 x,u16 y,u8 num,u16 color,u16 backcolor)
{  							  
  u8 temp,t1,t;
	u16 y0=y; 
	num=num-' ';
	for(t=0;t<36;t++)
	    {   
				temp=ASCII_BIG[num][t];		 				
				for(t1=0;t1<8;t1++)
				{			    
						if(temp&0x80)
						{
							lcd_draw_point(x,y,color); 
						}
						else
						{
						lcd_draw_point(x,y,backcolor); 
						}
						temp<<=1;
						y++;						
						if((y-y0)==24)
						{
							y=y0;
							x++;				
						}
				}  	 
	    }        	   	 	  
} 


/*******************************************************			
  * 功能说明：在指定区域内填充单个颜色
  * 输入参数：(sx,sy),(ex,ey):填充矩形对角坐标;
  *           color:要填充的颜色
*******************************************************/	
void lcd_fill(u16 sx, u16 sy, u16 ex, u16 ey, u16 color)
{
	u32 i;
	
	LCD_Write_CMD(0x2a);
	LCD_Write_Parameter(sx>>8);
	LCD_Write_Parameter(sx&0xff);
	LCD_Write_Parameter((ex&0xff00)>>8);
	LCD_Write_Parameter(ex&0xff);
	
	LCD_Write_CMD(0x2b);
	LCD_Write_Parameter((sy&0xff00)>>8);
	LCD_Write_Parameter(sy&0xff);
	LCD_Write_Parameter((ey&0xff00)>>8);
	LCD_Write_Parameter(ey&0xff);
	
	LCD_Write_CMD(0x2c);
	for(i=0; i<(ex-sx+1)*(ey-sy+1); i++)
	{
		LCD_Write_Parameter(color);	
	}
}
/*******************************************************			
  * 功能说明：画水平线
  * 输入参数：x,y 坐标  len 长度   color颜色;
********************************************************/	
void lcd_draw_level_line(u16 x,u16 y,u16 len,u32 color)
{
	for(; len>0; len--)
	{
		lcd_draw_point(x, y, color);
		x++;
	}
}


/*******************************************************			
  * 功能说明：画垂直线
  * 输入参数：x,y 坐标  len 长度   color颜色;
*******************************************************/	
void lcd_draw_vertical_line(u16 x,u16 y,u16 len,u32 color)
{
	for(; len>0; len--)
	{
		lcd_draw_point(x, y, color);
		y++;
	}
}

/*******************************************************			
  * 功能说明：画矩形
  * 输入参数：x,y 坐标    width 宽度   hight 高度;
  *           color1、color2 颜色值    
  *           flag ：1:画实心矩形   2:3D矩形   3:空心矩形
*******************************************************/	
void lcd_draw_retangle(u16 x,u16 y,u16 width,u16 hight,u16 color1,u16 color2,u8 flag)
{  
	if(flag == 1)											/* 画实心矩形 */
	{
		lcd_fill(x,y, x+width, y+hight, color1);
	}
	else if(flag == 2)										/* 画空心3D矩形 */
	{
		lcd_draw_level_line(x,y,width,color1);
		lcd_draw_vertical_line(x,y,hight,color1);
		lcd_draw_level_line(x,y+hight-1,width-1,color2);
		lcd_draw_vertical_line(x+width-1,y,hight,color2);
	}
	else
	{
		lcd_draw_level_line(x,y,width,color1);			/* 画空心矩形 */
		lcd_draw_level_line(x,y+hight-1,width,color1);
		lcd_draw_vertical_line(x,y,hight,color1);
		lcd_draw_vertical_line(x+width-1,y,hight,color1);
	}
}

/*******************************************************			
设置窗口按钮状态
*  x,y:起点坐标
*  w,h:区域大小  
*  p:字符串起始地址	
*******************************************************/	
void lcd_draw_textbox(u16 x, u16 y, u16 w, u16 h, u8 *p)
{
	lcd_draw_retangle(x+1, y+1, w-2, h-2, RGB(240, 240, 240), 0, 1);//背景色
	lcd_draw_retangle(x, y, w, h,  RGB(80, 80, 80), RGB(255, 255, 255),2);//3D框
	LCD_Show_String(x+(w-strlen((char*)p)*8)/2, y+(h-16)/2, 240,320,0,RGB(240, 240, 240), p);
}



/*******************************************************			
  * 功能说明：用户界面接口函数
  * 输入参数：p_name 字符串地址;
*******************************************************/	
void lcd_user_interface(u8 *p_name)
{
	lcd_draw_retangle(WINDOW_X+2, WINDOW_Y+2, WINDOW_W-4, WINDOW_H-4, RGB(180, 180, 180), 0, 1);//背景色
	lcd_draw_retangle(WINDOW_X, WINDOW_Y, WINDOW_W, WINDOW_H, RGB(230, 230, 230), RGB(80, 80, 80), 2);//3D框
	lcd_draw_retangle(WINDOW_X+1, WINDOW_Y+1, WINDOW_W-2, WINDOW_H-2, RGB(240, 240, 240), RGB(100, 100, 100), 2);//3D框
	
	lcd_draw_retangle(WINDOW_X+4, WINDOW_Y+4, WINDOW_W-9, 20, RGB(0, 170, 170), 0, 1);//标题栏背景
	LCD_Show_String(WINDOW_X+((WINDOW_W - strlen((char*)p_name)*8)/2), WINDOW_Y+5,240,320, RED,RGB(0, 170, 170), p_name);	
	
	lcd_draw_textbox(WINDOW_X+118, WINDOW_Y+40, 100, 18, "xxxxxxxx");
	LCD_Show_String(WINDOW_X+36, WINDOW_Y+40,100,16,RED, RGB(180, 180, 180), "UserName");
		
	lcd_draw_textbox(WINDOW_X+118, WINDOW_Y+70, 100, 18, "xxxxxx");
	LCD_Show_String(WINDOW_X+36, WINDOW_Y+70,100,16, RED, RGB(180, 180, 180), "PassWord");
}


//////////////////////////////////////////////////////////////////////	 
//画线 -->画任意角度的直线
//x1,y1:起点坐标
//x2,y2:终点坐标  
void LCD_Draw_Line(u16 x1, u16 y1, u16 x2, u16 y2,u16 color)
{
	u16 t; 
	int x0=0,y0=0,dx,dy,d,ix,iy,row,col; 
	dx=x2-x1; //计算坐标增量 
	dy=y2-y1; 
	row=x1; 
	col=y1; 
	if(dx>0)
	{
		ix=1; //设置单步方向 
	}
	else if(dx==0)
	{
		ix=0;//垂直线 
	}
	else
 {
	 ix=-1;
	 dx=-dx;
 } 
	if(dy>0)
	{
		iy=1; 
	}
	else if(dy==0)
	{
		iy=0;//水平线 
	}
	else
	{
		iy=-1;
		dy=-dy;
	} 
	if( dx>dy)
	{
		d=dx; //选取基本增量坐标轴 
	}
	else 
	{
		d=dy; 
	}
	for(t=0;t<=d+1;t++ )//画线输出 
	{  
		lcd_draw_point(row,col,color);//画点 
		x0+=dx ; 
		y0+=dy ; 
		if(x0>d) 
		{ 
			x0-=d; 
			row+=ix; 
		} 
		if(y0>d) 
		{ 
			y0-=d; 
			col+=iy; 
		} 
	}  
}   
//////////////////////////////////////////////////////////////////////	 
//画矩形	  
//(x1,y1),(x2,y2):矩形的对角坐标
void LCD_Draw_Rectangle(u16 x1, u16 y1, u16 x2, u16 y2,u16 color)
{
	LCD_Draw_Line(x1,y1,x2,y1,color);
	LCD_Draw_Line(x1,y1,x1,y2,color);
	LCD_Draw_Line(x1,y2,x2,y2,color);
	LCD_Draw_Line(x2,y1,x2,y2,color);
}

//////////////////////////////////////////////////////////////////////	 
//在指定区域内填充指定颜色块			 
//(x1,1y),(x2,y2):填充矩形对角坐标,  
//color:要填充的颜色
void lcd_fill_color(u16 x1,u16 y1,u16 x2,u16 y2,u16 color)
{  
	u16 i,j;
	for(i=x1;i<=x2;i++)
	{
		for(j=y1;j<=y2;j++)
			lcd_draw_point(i,j,color); 
	}
}

/********************************************************************
* Function:   _draw_circle_8
* Description: 八对称性算法；
*********************************************************************/
 void _draw_circle_8(u32 xc, u32 yc, u32 x, u32 y, u32 color)
{
    // 参数 c 为颜色值；
	lcd_draw_point(xc + x, yc + y, color); // 7/8
	lcd_draw_point(xc - x, yc + y, color); // 6/8
	lcd_draw_point(xc + x, yc - y, color); // 2/8
	lcd_draw_point(xc - x, yc - y, color); // 3/8
	lcd_draw_point(xc + y, yc + x, color); // 8/8
	lcd_draw_point(xc - y, yc + x, color); // 5/8
	lcd_draw_point(xc + y, yc - x, color); // 1/8
	lcd_draw_point(xc - y, yc - x, color); // 7/8
}


/********************************************************************
* Function:   draw_circle
* Description: 画圆
* Input:   xc--圆的 圆心横 坐标 yc--圆的 圆心纵坐标  r--圆的半径 color--圆的颜色
           fill--是否填充  0--不填充  1--填充

*********************************************************************/
void draw_circle(u32 xc, u32 yc, u32 r, u32 color, u8 fill)
{

	int x = 0, y = r, yi, d;
	d = 3 - 2 * r;
	if(fill)
	{
			// 如果填充  画实心圆;
			while (x <= y)
			{
					for (yi = x; yi <= y; yi ++)
							_draw_circle_8(xc, yc, x, yi, color);
					if (d < 0)
					{
							d = d + 4 * x + 6;
					}

					else
					{
							d = d + 4 * (x - y) + 10;
							y --;
					}
					x++;
			}
	}
	else
	{
			// 如果 不填充（画空心圆）
			while (x <= y)
			{
					_draw_circle_8(xc, yc, x, y, color);
					if (d < 0)
					{
							d = d + 4 * x + 6;
					}
					else
					{
							d = d + 4 * (x - y) + 10;
							y --;
					}
					x ++;
			}
	}
}

//////////////////////////////////////////////////////////////////////	 
//显示数字
//x,y:起点坐标
//num:数值	 
//len:长度,如果len大于需要显示的位数，则前面补0
//color: 字体颜色
//backcolor :背景色
void LCD_Show_Nummber(u16 x,u16 y,u32 num,u8 len, u16 color,u16 backcolor)
{  
	u8 t,temp;						   
	for(t=0;t<len;t++)
	{
		temp=(u32)(num/pow(10,len-t-1))%10;
		//printf("temp=%d\r\n",temp);
	 	LCD_Show_Char(x+8*t,y,temp+'0',color,backcolor); 
	}
}


//////////////////////////////////////////////////////////////////////	 
//在指定位置显示一个汉字(从flash中读取汉字字模显示)
//扫描方式：阴码，逐列扫描，顺向 （高位在前）
//x,y:起始坐标
//num:要显示的汉字字模的位置
//color :字体显示颜色
//backcolor :背景色
void LCD_ShowHZ(u16 x,u16 y,u8 *num,u16 color,u16 backcolor)
{  		  
    u8 temp,t1,t,data[32];
	u16 y0=y;     			     
   	//从字库中读取某个汉字的字模
//	W25Q64_Read(data,0x600000+((*num-0xa1)*94+(*(num+1)-0xa1))*32,32);
	for(t=0;t<32;t++)
	{    
		temp=data[t];                          
		for(t1=0;t1<8;t1++)
		{		      
		  if(temp&0x80)
			{
				lcd_draw_point(x,y,color); 
			}
			else
			{
				lcd_draw_point(x,y,backcolor);
			}
			temp<<=1;
			y++;			
			if((y-y0)==16)
			{
				y=y0;
				x++;
			}
		}  	         
	}    	   	 	  
} 


//////////////////////////////////////////////////////////////////////	 
//显示汉字+字符字符串
//x,y:起点坐标
//width,height:区域大小  
//*p:字符串起始地址		  
//color :显示颜色
//backcolor :背景色
void LCD_Show(u16 x,u16 y,u16 width,u16 height,u16 color,u16 backcolor,u8 *p)
{         
	u8 x0=x;
	width+=x;
	height+=y;
  while(((*p<='~')&&(*p>=' '))||((*p<=0xfe)&&(*p>=0xa1)) )//判断是不是非法字符!
    {    
			if(*p<128)  //显示字符
				{
					if(x>=width)
					{
						x=x0;
						y+=16;
					}
					if(y>=height)
					{
						break;//退出
					}
					LCD_Show_Char(x,y,*p,color,backcolor);
					x+=8;
					p++;
				}
				else  //显示汉字
				{
					if(x>=width)
						{
							x=x0;
							y+=16;
						}
					if(y>=height)
					{
            break;//退出
					}
					LCD_ShowHZ(x,y,p,color,backcolor);
					x+=16;
					p+=2;
					
				}
    }  
}

//////////////////////////////////////////////////////////////////////	 
//在指定位置显示一个字符(从flash中读取字符字模显示)
//扫描方式：阴码，逐列扫描，顺向 （高位在前）
//x,y:起始坐标
//num:要显示的汉字字模的位置
//color :字体显示颜色
//backcolor :背景色
void LCD_Show_Char_Flash(u16 x,u16 y,u8 num,u16 color,u16 backcolor)
{  		  
    u8 temp,t1,t,data[16];
		u16 y0=y;     			 
    u8 i;	
   	//从字库中读取某个字符的字模，从地址0X7C0000 开始读取
//	  W25Q64_Read(data,0X7C0000+num*16,16);
	 // for(i=0;i<16;i++)
   //printf("data=%X\r\n",data[i]);
	  for(t=0;t<16;t++)
	  {   
				temp=data[t];		 				
				for(t1=0;t1<8;t1++)
				{			    
						if(temp&0x80)
						{
							lcd_draw_point(x,y,color); 
						}
						else
						{
							lcd_draw_point(x,y,backcolor); 
						}
						temp<<=1;
						y++;						
						if((y-y0)==16)
						{
							y=y0;
							x++;				
						}
				}  	 
	    }    	   	 	  
} 


//////////////////////////////////////////////////////////////////////	 
//显示汉字+字符字符串
//x,y:起点坐标
//width,height:区域大小  
//*p:字符串起始地址		  
//color :显示颜色
//backcolor :背景色
void LCD_Show_Big(u16 x,u16 y,u16 width,u16 height,u16 color,u16 backcolor,u8 *p)
{         
	u8 x0=x;
	width+=x;
	height+=y;
  while(((*p<='~')&&(*p>=' '))||((*p<=0xfe)&&(*p>=0xa1)) )//判断是不是非法字符!
    {    
			if(*p<128)  //显示字符
				{
					if(x>=width)
					{
						x=x0;
						y+=24;
					}
					if(y>=height)
					{
						break;//退出
					}
					LCD_Show_Big_Char(x,y,*p,color,backcolor);
					x+=12;
					p++;
				}
				else  //显示汉字
				{
					if(x>=width)
						{
							x=x0;
							y+=16;
						}
					if(y>=height)
					{
            break;//退出
					}
					LCD_ShowHZ(x,y,p,color,backcolor);
					x+=16;
					p+=2;
					
				}
    }  
}

/********************************************************************
*  Function   : show_pic_rgb565()
*  Description: 在指定位置显示指定大小的的bmp-rgb565图片;
*  Input      : x,y图片在LCD上的起始坐标;
*               X1：图片数据高度; Y1：图片数据的宽度;
*               dat:图片数据指针;
*  Others     :1. 图片数据是16BPP,RGB565取模式方式;
*              2. 图片取模软件是Image2lcd2.9
*********************************************************************/
void show_pic(u32 x, u32 y,u32 x1,  u32 y1,  const unsigned char *dat)
{
    u32 x0, y0;

    for(y0 = y; y0 < (y1 + y); y0++)
    {
        for(x0 = x; x0 < (x1 + x); x0++)
        {
            lcd_draw_point(x0, y0, (*(dat + 1) << 8 |  *dat ));
            dat += 2;
        }
    }
}
//LCD任意大小显示图片 -->从W25Q64中读取图片字模来显示
//x.y 起始位置
//xvl yvl ,显示图片的大小 如需要显示200*100大小的图片，刚xvl=200,yvl=100
void LCD_Show_Picture(u16 x, u16 y,u16 xvl,u16 yvl,u32 addr)
{
	u8 buff[2];
	u16 color;
	u32 t;
	u32 x0=x; 		
	for(t=0;t<xvl*yvl*2;t++)			 
    {   
//		W25Q64_Read(buff,t+addr,2);
		color = buff[0]<<8;		   
		color|= buff[1];
		t++;                    
		lcd_draw_point(x,y,color);	            //0,0
		x++;
		if((x-x0)==xvl)
		{
			x=x0;
			y++;
		}
	}  	 	
}

//指定宽度的中间显示字符和汉字
//len:指定要显示的宽度			 
//p  :字符串 
void LCD_Show_Mid(u16 x,u16 y,u8 len,u16 color,u16 backcolor,u8 *p)
{
	u16 strlenth=0;
  strlenth=strlen((const char*)p);
	strlenth*=8;
	if(strlenth>len)
	{
		LCD_Show(x,y,240,320,color,backcolor,p);
	}
	else
	{
		strlenth=(len-strlenth)/2;
		LCD_Show(strlenth+x,y,240,320,color,backcolor,p);
	}
}   

void LCD_Show_Mid_Big(u16 x,u16 y,u8 len,u16 color,u16 backcolor,u8 *p)
{
	u16 strlenth=0;
  strlenth=strlen((const char*)p);
	strlenth*=8;
	if(strlenth>len)
	{
		LCD_Show_Big(x,y,240,320,color,backcolor,p);
	}
	else
	{
		strlenth=(len-strlenth)/2;
		LCD_Show_Big(strlenth+x,y,240,320,color,backcolor,p);
	}
}  




