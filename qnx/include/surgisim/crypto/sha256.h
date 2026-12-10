#ifndef SURGISIM_CRYPTO_SHA256_H
#define SURGISIM_CRYPTO_SHA256_H

#include <stddef.h>
#include <stdint.h>
#include "surgisim/status/status_codes.h"

#ifdef __cplusplus
extern "C" {
#endif

#define SURGISIM_SHA256_DIGEST_BYTES 32U
#define SURGISIM_SHA256_HEX_LEN      65U

typedef struct {
    uint32_t state[8];
    uint64_t bitlen;
    uint8_t  data[64];
    size_t   datalen;
} surgisim_sha256_ctx_t;

void surgisim_sha256_init(surgisim_sha256_ctx_t *ctx);
void surgisim_sha256_update(surgisim_sha256_ctx_t *ctx, const uint8_t *data, size_t len);
void surgisim_sha256_final(surgisim_sha256_ctx_t *ctx, uint8_t out_digest[SURGISIM_SHA256_DIGEST_BYTES]);

surgisim_status_t surgisim_sha256_hex(
    const uint8_t *data,
    size_t len,
    char out_hex[SURGISIM_SHA256_HEX_LEN]
);

#ifdef __cplusplus
}
#endif

#endif /* SURGISIM_CRYPTO_SHA256_H */
