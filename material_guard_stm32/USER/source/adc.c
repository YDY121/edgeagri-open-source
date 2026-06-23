#include "adc.h"
#include "tim6.h"
/*
函数功能:初始化ADC1
返回值:无
参数:无
备注:ADC1_CH3    PA3
*/
void adc1_ch3_init(void)
{
	GPIO_InitTypeDef GPIO_InitStructure;

	ADC_CommonInitTypeDef ADC_CommonInitStructure;

	ADC_InitTypeDef ADC_InitStructure;

	RCC_AHB1PeriphClockCmd(RCC_AHB1Periph_GPIOA,ENABLE);//使能GPIOA时钟

	RCC_APB2PeriphClockCmd(RCC_APB2Periph_ADC1,ENABLE);//使能ADC时钟

	/*初始化ADC1通道3 的IO口*/

	GPIO_InitStructure.GPIO_Mode = GPIO_Mode_AN;/*模拟输入*/

	GPIO_InitStructure.GPIO_Pin = GPIO_Pin_3;/*通道3*/

	GPIO_InitStructure.GPIO_PuPd = GPIO_PuPd_NOPULL;/*不带上下拉*/

	GPIO_Init(GPIOA,&GPIO_InitStructure);/*初始化*/

	/*通用控制寄存器的配置*/

	ADC_CommonInitStructure.ADC_DMAAccessMode = ADC_DMAAccessMode_Disabled;/*DMA失能*/

	ADC_CommonInitStructure.ADC_Mode = ADC_Mode_Independent;/*独立模式*/

	ADC_CommonInitStructure.ADC_Prescaler = ADC_Prescaler_Div4;/*APB2的4分频 即84/4=21M*/

	ADC_CommonInitStructure.ADC_TwoSamplingDelay = ADC_TwoSamplingDelay_5Cycles;/*两个采样阶段的延时5个时钟*/

	ADC_CommonInit(&ADC_CommonInitStructure);/*初始化*/

	/*初始化ADC1*/

	ADC_InitStructure.ADC_Resolution = ADC_Resolution_12b;/*12位模式*/

	ADC_InitStructure.ADC_ScanConvMode = DISABLE;/*非扫描模式*/

	ADC_InitStructure.ADC_ContinuousConvMode = DISABLE;/*关闭连续转换*/

	ADC_InitStructure.ADC_ExternalTrigConvEdge = ADC_ExternalTrigConvEdge_None;/*禁止触发检测 使用软件触发*/

	ADC_InitStructure.ADC_DataAlign = ADC_DataAlign_Right;/*右对齐*/

	ADC_InitStructure.ADC_NbrOfConversion = 1;/*只使用1通道 规则通为1*/

	ADC_Init(ADC1,&ADC_InitStructure);/*初始化*/

	ADC_Cmd(ADC1,ENABLE);/*开启ADC*/
}
/*
函数功能:获得adc的值
返回值:u32 value
参数:无
*/
u32 get_adc1_ch3_value(void)
{
	ADC_RegularChannelConfig(ADC1,ADC_Channel_3,1,ADC_SampleTime_480Cycles);/*设置规则通道3 一个序列 采样时间 */

	ADC_SoftwareStartConv(ADC1);/*启动软件转换*/

	while(!ADC_GetFlagStatus(ADC1,ADC_FLAG_EOC));/*等待转换结束*/

	return ADC_GetConversionValue(ADC1);/*读取转换结果*/
}
/*
函数功能:获得平均值
返回值:u32 value
参数:无
*/
u32 get_adc1_ch3_average_value(void)
{
	u32 value=0;
	u8 i=0;
	for(i=0;i<10;i++)
	{
		value+=get_adc1_ch3_value();
	}
	
	return value/10;//返回值
}


