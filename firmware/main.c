#include <stdint.h>
#include <math.h>

#define _IO volatile

#define RCC_BASE      0x40021000UL
#define PWR_BASE      0x40007000UL
#define FLASH_R_BASE  0x40022000UL
#define GPIOA_BASE    0x48000000UL
#define USART2_BASE   0x40004400UL
#define TIM6_BASE     0x40001000UL
#define ADC1_BASE     0x50000000UL
#define ADC12_COMMON  0x50000300UL
#define DMA1_BASE     0x40020000UL
#define DMAMUX1_BASE  0x40020800UL

#define NVIC_ISER0    (*(_IO uint32_t *)0xE000E100UL)
#define DMA1_CH1_IRQn 11

#define RCC_CR         (*(_IO uint32_t *)(RCC_BASE + 0x00U))
#define RCC_CFGR       (*(_IO uint32_t *)(RCC_BASE + 0x08U))
#define RCC_PLLCFGR    (*(_IO uint32_t *)(RCC_BASE + 0x0CU))
#define RCC_AHB1ENR    (*(_IO uint32_t *)(RCC_BASE + 0x48U))
#define RCC_AHB2ENR    (*(_IO uint32_t *)(RCC_BASE + 0x4CU))
#define RCC_APB1ENR1   (*(_IO uint32_t *)(RCC_BASE + 0x58U))

#define RCC_CR_HSION   (1U << 8)
#define RCC_CR_HSIRDY  (1U << 10)
#define RCC_CR_PLLON   (1U << 24)
#define RCC_CR_PLLRDY  (1U << 25)

#define RCC_APB1ENR1_PWREN    (1U << 28)
#define RCC_APB1ENR1_TIM6EN   (1U << 4)
#define RCC_APB1ENR1_USART2EN (1U << 17)
#define RCC_AHB1ENR_DMA1EN    (1U << 0)
#define RCC_AHB1ENR_DMAMUX1EN (1U << 2)
#define RCC_AHB2ENR_GPIOAEN   (1U << 0)
#define RCC_AHB2ENR_ADC12EN   (1U << 13)

#define PWR_CR1        (*(_IO uint32_t *)(PWR_BASE + 0x00U))
#define PWR_CR5        (*(_IO uint32_t *)(PWR_BASE + 0x80U))
#define PWR_CR5_R1MODE (1U << 8)
#define FLASH_ACR      (*(_IO uint32_t *)(FLASH_R_BASE + 0x00U))
#define FLASH_ACR_PRFTEN (1U << 8)
#define FLASH_ACR_ICEN   (1U << 9)
#define FLASH_ACR_DCEN   (1U << 10)

#define GPIOA_MODER    (*(_IO uint32_t *)(GPIOA_BASE + 0x00U))
#define GPIOA_PUPDR    (*(_IO uint32_t *)(GPIOA_BASE + 0x0CU))
#define GPIOA_BSRR     (*(_IO uint32_t *)(GPIOA_BASE + 0x18U))
#define GPIOA_AFRL     (*(_IO uint32_t *)(GPIOA_BASE + 0x20U))

#define USART2_CR1     (*(_IO uint32_t *)(USART2_BASE + 0x00U))
#define USART2_BRR     (*(_IO uint32_t *)(USART2_BASE + 0x0CU))
#define USART2_ISR     (*(_IO uint32_t *)(USART2_BASE + 0x1CU))
#define USART2_TDR     (*(_IO uint32_t *)(USART2_BASE + 0x28U))
#define USART_CR1_UE   (1U << 0)
#define USART_CR1_TE   (1U << 3)
#define USART_ISR_TXE  (1U << 7)

#define TIM6_CR1       (*(_IO uint32_t *)(TIM6_BASE + 0x00U))
#define TIM6_CR2       (*(_IO uint32_t *)(TIM6_BASE + 0x04U))
#define TIM6_PSC       (*(_IO uint32_t *)(TIM6_BASE + 0x28U))
#define TIM6_ARR       (*(_IO uint32_t *)(TIM6_BASE + 0x2CU))

