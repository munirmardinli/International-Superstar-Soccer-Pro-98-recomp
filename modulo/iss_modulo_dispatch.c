/* Executable side of the game-module boundary.
 * With ISS_GAME_MODULE=ON this file replaces the generated dispatch.
 * The module is loaded on the first call, so the launcher can open before
 * the player's disc has been translated. */
#include "iss_modulo.h"
#include "iss_modulo_carregador.h"

#include <stdio.h>
#include <stdlib.h>

/* The generated dispatch sets g_psx_cps_mode from a constructor. tcc ignores
 * constructors, and a constructor in the module would run before the
 * executable fills the pointers. CPS is on unless PSX_CPS=0, so the bridge
 * sets the same mark. */
extern int g_psx_cps_mode;
__attribute__((constructor)) static void iss_modulo_marca_cps(void) { g_psx_cps_mode = 1; }

static const IssModuloApi *api(void)
{
 const IssModuloApi *a = iss_modulo_api_atual();
 return a ? a : iss_modulo_carregar();
}

extern uint8_t *g_psx_ram;
extern uint32_t g_psx_ram_mask;

static uint32_t crc32_ram(void)
{
 static uint32_t tab[256];
 if (!tab[1]) {
 for (uint32_t i = 0; i < 256; i++) {
 uint32_t c = i;
 for (int k = 0; k < 8; k++) c = (c >> 1) ^ (0xEDB88320u & (0u - (c & 1u)));
 tab[i] = c;
 }
 }
 uint32_t c = 0xFFFFFFFFu;
 const uint8_t *p = g_psx_ram;
 const uint32_t n = g_psx_ram_mask + 1u;
 for (uint32_t i = 0; p && i < n; i++) c = tab[(c ^ p[i]) & 0xFFu] ^ (c >> 8);
 return ~c;
}

static uint64_t s_verifica_n, s_verifica_ate;
static int s_verifica_lido;

static void verifica(void)
{
 if (!s_verifica_lido) {
 const char *v = getenv("ISS_MODULO_VERIFICA");
 s_verifica_ate = v ? strtoull(v, NULL, 10) : 0;
 s_verifica_lido = 1;
 }
 if (s_verifica_ate && ++s_verifica_n >= s_verifica_ate) {
 const char *arq = getenv("ISS_MODULO_VERIFICA_ARQ");
 uint32_t ram = crc32_ram();
 FILE *f = (arq && arq[0]) ? fopen(arq, "w") : NULL;
 if (f) {
 fprintf(f, "ISS_MODULO_VERIFICA OK (%llu calls, RAM %08x)\n",
 (unsigned long long)s_verifica_n, ram);
 fclose(f);
 }
 printf("ISS_MODULO_VERIFICA OK (%llu calls, RAM %08x)\n",
 (unsigned long long)s_verifica_n, ram);
 fflush(stdout);
 _Exit(0);
 }
}

int psx_dispatch_game_compiled(struct CPUState *cpu, uint32_t addr)
{
 if (!s_verifica_lido || s_verifica_ate) verifica();
 return api()->dispatch_game_compiled(cpu, addr);
}

int psx_game_address_in_text(uint32_t addr)
{
 return api()->game_address_in_text(addr);
}

int psx_game_is_function_entry(uint32_t addr)
{
 return api()->game_is_function_entry(addr);
}

int psx_game_text_native_ok(uint32_t addr)
{
 return api()->game_text_native_ok(addr);
}

int psx_game_text_native_ok_full(uint32_t addr)
{
 return api()->game_text_native_ok_full(addr);
}
