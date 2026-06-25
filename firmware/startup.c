#include <stdint.h>

extern uint32_t _sidata, _sdata, _edata, _sbss, _ebss, _estack;
extern int main(void);

void Reset_Handler(void)
{

    *(volatile uint32_t *)0xE000ED88UL |= (0xFU << 20);
    __asm volatile("dsb" ::: "memory");
    __asm volatile("isb" ::: "memory");

    uint32_t *src = &_sidata;
    uint32_t *dst = &_sdata;
    while (dst < &_edata) *dst++ = *src++;
    dst = &_sbss;
    while (dst < &_ebss) *dst++ = 0;
    main();
    for (;;);
}

void Default_Handler(void) { for (;;); }

#define ALIAS __attribute__((weak, alias("Default_Handler")))
void NMI_Handler(void)               ALIAS;
void HardFault_Handler(void)         ALIAS;
void MemManage_Handler(void)         ALIAS;
void BusFault_Handler(void)          ALIAS;
void UsageFault_Handler(void)        ALIAS;
void SVC_Handler(void)               ALIAS;
void DebugMon_Handler(void)          ALIAS;
void PendSV_Handler(void)            ALIAS;
void SysTick_Handler(void)           ALIAS;
void DMA1_Channel1_IRQHandler(void)  ALIAS;

__attribute__((section(".isr_vector"), used))
void (*const g_vectors[])(void) = {
    (void (*)(void))(&_estack),
    Reset_Handler,
    NMI_Handler,
    HardFault_Handler,
    MemManage_Handler,
    BusFault_Handler,
    UsageFault_Handler,
    0, 0, 0, 0,
    SVC_Handler,
    DebugMon_Handler,
    0,
    PendSV_Handler,
    SysTick_Handler,

    0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
    DMA1_Channel1_IRQHandler,
};
