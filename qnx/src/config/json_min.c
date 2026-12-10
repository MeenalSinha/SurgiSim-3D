#include "surgisim/config/json_min.h"
#include <ctype.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define SURGISIM_JSON_MAX_DEPTH 16U
#define SURGISIM_JSON_MAX_KEYS  64U
#define SURGISIM_JSON_KEY_MAX   64U

static const char *skip_ws(const char *p) {
    while (*p != '\0' && (*p == ' ' || *p == '\t' || *p == '\n' || *p == '\r')) {
        p++;
    }
    return p;
}

static surgisim_status_t parse_string_token(const char **p, char *out, uint32_t out_size) {
    const char *cur = *p;
    uint32_t idx = 0U;

    if (*cur != '"') {
        return SURGISIM_ERR_CONFIG_PARSE;
    }
    cur++;
    while (*cur != '\0' && *cur != '"') {
        unsigned char ch = (unsigned char)*cur;
        if (ch < 0x20U) {
            return SURGISIM_ERR_CONFIG_PARSE; /* Unescaped control char */
        }
        if (*cur == '\\') {
            cur++;
            if (*cur == '\0') {
                return SURGISIM_ERR_CONFIG_PARSE;
            }
            switch (*cur) {
                case '"': case '\\': case '/': case 'b':
                case 'f': case 'n':  case 'r': case 't':
                    break;
                default:
                    return SURGISIM_ERR_CONFIG_PARSE;
            }
        }
        if (out != NULL) {
            if (idx + 1U >= out_size) {
                return SURGISIM_ERR_CONFIG_INVALID;
            }
            out[idx++] = *cur;
        }
        cur++;
    }
    if (*cur != '"') {
        return SURGISIM_ERR_CONFIG_PARSE;
    }
    if (out != NULL) {
        out[idx] = '\0';
    }
    *p = cur + 1;
    return SURGISIM_OK;
}

static surgisim_status_t validate_value(const char **p, uint32_t depth);

static surgisim_status_t validate_number(const char **p) {
    const char *cur = *p;
    if (*cur == '-') {
        cur++;
    }
    if (!isdigit((unsigned char)*cur)) {
        return SURGISIM_ERR_CONFIG_PARSE;
    }
    if (*cur == '0' && isdigit((unsigned char)cur[1])) {
        return SURGISIM_ERR_CONFIG_PARSE; /* Leading zeros disallowed in JSON */
    }
    while (isdigit((unsigned char)*cur)) {
        cur++;
    }
    if (*cur == '.') {
        cur++;
        if (!isdigit((unsigned char)*cur)) {
            return SURGISIM_ERR_CONFIG_PARSE;
        }
        while (isdigit((unsigned char)*cur)) {
            cur++;
        }
    }
    if (*cur == 'e' || *cur == 'E') {
        cur++;
        if (*cur == '+' || *cur == '-') {
            cur++;
        }
        if (!isdigit((unsigned char)*cur)) {
            return SURGISIM_ERR_CONFIG_PARSE;
        }
        while (isdigit((unsigned char)*cur)) {
            cur++;
        }
    }
    *p = cur;
    return SURGISIM_OK;
}

static surgisim_status_t validate_object(const char **p, uint32_t depth) {
    char seen_keys[SURGISIM_JSON_MAX_KEYS][SURGISIM_JSON_KEY_MAX];
    uint32_t seen_count = 0U;
    const char *cur = *p;

    if (depth > SURGISIM_JSON_MAX_DEPTH) {
        return SURGISIM_ERR_CONFIG_PARSE;
    }
    if (*cur != '{') {
        return SURGISIM_ERR_CONFIG_PARSE;
    }
    cur = skip_ws(cur + 1);
    if (*cur == '}') {
        *p = cur + 1;
        return SURGISIM_OK;
    }

    for (;;) {
        char key_buf[SURGISIM_JSON_KEY_MAX];
        uint32_t i;
        surgisim_status_t st;

        cur = skip_ws(cur);
        st = parse_string_token(&cur, key_buf, sizeof(key_buf));
        if (st != SURGISIM_OK) {
            return st;
        }
        /* Reject duplicate keys in the same JSON object */
        for (i = 0U; i < seen_count; i++) {
            if (strcmp(seen_keys[i], key_buf) == 0) {
                return SURGISIM_ERR_CONFIG_INVALID;
            }
        }
        if (seen_count >= SURGISIM_JSON_MAX_KEYS) {
            return SURGISIM_ERR_CONFIG_PARSE;
        }
        snprintf(seen_keys[seen_count++], SURGISIM_JSON_KEY_MAX, "%s", key_buf);

        cur = skip_ws(cur);
        if (*cur != ':') {
            return SURGISIM_ERR_CONFIG_PARSE;
        }
        cur = skip_ws(cur + 1);
        st = validate_value(&cur, depth + 1U);
        if (st != SURGISIM_OK) {
            return st;
        }
        cur = skip_ws(cur);
        if (*cur == ',') {
            cur++;
            continue;
        }
        if (*cur == '}') {
            *p = cur + 1;
            return SURGISIM_OK;
        }
        return SURGISIM_ERR_CONFIG_PARSE;
    }
}

