#ifndef __LCD_H__
#define __LCD_H__

#include "stm32f4xx.h"
#define LCD_USER_FSMC 0  //是否使用FSMC 标志 1使用 0不使用
//LCD重要参数集
typedef struct  
{										    
	u16 width;			//LCD 宽度
	u16 height;			//LCD 高度
	u16 type;				//LCD主控型号
}_lcd_dev; 
extern _lcd_dev lcddev;	//管理LCD重要参数

//LCD地址结构体
typedef struct
{
	u16 CMD;       //命令
	u16 Parameter; //数据
} LCD_TypeDef;
//使用NOR/SRAM的 Bank1.sector4,地址位HADDR[27,26]=11 A6作为数据命令区分线 
//注意设置时STM32内部会右移一位对其! 111 1110=0X7E			    
#define LCD_BASE        ((u32)(0x60000000 | 0x6001FFFE))
#define LCD             ((LCD_TypeDef *) LCD_BASE)



//扫描方向定义
#define L2R_U2D  0 //从左到右,从上到下
#define L2R_D2U  1 //从左到右,从下到上
#define R2L_U2D  2 //从右到左,从上到下
#define R2L_D2U  3 //从右到左,从下到上

#define U2D_L2R  4 //从上到下,从左到右
#define U2D_R2L  5 //从上到下,从右到左
#define D2U_L2R  6 //从下到上,从左到右
#define D2U_R2L  7 //从下到上,从右到左	 


//画笔颜色
#define WHITE         	 0xFFFF
#define BLACK         	 0x0000	  
#define BLUE         		 0x001F  
#define BRED             0XF81F
#define GRED 						 0XFFE0
#define GBLUE						 0X07FF
#define RED           	 0xF800
#define MAGENTA       	 0xF81F
#define GREEN         	 0x07E0
#define CYAN          	 0x7FFF
#define YELLOW        	 0xFFE0
#define BROWN 			 0XBC40 //棕色
#define BRRED 			 0XFC07 //棕红色
#define GRAY  			 0X8430 //灰色
//GUI颜色

#define DARKBLUE      	 0X01CF	//深蓝色
#define LIGHTBLUE      	 0X7D7C	//浅蓝色  
#define GRAYBLUE       	 0X5458 //灰蓝色
//以上三色为PANEL的颜色 
 
#define LIGHTGREEN     	 0X841F //浅绿色
//#define LIGHTGRAY        0XEF5B //浅灰色(PANNEL)
#define LGRAY 			 0XC618 //浅灰色(PANNEL),窗体背景色

#define LGRAYBLUE        0XA651 //浅灰蓝色(中间层颜色)
#define LBBLUE           0X2B12 //浅棕蓝色(选择条目的反色)


#define RGB(r,g,b)   ( ((r>>3)<<11)|((g>>2)<<5)|(b>>3))
//窗口坐标  
#define  WINDOW_X			10		//窗口坐标
#define  WINDOW_Y			100		//

#define  WINDOW_W			220		//宽度
#define  WINDOW_H			100		//高度


void lcd_init(void);
void lcd_draw_point(u16 xpos,u16 ypos,u16 color);
void lcd_clear(u16 color);
void LCD_Show_Char(u16 x,u16 y,u8 num,u16 color,u16 backcolor);//显示一个字符
void LCD_Show_String(u16 x,u16 y,u16 width,u16 height,u16 color,u16 backcolor,u8 *p);//显示字符串
void LCD_Show_hanzi(u16 x,u16 y,u8 num,u16 color,u16 backcolor);//显示一个汉字
void show_pic_rgb565(u32 x, u32 y,u32 x1,  u32 y1,  const unsigned char *dat); //显示图片
void LCD_Display_Dir(u8 mode);
void LCD_Scan_Dir(u8 dir);
void lcd_fill(u16 sx, u16 sy, u16 ex, u16 ey, u16 color); //LCD填充区域颜色
void lcd_draw_level_line(u16 x,u16 y,u16 len,u32 color);//画水平直线
void lcd_draw_vertical_line(u16 x,u16 y,u16 len,u32 color);//画垂直直线
void lcd_draw_retangle(u16 x,u16 y,u16 width,u16 hight,u16 color1,u16 color2,u8 flag); //画矩形
void lcd_draw_textbox(u16 x, u16 y, u16 w, u16 h, u8 *p);//显示按钮
void lcd_user_interface(u8 *p_name); // 显示窗口

void LCD_Draw_Line(u16 x1, u16 y1, u16 x2, u16 y2,u16 color); //画任意角度的直线
void LCD_Draw_Rectangle(u16 x1, u16 y1, u16 x2, u16 y2,u16 color); //画矩形
void lcd_fill_color(u16 x1,u16 y1,u16 x2,u16 y2,u16 color); //填充区域颜色
void draw_circle(u32 xc, u32 yc, u32 r, u32 color, u8 fill);//画圆

void LCD_Show_Nummber(u16 x,u16 y,u32 num,u8 len, u16 color,u16 backcolor);//显示数字
void LCD_ShowHZ(u16 x,u16 y,u8 *num,u16 color,u16 backcolor);//从字库中显示一个汉字
void LCD_Show(u16 x,u16 y,u16 width,u16 height,u16 color,u16 backcolor,u8 *p);//显示字符和汉字

void LCD_Show_Picture(u16 x, u16 y,u16 xvl,u16 yvl,u32 addr);
void LCD_Show_Char_Flash(u16 x,u16 y,u8 num,u16 color,u16 backcolor);
void show_pic(u32 x, u32 y,u32 x1,  u32 y1,  const unsigned char *dat);
void LCD_Show_Big(u16 x,u16 y,u16 width,u16 height,u16 color,u16 backcolor,u8 *p);
void lcd_show_one_char (u16 x,u16 y,u16 color);
void LCD_Show_Mid_Big(u16 x,u16 y,u8 len,u16 color,u16 backcolor,u8 *p);
void LCD_Show_Mid(u16 x,u16 y,u8 len,u16 color,u16 backcolor,u8 *p);

void lcd_port_init (void);
void fsmc_lcd_init(void);
void LCD_Write_CMD(u16 cmd);
void LCD_Write_Parameter(u16 data);
void LCD_Write_Reg(vu16 Reg, vu16 Reg_Value);
u16 LCD_Read_Reg(vu16 Reg);
#endif
