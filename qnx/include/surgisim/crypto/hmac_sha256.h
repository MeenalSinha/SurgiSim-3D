#ifndef SURGISIM_CRYPTO_HMAC_SHA256_H
#define SURGISIM_CRYPTO_HMAC_SHA256_H

#include <stddef.h>
#include <stdint.h>
#include <stdbool.h>
#include "surgisim/crypto/sha256.h"
#include "surgisim/status/status_codes.h"

#ifdef __cplusplus
extern "C" {
#endif

#define SURGISIM_HMAC_MIN_KEY_BYTES 32U
#define SURGISIM_HMAC_DIGEST_BYTES  SURGISIM_SHA256_DIGEST_BYTES

surgisim_status_t surgisim_hmac_sha256(
    const uint8_t *key,
    size_t key_len,
    const uint8_t *data,
    size_t data_len,
    uint8_t out_mac[SURGISIM_HMAC_DIGEST_BYTES]
);

bool surgisim_hmac_sha256_verify(
    const uint8_t *key,
    size_t key_len,
    const uint8_t *data,
    size_t data_len,
    const uint8_t expected_mac[SURGISIM_HMAC_DIGEST_BYTES]
);

#ifdef __cplusplus
}
#endif

#endif /* SURGISIM_CRYPTO_HMAC_SHA256_H */
