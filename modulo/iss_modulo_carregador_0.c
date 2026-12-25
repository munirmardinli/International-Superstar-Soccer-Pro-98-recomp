/* The runtime treats this file as generated game C when ISS_GAME_MODULE is on,
 * and only accepts a generated source that names psx_native_span.h in the first
 * bytes. The name stays in this comment: including the header would declare the
 * runtime symbols with their real types, and this file takes their addresses as
 * char arrays on purpose. The generated C itself lives in the module. */
#include "iss_modulo_carregador.h"

#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include <SDL3/SDL.h>

#ifndef ISS_MODULO_ABI_RUNTIME
#error "ISS_MODULO_ABI_RUNTIME is set by CMakeLists.txt"
#endif

#if defined(_WIN32)
# define ISS_MODULO_ARQUIVO "isspro_jogo.dll"
#else
# define ISS_MODULO_ARQUIVO "isspro_jogo.so"
#endif

#define X(nome) extern char nome[];
ISS_MODULO_DADOS(X)
#undef X
#define X(nome) extern void nome(void);
ISS_MODULO_FUNCOES(X)
#undef X

#define X(nome) (void *)nome,
static void *const s_enderecos[] = {
 ISS_MODULO_DADOS(X)
 ISS_MODULO_FUNCOES(X)
};
#undef X

static _Atomic(const IssModuloApi *) s_api;
static atomic_flag s_trava = ATOMIC_FLAG_INIT;

const IssModuloApi *iss_modulo_api_atual(void)
{
 return atomic_load_explicit(&s_api, memory_order_acquire);
}

static void encerrar(const char *motivo, const char *caminho)
{
 const char *sem_janela = SDL_getenv("ISS_MODULO_AUTOTESTE");
 if (!sem_janela) sem_janela = SDL_getenv("ISS_MODULO_VERIFICA");
 char msg[1536];
 snprintf(msg, sizeof msg,
 "%s\n\n%s\n\n"
 "Run the installer again (install.sh) to prepare the game.",
 motivo, caminho ? caminho : "");
 fprintf(stderr, "ISS Pro 98 Recomp: %s\n", msg);
 fflush(stderr);
 if (!SDL_getenv("PSX_HEADLESS") && !sem_janela)
 SDL_ShowSimpleMessageBox(SDL_MESSAGEBOX_ERROR, "ISS Pro 98 Recomp", msg, NULL);
 exit(3);
}

const IssModuloApi *iss_modulo_carregar(void)
{
 while (atomic_flag_test_and_set_explicit(&s_trava, memory_order_acquire))
 SDL_Delay(1);
 const IssModuloApi *a = atomic_load_explicit(&s_api, memory_order_acquire);
 if (a) {
 atomic_flag_clear_explicit(&s_trava, memory_order_release);
 return a;
 }

 char caminho[4096];
 const char *forcado = SDL_getenv("ISS_MODULO");
 const char *base = SDL_GetBasePath();
 if (forcado && *forcado) snprintf(caminho, sizeof caminho, "%s", forcado);
 else snprintf(caminho, sizeof caminho, "%s%s", base ? base : "", ISS_MODULO_ARQUIVO);

 SDL_SharedObject *lib = SDL_LoadObject(caminho);
 if (!lib) {
 char motivo[768];
 snprintf(motivo, sizeof motivo,
 "The game code is not prepared on this computer yet (could not open %s).",
 SDL_GetError());
 encerrar(motivo, caminho);
 }
 IssModuloApi *m = (IssModuloApi *)SDL_LoadFunction(lib, "iss_modulo_api");
 const uint32_t n = (uint32_t)(sizeof s_enderecos / sizeof s_enderecos[0]);
 if (!m || m->versao != ISS_MODULO_VERSAO || m->n_simbolos != n || !m->abi ||
 strcmp(m->abi, ISS_MODULO_ABI_RUNTIME) != 0) {
 encerrar("The game code was prepared for another version of this program.", caminho);
 }
 for (uint32_t i = 0; i < n; i++)
 *m->simbolos[i] = s_enderecos[i];

 atomic_store_explicit(&s_api, m, memory_order_release);
 atomic_flag_clear_explicit(&s_trava, memory_order_release);
 return m;
}

typedef uint32_t (*IssLatenciaFn)(uint32_t rs);

__attribute__((constructor)) static void iss_modulo_autoteste(void)
{
 const char *v = SDL_getenv("ISS_MODULO_AUTOTESTE");
 if (!v || !*v) return;
 const IssModuloApi *m = iss_modulo_carregar();
 const uint32_t n = (uint32_t)(sizeof s_enderecos / sizeof s_enderecos[0]);
 int erros = 0;
 for (uint32_t i = 0; i < n; i++) {
 const uint32_t visto = (uint32_t)m->game_is_function_entry(i);
 const uint32_t certo = (uint32_t)(uintptr_t)s_enderecos[i];
 if (visto != certo) {
 fprintf(stderr, "ISS_MODULO_AUTOTESTE: symbol %u wrong (%08x, expected %08x)\n", i, visto, certo);
 erros++;
 }
 }
 static const uint32_t k_valores[] = { 0u, 1u, 0x7FFu, 0x800u, 0xFFFFFu, 0x100000u, 0xFFFFFFFFu };
 for (unsigned i = 0; i < sizeof k_valores / sizeof k_valores[0]; i++) {
 if ((uint32_t)m->game_text_native_ok(k_valores[i]) !=
 ((IssLatenciaFn)(void *)psx_mult_latency_u)(k_valores[i])) {
 fprintf(stderr, "ISS_MODULO_AUTOTESTE: call wrong for %08x\n", k_valores[i]);
 erros++;
 }
 }
 if (m->game_address_in_text(35u) != 42 || m->dispatch_game_compiled(NULL, 84u) != 42 ||
 (uint32_t)m->game_text_native_ok_full(1u) != 0x155D0000u) {
 fprintf(stderr, "ISS_MODULO_AUTOTESTE: module functions answered wrong\n");
 erros++;
 }
 printf(erros ? "ISS_MODULO_AUTOTESTE FALHOU (%d)\n" : "ISS_MODULO_AUTOTESTE OK (%u symbols)\n",
 erros ? erros : (int)n);
 fflush(stdout);
 exit(erros ? 4 : 0);
}