#define ADC1_ISR       (*(_IO uint32_t *)(ADC1_BASE + 0x00U))
#define ADC1_CR        (*(_IO uint32_t *)(ADC1_BASE + 0x08U))
#define ADC1_CFGR      (*(_IO uint32_t *)(ADC1_BASE + 0x0CU))
#define ADC1_SMPR1     (*(_IO uint32_t *)(ADC1_BASE + 0x14U))
#define ADC1_SQR1      (*(_IO uint32_t *)(ADC1_BASE + 0x30U))
#define ADC1_DR        (*(_IO uint32_t *)(ADC1_BASE + 0x40U))
#define ADC_CCR        (*(_IO uint32_t *)(ADC12_COMMON + 0x08U))

#define ADC_ISR_ADRDY  (1U << 0)
#define ADC_CR_ADEN    (1U << 0)
#define ADC_CR_ADSTART (1U << 2)
#define ADC_CR_ADCAL   (1U << 31)
#define ADC_CR_ADVREGEN (1U << 28)
#define ADC_CR_DEEPPWD (1U << 29)

#define DMA1_ISR       (*(_IO uint32_t *)(DMA1_BASE + 0x00U))
#define DMA1_IFCR      (*(_IO uint32_t *)(DMA1_BASE + 0x04U))
#define DMA1_CCR1      (*(_IO uint32_t *)(DMA1_BASE + 0x08U))
#define DMA1_CNDTR1    (*(_IO uint32_t *)(DMA1_BASE + 0x0CU))
#define DMA1_CPAR1     (*(_IO uint32_t *)(DMA1_BASE + 0x10U))
#define DMA1_CMAR1     (*(_IO uint32_t *)(DMA1_BASE + 0x14U))

#define DMA_ISR_TCIF1  (1U << 1)
#define DMA_ISR_HTIF1  (1U << 2)
#define DMA_IFCR_CTCIF1 (1U << 1)
#define DMA_IFCR_CHTIF1 (1U << 2)

#define DMA_CCR_EN     (1U << 0)
#define DMA_CCR_CIRC   (1U << 5)
#define DMA_CCR_MINC   (1U << 7)
#define DMA_CCR_HTIE   (1U << 2)
#define DMA_CCR_TCIE   (1U << 1)

#define DMAMUX1_C0CR   (*(_IO uint32_t *)(DMAMUX1_BASE + 0x00U))

#define F_REF_HZ          29120U
#define FS_HZ             2000000U
#define LUT_LEN           69U
#define WINDOW_N          2000U
#define DC_OFFSET_COUNTS  1365.0f
#define DMA_BUF_LEN       4000U
#define HALF_LEN          (DMA_BUF_LEN / 2U)

static uint16_t g_dma_buf[DMA_BUF_LEN];
static float    g_cos[LUT_LEN];
static float    g_sin[LUT_LEN];

static volatile uint32_t g_phase_idx;
static volatile float    g_i_acc;
static volatile float    g_q_acc;
static volatile uint32_t g_n_in_window;

static volatile uint32_t g_windows_total;
static volatile uint32_t g_windows_this_sec;
static volatile uint32_t g_last_half_tick;
static volatile uint32_t g_systick_ms;

static void clock_init_170MHz(void)
{
    RCC_CR |= RCC_CR_HSION;
    while (!(RCC_CR & RCC_CR_HSIRDY)) { }

    RCC_APB1ENR1 |= RCC_APB1ENR1_PWREN;
    (void)RCC_APB1ENR1;
    PWR_CR1 = (PWR_CR1 & ~(0x3U << 9)) | (0x1U << 9);
    PWR_CR5 &= ~PWR_CR5_R1MODE;

    FLASH_ACR = FLASH_ACR_PRFTEN | FLASH_ACR_ICEN | FLASH_ACR_DCEN | 4U;
    while ((FLASH_ACR & 0xFU) != 4U) { }

    RCC_PLLCFGR = (2U << 0) | (3U << 4) | (85U << 8) | (0U << 25) | (1U << 24);
    RCC_CR |= RCC_CR_PLLON;
    while (!(RCC_CR & RCC_CR_PLLRDY)) { }

    RCC_CFGR = (RCC_CFGR & ~0x3U) | 0x3U;
    while (((RCC_CFGR >> 2) & 0x3U) != 0x3U) { }
}

