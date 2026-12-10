#include "surgisim/config/json_min.h"
#include <ctype.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

surgisim_status_t surgisim_json_read_file(
    const char *path,
    char *out_buf,
    uint32_t buf_size,
    uint32_t *out_len
) {
    FILE *fp;
    size_t nread;

    if (path == NULL || path[0] == '\0' || out_buf == NULL || buf_size < 2U) {
        return SURGISIM_ERR_INVALID_ARG;
    }
    fp = fopen(path, "rb");
    if (fp == NULL) {
        return SURGISIM_ERR_CONFIG_MISSING;
    }
    nread = fread(out_buf, 1U, (size_t)(buf_size - 1U), fp);
    if (ferror(fp)) {
        fclose(fp);
        return SURGISIM_ERR_IO;
    }
    if (!feof(fp)) {
        /* File exceeds bounded buffer */
        fclose(fp);
        return SURGISIM_ERR_CONFIG_PARSE;
    }
    fclose(fp);
    out_buf[nread] = '\0';
    if (out_len != NULL) {
        *out_len = (uint32_t)nread;
    }
    if (nread == 0U) {
        return SURGISIM_ERR_CONFIG_PARSE;
    }
    return SURGISIM_OK;
}

static const char *find_key_value(const char *json, const char *key) {
    char pattern[128];
    const char *p = json;
    size_t key_len;
    int written;

    if (json == NULL || key == NULL || key[0] == '\0') {
        return NULL;
    }
    written = snprintf(pattern, sizeof(pattern), "\"%s\"", key);
    if (written <= 0 || (size_t)written >= sizeof(pattern)) {
        return NULL;
    }
    key_len = (size_t)written;

    while ((p = strstr(p, pattern)) != NULL) {
        const char *after = p + key_len;
        while (*after != '\0' && isspace((unsigned char)*after)) {
            after++;
        }
        if (*after == ':') {
            after++;
            while (*after != '\0' && isspace((unsigned char)*after)) {
                after++;
            }
            return after;
        }
        p += key_len;
    }
    return NULL;
}

surgisim_status_t surgisim_json_get_string(
    const char *json,
    const char *key,
    char *out_val,
    uint32_t out_size
) {
    const char *v;
    uint32_t idx = 0U;

    if (json == NULL || key == NULL || out_val == NULL || out_size == 0U) {
        return SURGISIM_ERR_INVALID_ARG;
    }
    v = find_key_value(json, key);
    if (v == NULL) {
        return SURGISIM_ERR_CONFIG_MISSING;
    }
    if (*v != '"') {
        return SURGISIM_ERR_CONFIG_INVALID;
    }
    v++;
    while (*v != '\0' && *v != '"') {
        if (*v == '\\' && v[1] != '\0') {
            v++;
        }
        if (idx + 1U >= out_size) {
            return SURGISIM_ERR_CONFIG_INVALID;
        }
        out_val[idx++] = *v++;
    }
    if (*v != '"') {
        return SURGISIM_ERR_CONFIG_PARSE;
    }
    out_val[idx] = '\0';
    return SURGISIM_OK;
}

surgisim_status_t surgisim_json_get_uint64(
    const char *json,
    const char *key,
    uint64_t *out_val
) {
    const char *v;
    char *endptr = NULL;
    unsigned long long parsed;

    if (json == NULL || key == NULL || out_val == NULL) {
        return SURGISIM_ERR_INVALID_ARG;
    }
    v = find_key_value(json, key);
    if (v == NULL) {
        return SURGISIM_ERR_CONFIG_MISSING;
    }
    if (*v == '-' || !isdigit((unsigned char)*v)) {
        return SURGISIM_ERR_CONFIG_INVALID;
    }
    errno = 0;
    parsed = strtoull(v, &endptr, 10);
    if (errno == ERANGE || endptr == v) {
        return SURGISIM_ERR_CONFIG_INVALID;
    }
    while (*endptr != '\0' && isspace((unsigned char)*endptr)) {
        endptr++;
    }
    if (*endptr != ',' && *endptr != '}' && *endptr != ']' && *endptr != '\0') {
        return SURGISIM_ERR_CONFIG_INVALID;
    }
    *out_val = (uint64_t)parsed;
    return SURGISIM_OK;
}

surgisim_status_t surgisim_json_get_uint32(
    const char *json,
    const char *key,
    uint32_t *out_val
) {
    uint64_t tmp = 0ULL;
    surgisim_status_t st = surgisim_json_get_uint64(json, key, &tmp);
    if (st != SURGISIM_OK) {
        return st;
    }
    if (tmp > UINT32_MAX) {
        return SURGISIM_ERR_CONFIG_INVALID;
    }
    *out_val = (uint32_t)tmp;
    return SURGISIM_OK;
}
