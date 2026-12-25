/* Fake game module for the self-test. No game code.
 * game_is_function_entry(i) returns the low 32 bits of runtime symbol i.
 * game_text_native_ok(v) calls psx_mult_latency_u(v). */
#include <stdint.h>
#include "iss_modulo.h"

struct CPUState;

#define X(nome) extern char nome[];
ISS_MODULO_DADOS(X)
#undef X
#define X(nome) extern void nome(void);
ISS_MODULO_FUNCOES(X)
#undef X

extern uint32_t iss_autoteste_chama(uint32_t v);

int psx_game_is_function_entry(uint32_t i)
{
 uint32_t n = 0;
#define X(nome) if (i == n++) return (int)(uint32_t)(uintptr_t)&nome;
 ISS_MODULO_DADOS(X)
 ISS_MODULO_FUNCOES(X)
#undef X
 return -1;
}

int psx_game_text_native_ok(uint32_t addr) { return (int)iss_autoteste_chama(addr); }
int psx_game_text_native_ok_full(uint32_t addr) { return (int)(addr ^ 0x155D0001u); }
int psx_game_address_in_text(uint32_t addr) { return (int)(addr + 7u); }
int psx_dispatch_game_compiled(struct CPUState *cpu, uint32_t addr) { (void)cpu; return (int)(addr >> 1); }