static void uart_init_2Mbaud(void)
{
    RCC_AHB2ENR  |= RCC_AHB2ENR_GPIOAEN;
    RCC_APB1ENR1 |= RCC_APB1ENR1_USART2EN;
    GPIOA_MODER = (GPIOA_MODER & ~(0x3U << (2 * 2))) | (0x2U << (2 * 2));
    GPIOA_AFRL  = (GPIOA_AFRL  & ~(0xFU << (2 * 4))) | (0x7U << (2 * 4));
    USART2_CR1 = 0;
    USART2_BRR = 85U;
    USART2_CR1 = USART_CR1_TE | USART_CR1_UE;
}

static inline void uart_putc(char c)
{
    while (!(USART2_ISR & USART_ISR_TXE)) { }
    USART2_TDR = (uint32_t)(uint8_t)c;
}

static void uart_puts(const char *s)
{
    while (*s) uart_putc(*s++);
}

static void uart_put_i32(int32_t v)
{
    char buf[12];
    int  i = 0;
    uint32_t u = (v < 0) ? (uint32_t)(-(int64_t)v) : (uint32_t)v;
    if (u == 0) { uart_putc('0'); return; }
    while (u) { buf[i++] = '0' + (u % 10U); u /= 10U; }
    if (v < 0) uart_putc('-');
    while (i--) uart_putc(buf[i]);
}

static void uart_put_u32(uint32_t v)
{
    char buf[12];
    int  i = 0;
    if (v == 0) { uart_putc('0'); return; }
    while (v) { buf[i++] = '0' + (v % 10U); v /= 10U; }
    while (i--) uart_putc(buf[i]);
}

static void delay_cycles(volatile uint32_t n)
{
    while (n--) { __asm volatile("nop"); }
}

static void adc_init(void)
{
    RCC_AHB2ENR |= RCC_AHB2ENR_GPIOAEN | RCC_AHB2ENR_ADC12EN;
    GPIOA_MODER  = GPIOA_MODER | (0x3U << (0 * 2));
    GPIOA_PUPDR  = GPIOA_PUPDR & ~(0x3U << (0 * 2));

    ADC_CCR = (ADC_CCR & ~(0x3U << 16)) | (0x3U << 16);

    ADC1_CR &= ~ADC_CR_DEEPPWD;
    ADC1_CR |= ADC_CR_ADVREGEN;
    delay_cycles(4000);

    ADC1_CR |= ADC_CR_ADCAL;
    while (ADC1_CR & ADC_CR_ADCAL) { }

    delay_cycles(170000);

    ADC1_ISR = ADC_ISR_ADRDY;
    ADC1_CR |= ADC_CR_ADEN;
    while (!(ADC1_ISR & ADC_ISR_ADRDY)) { }
    ADC1_ISR = ADC_ISR_ADRDY;

    ADC1_CFGR = (1U << 10) | (13U << 5) | (1U << 1) | (1U << 0);
    ADC1_SMPR1 = 0;
    ADC1_SQR1  = (1U << 6);
}

static void dma_init_circular(void)
{
    RCC_AHB1ENR |= RCC_AHB1ENR_DMA1EN | RCC_AHB1ENR_DMAMUX1EN;
    DMAMUX1_C0CR = 5U;

    DMA1_CCR1   = 0;
    DMA1_CPAR1  = (uint32_t)&ADC1_DR;
    DMA1_CMAR1  = (uint32_t)g_dma_buf;
    DMA1_CNDTR1 = DMA_BUF_LEN;

    DMA1_CCR1 = (1U << 10) | (1U << 8) | DMA_CCR_MINC
              | DMA_CCR_CIRC | DMA_CCR_HTIE | DMA_CCR_TCIE;

    NVIC_ISER0 = (1U << DMA1_CH1_IRQn);

    DMA1_CCR1 |= DMA_CCR_EN;
}