static surgisim_status_t validate_array(const char **p, uint32_t depth) {
    const char *cur = *p;
    if (depth > SURGISIM_JSON_MAX_DEPTH) {
        return SURGISIM_ERR_CONFIG_PARSE;
    }
    cur = skip_ws(cur + 1);
    if (*cur == ']') {
        *p = cur + 1;
        return SURGISIM_OK;
    }
    for (;;) {
        surgisim_status_t st;
        cur = skip_ws(cur);
        st = validate_value(&cur, depth + 1U);
        if (st != SURGISIM_OK) {
            return st;
        }
        cur = skip_ws(cur);
        if (*cur == ',') {
            cur++;
            continue;
        }
        if (*cur == ']') {
            *p = cur + 1;
            return SURGISIM_OK;
        }
        return SURGISIM_ERR_CONFIG_PARSE;
    }
}

static surgisim_status_t validate_value(const char **p, uint32_t depth) {
    const char *cur = skip_ws(*p);
    surgisim_status_t st;

    if (*cur == '"') {
        st = parse_string_token(&cur, NULL, 0U);
    } else if (*cur == '{') {
        st = validate_object(&cur, depth);
    } else if (*cur == '[') {
        st = validate_array(&cur, depth);
    } else if (strncmp(cur, "true", 4) == 0) {
        cur += 4;
        st = SURGISIM_OK;
    } else if (strncmp(cur, "false", 5) == 0) {
        cur += 5;
        st = SURGISIM_OK;
    } else if (strncmp(cur, "null", 4) == 0) {
        cur += 4;
        st = SURGISIM_OK;
    } else if (*cur == '-' || isdigit((unsigned char)*cur)) {
        st = validate_number(&cur);
    } else {
        st = SURGISIM_ERR_CONFIG_PARSE;
    }
    *p = cur;
    return st;
}

static surgisim_status_t find_top_level_key(
    const char *json,
    const char *target_key,
    const char **out_val_start
) {
    const char *cur = skip_ws(json);
    if (*cur != '{') {
        return SURGISIM_ERR_CONFIG_PARSE;
    }
    cur = skip_ws(cur + 1);
    if (*cur == '}') {
        return SURGISIM_ERR_CONFIG_MISSING;
    }
    for (;;) {
        char key_buf[SURGISIM_JSON_KEY_MAX];
        surgisim_status_t st;

        cur = skip_ws(cur);
        st = parse_string_token(&cur, key_buf, sizeof(key_buf));
        if (st != SURGISIM_OK) {
            return st;
        }
        cur = skip_ws(cur);
        if (*cur != ':') {
            return SURGISIM_ERR_CONFIG_PARSE;
        }
        cur = skip_ws(cur + 1);
        if (strcmp(key_buf, target_key) == 0) {
            *out_val_start = cur;
            return SURGISIM_OK;
        }
        st = validate_value(&cur, 1U);
        if (st != SURGISIM_OK) {
            return st;
        }
        cur = skip_ws(cur);
        if (*cur == ',') {
            cur++;
            continue;
        }
        if (*cur == '}') {
            return SURGISIM_ERR_CONFIG_MISSING;
        }
        return SURGISIM_ERR_CONFIG_PARSE;
    }
}

surgisim_status_t surgisim_json_read_file(
    const char *path,
    char *out_buf,
    uint32_t buf_size,
    uint32_t *out_len
) {
    FILE *fp;
    size_t nread;
    const char *cur;
    surgisim_status_t st;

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
        fclose(fp);
        return SURGISIM_ERR_CONFIG_PARSE;
    }
    fclose(fp);
    if (nread == 0U || memchr(out_buf, '\0', nread) != NULL) {
        return SURGISIM_ERR_CONFIG_PARSE; /* Empty or embedded NUL byte */
    }
    out_buf[nread] = '\0';

    /* Strictly validate root JSON object, nesting, and trailing content */
    cur = skip_ws(out_buf);
    st = validate_object(&cur, 0U);
    if (st != SURGISIM_OK) {
        return st;
    }
    cur = skip_ws(cur);
    if (*cur != '\0') {
        return SURGISIM_ERR_CONFIG_PARSE; /* Trailing content after root '}' */
    }

    if (out_len != NULL) {
        *out_len = (uint32_t)nread;
    }
    return SURGISIM_OK;
}

