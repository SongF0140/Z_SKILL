/* Emulation only. No board startup and no initialized RAM. */
ENTRY(reset)
MEMORY {
  FLASH (rx) : ORIGIN = 0x08000000, LENGTH = 64K
  RAM (rw)   : ORIGIN = 0x20000000, LENGTH = 20K
}
_stack = ORIGIN(RAM) + LENGTH(RAM);
SECTIONS {
  .text : { KEEP(*(.vectors)) *(.text*) *(.rodata*) } > FLASH
  .ARM.exidx : { *(.ARM.exidx*) } > FLASH
  .data : { *(.data*) } > RAM AT>FLASH
  .bss (NOLOAD) : { . = ALIGN(4); _bss = .; *(.bss*) *(COMMON) . = ALIGN(4); _end = .; } > RAM
  ASSERT(SIZEOF(.data) == 0, "supply a real startup before using initialized RAM")
  ASSERT(_end + 2048 <= _stack, "reference stack reserve exhausted")
}