static void tim6_init_2MHz(void)
{
    RCC_APB1ENR1 |= RCC_APB1ENR1_TIM6EN;
    TIM6_PSC = 0;
    TIM6_ARR = 84U;
    TIM6_CR2 = (0x2U << 4);
    TIM6_CR1 = 1U;
}

static void lut_init(void)
{
    const float two_pi_over_len = 6.2831853f / (float)LUT_LEN;
    for (uint32_t k = 0; k < LUT_LEN; ++k) {
        float a = two_pi_over_len * (float)k;
        g_cos[k] = cosf(a);
        g_sin[k] = sinf(a);
    }
}

static void demod_block(const uint16_t *p, uint32_t n)
{
    uint32_t idx = g_phase_idx;
    float    i_a = g_i_acc;
    float    q_a = g_q_acc;
    uint32_t k   = g_n_in_window;

    for (uint32_t s = 0; s < n; ++s) {
        float x = (float)p[s] - DC_OFFSET_COUNTS;
        i_a += x * g_cos[idx];
        q_a += x * g_sin[idx];
        idx = (idx + 1U) % LUT_LEN;
        ++k;
        if (k >= WINDOW_N) {
            float I = i_a / (float)WINDOW_N;
            float Q = q_a / (float)WINDOW_N;
            float mag   = sqrtf(I * I + Q * Q);
            float phase = atan2f(Q, I);

            uart_puts("M:");
            uart_put_i32((int32_t)(mag * 1000.0f));
            uart_puts(",P:");
            uart_put_i32((int32_t)(phase * 1000.0f));
            uart_puts("\r\n");

            i_a = 0.0f;
            q_a = 0.0f;
            k   = 0;
            ++g_windows_total;
            ++g_windows_this_sec;
        }
    }

    g_phase_idx    = idx;
    g_i_acc        = i_a;
    g_q_acc        = q_a;
    g_n_in_window  = k;
    g_last_half_tick = g_systick_ms;
}

void DMA1_Channel1_IRQHandler(void)
{
    uint32_t isr = DMA1_ISR;
    if (isr & DMA_ISR_HTIF1) {
        DMA1_IFCR = DMA_IFCR_CHTIF1;
        demod_block(&g_dma_buf[0], HALF_LEN);
    }
    if (isr & DMA_ISR_TCIF1) {
        DMA1_IFCR = DMA_IFCR_CTCIF1;
        demod_block(&g_dma_buf[HALF_LEN], HALF_LEN);
    }
}

#define SYST_CSR  (*(_IO uint32_t *)0xE000E010UL)
#define SYST_RVR  (*(_IO uint32_t *)0xE000E014UL)
#define SYST_CVR  (*(_IO uint32_t *)0xE000E018UL)

static void systick_init_1kHz(void)
{
    SYST_RVR = 170000U - 1U;
    SYST_CVR = 0U;
    SYST_CSR = 0x7U;
}

void SysTick_Handler(void)
{
    ++g_systick_ms;
    static uint32_t last_hb = 0;
    if (g_systick_ms - last_hb >= 1000U) {
        last_hb = g_systick_ms;
        uint32_t wps = g_windows_this_sec;
        g_windows_this_sec = 0;
        uart_puts("HB:");
        uart_put_u32(wps);
        uart_puts("\r\n");
    }
    if ((g_systick_ms - g_last_half_tick) > 100U) {
        static uint32_t last_err = 0;
        if (g_systick_ms - last_err > 1000U) {
            last_err = g_systick_ms;
            uart_puts("ERR:stall\r\n");
        }
    }
}

int main(void)
{
    clock_init_170MHz();
    uart_init_2Mbaud();
    uart_puts("\r\n# g474 IQ demod fref=29120 fs=2M N=2000\r\n");
    uart_puts("# fields: M:<mag_x1000>,P:<phase_x1000_rad>\r\n");

    lut_init();
    adc_init();
    dma_init_circular();

    GPIOA_MODER = (GPIOA_MODER & ~(0x3U << (5 * 2))) | (0x1U << (5 * 2));

    ADC1_CR |= ADC_CR_ADSTART;
    tim6_init_2MHz();
    systick_init_1kHz();

    for (;;) {
        __asm volatile("wfi");
    }
}
