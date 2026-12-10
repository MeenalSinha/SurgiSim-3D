#include "surgisim/crypto/hmac_sha256.h"
#include <string.h>

surgisim_status_t surgisim_hmac_sha256(
    const uint8_t *key,
    size_t key_len,
    const uint8_t *data,
    size_t data_len,
    uint8_t out_mac[SURGISIM_HMAC_DIGEST_BYTES]
) {
    uint8_t k_block[64];
    uint8_t k_ipad[64];
    uint8_t k_opad[64];
    uint8_t inner_hash[SURGISIM_SHA256_DIGEST_BYTES];
    surgisim_sha256_ctx_t ctx;
    size_t i;

    if (key == NULL || out_mac == NULL || key_len < SURGISIM_HMAC_MIN_KEY_BYTES) {
        return SURGISIM_ERR_CONFIG_INVALID;
    }
    if (data == NULL && data_len > 0U) {
        return SURGISIM_ERR_INVALID_ARG;
    }

    memset(k_block, 0, sizeof(k_block));
    if (key_len > 64U) {
        surgisim_sha256_init(&ctx);
        surgisim_sha256_update(&ctx, key, key_len);
        surgisim_sha256_final(&ctx, k_block);
    } else {
        memcpy(k_block, key, key_len);
    }

    for (i = 0U; i < 64U; i++) {
        k_ipad[i] = (uint8_t)(k_block[i] ^ 0x36U);
        k_opad[i] = (uint8_t)(k_block[i] ^ 0x5CU);
    }

    surgisim_sha256_init(&ctx);
    surgisim_sha256_update(&ctx, k_ipad, sizeof(k_ipad));
    if (data_len > 0U) {
        surgisim_sha256_update(&ctx, data, data_len);
    }
    surgisim_sha256_final(&ctx, inner_hash);

    surgisim_sha256_init(&ctx);
    surgisim_sha256_update(&ctx, k_opad, sizeof(k_opad));
    surgisim_sha256_update(&ctx, inner_hash, sizeof(inner_hash));
    surgisim_sha256_final(&ctx, out_mac);

    /* Zeroize sensitive key buffers */
    memset(k_block, 0, sizeof(k_block));
    memset(k_ipad, 0, sizeof(k_ipad));
    memset(k_opad, 0, sizeof(k_opad));
    memset(inner_hash, 0, sizeof(inner_hash));
    return SURGISIM_OK;
}

bool surgisim_hmac_sha256_verify(
    const uint8_t *key,
    size_t key_len,
    const uint8_t *data,
    size_t data_len,
    const uint8_t expected_mac[SURGISIM_HMAC_DIGEST_BYTES]
) {
    uint8_t computed[SURGISIM_HMAC_DIGEST_BYTES];
    volatile uint8_t diff = 0U;
    size_t i;

    if (expected_mac == NULL) {
        return false;
    }
    if (surgisim_hmac_sha256(key, key_len, data, data_len, computed) != SURGISIM_OK) {
        return false;
    }
    for (i = 0U; i < SURGISIM_HMAC_DIGEST_BYTES; i++) {
        diff = (uint8_t)(diff | (uint8_t)(computed[i] ^ expected_mac[i]));
    }
    memset(computed, 0, sizeof(computed));
    return diff == 0U;
}
