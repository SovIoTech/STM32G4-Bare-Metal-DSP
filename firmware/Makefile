TARGET   := g474_capture
BUILD    := build

CC       := arm-none-eabi-gcc
OBJCOPY  := arm-none-eabi-objcopy
SIZE     := arm-none-eabi-size

MCU_FLAGS := -mcpu=cortex-m4 -mthumb -mfpu=fpv4-sp-d16 -mfloat-abi=hard
CFLAGS   := $(MCU_FLAGS) -std=c11 -Wall -Wextra -O2 -g3 \
            -ffunction-sections -fdata-sections \
            -fno-common -fno-builtin
LDFLAGS  := $(MCU_FLAGS) -T linker.ld -nostartfiles \
            -Wl,--gc-sections -Wl,-Map=$(BUILD)/$(TARGET).map \
            --specs=nano.specs --specs=nosys.specs

SRCS := startup.c main.c
OBJS := $(addprefix $(BUILD)/,$(SRCS:.c=.o))

all: $(BUILD)/$(TARGET).elf $(BUILD)/$(TARGET).bin $(BUILD)/$(TARGET).hex

$(BUILD):
	-mkdir $(BUILD)

$(BUILD)/%.o: %.c | $(BUILD)
	$(CC) $(CFLAGS) -c $< -o $@

$(BUILD)/$(TARGET).elf: $(OBJS)
	$(CC) $(OBJS) $(LDFLAGS) -lm -o $@
	$(SIZE) $@

$(BUILD)/$(TARGET).bin: $(BUILD)/$(TARGET).elf
	$(OBJCOPY) -O binary $< $@

$(BUILD)/$(TARGET).hex: $(BUILD)/$(TARGET).elf
	$(OBJCOPY) -O ihex $< $@

flash: $(BUILD)/$(TARGET).elf
	openocd -f interface/stlink.cfg -f target/stm32g4x.cfg \
	  -c "program $< verify reset exit"

erase:
	openocd -f interface/stlink.cfg -f target/stm32g4x.cfg \
	  -c "init; reset halt; stm32l4x mass_erase 0; exit"

clean:
	-@cmd /c "if exist $(BUILD) rmdir /s /q $(BUILD)"

.PHONY: all flash erase clean
