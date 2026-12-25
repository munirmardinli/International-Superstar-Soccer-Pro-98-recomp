/* Loader for the game module, executable side. */
#ifndef ISS_MODULO_CARREGADOR_H
#define ISS_MODULO_CARREGADOR_H

#include "iss_modulo.h"

#ifdef __cplusplus
extern "C" {
#endif

const IssModuloApi *iss_modulo_api_atual(void);
const IssModuloApi *iss_modulo_carregar(void);

#ifdef __cplusplus
}
#endif

#endif