surgisim_status_t surgisim_json_get_string(
    const char *json,
    const char *key,
    char *out_val,
    uint32_t out_size
) {
    const char *v = NULL;
    surgisim_status_t st;

    if (json == NULL || key == NULL || out_val == NULL || out_size == 0U) {
        return SURGISIM_ERR_INVALID_ARG;
    }
    st = find_top_level_key(json, key, &v);
    if (st != SURGISIM_OK) {
        return st;
    }
    if (*v != '"') {
        return SURGISIM_ERR_CONFIG_INVALID;
    }
    return parse_string_token(&v, out_val, out_size);
}

surgisim_status_t surgisim_json_get_uint64(
    const char *json,
    const char *key,
    uint64_t *out_val
) {
    const char *v = NULL;
    char *endptr = NULL;
    unsigned long long parsed;
    surgisim_status_t st;

    if (json == NULL || key == NULL || out_val == NULL) {
        return SURGISIM_ERR_INVALID_ARG;
    }
    st = find_top_level_key(json, key, &v);
    if (st != SURGISIM_OK) {
        return st;
    }
    if (*v == '-' || !isdigit((unsigned char)*v)) {
        return SURGISIM_ERR_CONFIG_INVALID;
    }
    errno = 0;
    parsed = strtoull(v, &endptr, 10);
    if (errno == ERANGE || endptr == v) {
        return SURGISIM_ERR_CONFIG_INVALID;
    }
    if (*endptr == '.' || *endptr == 'e' || *endptr == 'E') {
        return SURGISIM_ERR_CONFIG_INVALID; /* Reject float for uint64 */
    }
    endptr = (char *)skip_ws(endptr);
    if (*endptr != ',' && *endptr != '}') {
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

surgisim_status_t surgisim_json_get_bool(
    const char *json,
    const char *key,
    bool *out_val
) {
    const char *v = NULL;
    surgisim_status_t st;

    if (json == NULL || key == NULL || out_val == NULL) {
        return SURGISIM_ERR_INVALID_ARG;
    }
    st = find_top_level_key(json, key, &v);
    if (st != SURGISIM_OK) {
        return st;
    }
    if (strncmp(v, "true", 4) == 0) {
        const char *after = skip_ws(v + 4);
        if (*after == ',' || *after == '}') {
            *out_val = true;
            return SURGISIM_OK;
        }
    } else if (strncmp(v, "false", 5) == 0) {
        const char *after = skip_ws(v + 5);
        if (*after == ',' || *after == '}') {
            *out_val = false;
            return SURGISIM_OK;
        }
    }
    return SURGISIM_ERR_CONFIG_INVALID;
}

surgisim_status_t surgisim_json_get_uint64_array(
    const char *json,
    const char *key,
    uint64_t *out_arr,
    uint32_t max_elems,
    uint32_t *out_count
) {
    const char *v = NULL;
    surgisim_status_t st;
    uint32_t count = 0U;

    if (json == NULL || key == NULL || out_arr == NULL || out_count == NULL || max_elems == 0U) {
        return SURGISIM_ERR_INVALID_ARG;
    }
    st = find_top_level_key(json, key, &v);
    if (st != SURGISIM_OK) {
        return st;
    }
    if (*v != '[') {
        return SURGISIM_ERR_CONFIG_INVALID;
    }
    v = skip_ws(v + 1);
    if (*v == ']') {
        *out_count = 0U;
        return SURGISIM_OK;
    }
    for (;;) {
        char *endptr = NULL;
        unsigned long long parsed;
        if (count >= max_elems) {
            return SURGISIM_ERR_CONFIG_INVALID;
        }
        v = skip_ws(v);
        if (*v == '-' || !isdigit((unsigned char)*v)) {
            return SURGISIM_ERR_CONFIG_INVALID;
        }
        errno = 0;
        parsed = strtoull(v, &endptr, 10);
        if (errno == ERANGE || endptr == v || *endptr == '.' || *endptr == 'e' || *endptr == 'E') {
            return SURGISIM_ERR_CONFIG_INVALID;
        }
        out_arr[count++] = (uint64_t)parsed;
        v = skip_ws(endptr);
        if (*v == ',') {
            v++;
            continue;
        }
        if (*v == ']') {
            *out_count = count;
            return SURGISIM_OK;
        }
        return SURGISIM_ERR_CONFIG_INVALID;
    }
}
