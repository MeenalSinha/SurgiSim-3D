#include "surgisim/config/policy_config.h"
#include "surgisim/config/json_min.h"
#include <ctype.h>
#include <errno.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define SURGISIM_MAX_POLICY_FILE_BYTES 32768U

const char *surgisim_outcome_str(surgisim_safety_outcome_t outcome) {
    switch (outcome) {
        case SURGISIM_DECISION_ALLOW: return "ALLOW";
        case SURGISIM_DECISION_FLAG:  return "FLAG";
        case SURGISIM_DECISION_BLOCK: return "BLOCK";
        default:                      return "UNKNOWN";
    }
}

static const char *skip_ws(const char *p) {
    while (*p != '\0' && (*p == ' ' || *p == '\t' || *p == '\n' || *p == '\r')) {
        p++;
    }
    return p;
}

static surgisim_status_t parse_str_at(const char **p, char *out, uint32_t out_size) {
    const char *cur = skip_ws(*p);
    uint32_t idx = 0U;
    if (*cur != '"') {
        return SURGISIM_ERR_POLICY_INVALID;
    }
    cur++;
    while (*cur != '\0' && *cur != '"') {
        if (*cur == '\\' && cur[1] != '\0') {
            cur++;
        }
        if (idx + 1U >= out_size) {
            return SURGISIM_ERR_POLICY_INVALID;
        }
        out[idx++] = *cur++;
    }
    if (*cur != '"') {
        return SURGISIM_ERR_POLICY_INVALID;
    }
    out[idx] = '\0';
    *p = cur + 1;
    return SURGISIM_OK;
}

static surgisim_status_t parse_double_at(const char **p, double *out_val) {
    const char *cur = skip_ws(*p);
    char *endptr = NULL;
    double val;

    if (*cur != '-' && !isdigit((unsigned char)*cur)) {
        return SURGISIM_ERR_POLICY_INVALID;
    }
    errno = 0;
    val = strtod(cur, &endptr);
    if (errno == ERANGE || endptr == cur || !isfinite(val)) {
        return SURGISIM_ERR_POLICY_INVALID;
    }
    *out_val = val;
    *p = endptr;
    return SURGISIM_OK;
}

static surgisim_status_t parse_uint32_at(const char **p, uint32_t *out_val) {
    const char *cur = skip_ws(*p);
    char *endptr = NULL;
    unsigned long long val;
    if (*cur == '-' || !isdigit((unsigned char)*cur)) {
        return SURGISIM_ERR_POLICY_INVALID;
    }
    errno = 0;
    val = strtoull(cur, &endptr, 10);
    if (errno == ERANGE || endptr == cur || val > UINT32_MAX || *endptr == '.') {
        return SURGISIM_ERR_POLICY_INVALID;
    }
    *out_val = (uint32_t)val;
    *p = endptr;
    return SURGISIM_OK;
}

static surgisim_status_t skip_json_val(const char **p);

static surgisim_status_t skip_json_bracketed(const char **p, char open_c, char close_c) {
    const char *cur = skip_ws(*p);
    int depth = 0;
    int in_str = 0;
    if (*cur != open_c) {
        return SURGISIM_ERR_POLICY_INVALID;
    }
    while (*cur != '\0') {
        if (*cur == '"') {
            int bs = 0;
            const char *q = cur;
            while (q > *p && q[-1] == '\\') {
                bs++;
                q--;
            }
            if ((bs % 2) == 0) {
                in_str = !in_str;
            }
        } else if (!in_str) {
            if (*cur == open_c) {
                depth++;
            } else if (*cur == close_c) {
                depth--;
                if (depth == 0) {
                    *p = cur + 1;
                    return SURGISIM_OK;
                }
            }
        }
        cur++;
    }
    return SURGISIM_ERR_POLICY_INVALID;
}

static surgisim_status_t skip_json_val(const char **p) {
    const char *cur = skip_ws(*p);
    char tmp[256];
    double d;
    if (*cur == '"') {
        return parse_str_at(p, tmp, sizeof(tmp));
    }
    if (*cur == '{') {
        return skip_json_bracketed(p, '{', '}');
    }
    if (*cur == '[') {
        return skip_json_bracketed(p, '[', ']');
    }
    if (strncmp(cur, "true", 4) == 0) { *p = cur + 4; return SURGISIM_OK; }
    if (strncmp(cur, "false", 5) == 0) { *p = cur + 5; return SURGISIM_OK; }
    if (strncmp(cur, "null", 4) == 0) { *p = cur + 4; return SURGISIM_OK; }
    return parse_double_at(p, &d);
}

static surgisim_status_t parse_outcome(const char *s, surgisim_safety_outcome_t *out) {
    if (strcmp(s, "ALLOW") == 0) { *out = SURGISIM_DECISION_ALLOW; return SURGISIM_OK; }
    if (strcmp(s, "FLAG") == 0)  { *out = SURGISIM_DECISION_FLAG;  return SURGISIM_OK; }
    if (strcmp(s, "BLOCK") == 0) { *out = SURGISIM_DECISION_BLOCK; return SURGISIM_OK; }
    return SURGISIM_ERR_POLICY_INVALID;
}

static surgisim_status_t parse_condition(const char *s, surgisim_rule_condition_t *out) {
    if (strcmp(s, "BOUNDS_VIOLATION") == 0)   { *out = SURGISIM_COND_BOUNDS_VIOLATION;   return SURGISIM_OK; }
    if (strcmp(s, "ZONE_PENETRATION") == 0)   { *out = SURGISIM_COND_ZONE_PENETRATION;   return SURGISIM_OK; }
    if (strcmp(s, "ARTERIAL_PROXIMITY") == 0) { *out = SURGISIM_COND_ARTERIAL_PROXIMITY; return SURGISIM_OK; }
    if (strcmp(s, "NEURAL_PROXIMITY") == 0)   { *out = SURGISIM_COND_NEURAL_PROXIMITY;   return SURGISIM_OK; }
    if (strcmp(s, "RISK_THRESHOLD") == 0)     { *out = SURGISIM_COND_RISK_THRESHOLD;     return SURGISIM_OK; }
    return SURGISIM_ERR_POLICY_INVALID;
}

static surgisim_status_t parse_zone_obj(const char **p, surgisim_policy_zone_t *z) {
    const char *cur = skip_ws(*p);
    uint32_t seen = 0U;
    if (*cur != '{') return SURGISIM_ERR_POLICY_INVALID;
    cur = skip_ws(cur + 1);
    memset(z, 0, sizeof(*z));

    while (*cur != '}') {
        char key[32];
        if (parse_str_at(&cur, key, sizeof(key)) != SURGISIM_OK) return SURGISIM_ERR_POLICY_INVALID;
        cur = skip_ws(cur);
        if (*cur != ':') return SURGISIM_ERR_POLICY_INVALID;
        cur = skip_ws(cur + 1);

        if (strcmp(key, "zone_id") == 0) {
            if (parse_str_at(&cur, z->zone_id, sizeof(z->zone_id)) != SURGISIM_OK) return SURGISIM_ERR_POLICY_INVALID;
            seen |= 1U;
        } else if (strcmp(key, "zone_type") == 0) {
            if (parse_str_at(&cur, z->zone_type, sizeof(z->zone_type)) != SURGISIM_OK) return SURGISIM_ERR_POLICY_INVALID;
            seen |= 2U;
        } else if (strcmp(key, "criticality") == 0) {
            if (parse_str_at(&cur, z->criticality, sizeof(z->criticality)) != SURGISIM_OK) return SURGISIM_ERR_POLICY_INVALID;
            seen |= 4U;
        } else if (strcmp(key, "center_x") == 0) {
            if (parse_double_at(&cur, &z->center_x) != SURGISIM_OK) return SURGISIM_ERR_POLICY_INVALID;
            seen |= 8U;
        } else if (strcmp(key, "center_y") == 0) {
            if (parse_double_at(&cur, &z->center_y) != SURGISIM_OK) return SURGISIM_ERR_POLICY_INVALID;
            seen |= 16U;
        } else if (strcmp(key, "center_z") == 0) {
            if (parse_double_at(&cur, &z->center_z) != SURGISIM_OK) return SURGISIM_ERR_POLICY_INVALID;
            seen |= 32U;
        } else if (strcmp(key, "radius") == 0) {
            if (parse_double_at(&cur, &z->radius) != SURGISIM_OK) return SURGISIM_ERR_POLICY_INVALID;
            seen |= 64U;
        } else {
            if (skip_json_val(&cur) != SURGISIM_OK) return SURGISIM_ERR_POLICY_INVALID;
        }

        cur = skip_ws(cur);
        if (*cur == ',') { cur = skip_ws(cur + 1); continue; }
        if (*cur == '}') break;
        return SURGISIM_ERR_POLICY_INVALID;
    }
    if (seen != 127U || z->zone_id[0] == '\0' || z->radius <= 0.0) {
        return SURGISIM_ERR_POLICY_INVALID;
    }
    *p = cur + 1;
    return SURGISIM_OK;
}

static surgisim_status_t parse_organ_obj(const char **p, surgisim_policy_organ_t *o) {
    const char *cur = skip_ws(*p);
    uint32_t seen = 0U;
    if (*cur != '{') return SURGISIM_ERR_POLICY_INVALID;
    cur = skip_ws(cur + 1);
    memset(o, 0, sizeof(*o));

    while (*cur != '}') {
        char key[32];
        if (parse_str_at(&cur, key, sizeof(key)) != SURGISIM_OK) return SURGISIM_ERR_POLICY_INVALID;
        cur = skip_ws(cur);
        if (*cur != ':') return SURGISIM_ERR_POLICY_INVALID;
        cur = skip_ws(cur + 1);

        if (strcmp(key, "organ_id") == 0) {
            if (parse_str_at(&cur, o->organ_id, sizeof(o->organ_id)) != SURGISIM_OK) return SURGISIM_ERR_POLICY_INVALID;
            seen |= 1U;
        } else if (strcmp(key, "coordinate_frame") == 0) {
            if (parse_str_at(&cur, o->coordinate_frame, sizeof(o->coordinate_frame)) != SURGISIM_OK) return SURGISIM_ERR_POLICY_INVALID;
            seen |= 2U;
        } else if (strcmp(key, "units") == 0) {
            if (parse_str_at(&cur, o->units, sizeof(o->units)) != SURGISIM_OK) return SURGISIM_ERR_POLICY_INVALID;
            seen |= 4U;
        } else if (strcmp(key, "min_x") == 0) {
            if (parse_double_at(&cur, &o->min_x) != SURGISIM_OK) return SURGISIM_ERR_POLICY_INVALID;
            seen |= 8U;
        } else if (strcmp(key, "max_x") == 0) {
            if (parse_double_at(&cur, &o->max_x) != SURGISIM_OK) return SURGISIM_ERR_POLICY_INVALID;
            seen |= 16U;
        } else if (strcmp(key, "min_y") == 0) {
            if (parse_double_at(&cur, &o->min_y) != SURGISIM_OK) return SURGISIM_ERR_POLICY_INVALID;
            seen |= 32U;
        } else if (strcmp(key, "max_y") == 0) {
            if (parse_double_at(&cur, &o->max_y) != SURGISIM_OK) return SURGISIM_ERR_POLICY_INVALID;
            seen |= 64U;
        } else if (strcmp(key, "min_z") == 0) {
            if (parse_double_at(&cur, &o->min_z) != SURGISIM_OK) return SURGISIM_ERR_POLICY_INVALID;
            seen |= 128U;
        } else if (strcmp(key, "max_z") == 0) {
            if (parse_double_at(&cur, &o->max_z) != SURGISIM_OK) return SURGISIM_ERR_POLICY_INVALID;
            seen |= 256U;
        } else if (strcmp(key, "zones") == 0) {
            if (*cur != '[') return SURGISIM_ERR_POLICY_INVALID;
            cur = skip_ws(cur + 1);
            while (*cur != ']') {
                uint32_t j;
                if (o->zone_count >= SURGISIM_POLICY_MAX_ZONES) return SURGISIM_ERR_POLICY_INVALID;
                if (parse_zone_obj(&cur, &o->zones[o->zone_count]) != SURGISIM_OK) return SURGISIM_ERR_POLICY_INVALID;
                for (j = 0U; j < o->zone_count; j++) {
                    if (strcmp(o->zones[j].zone_id, o->zones[o->zone_count].zone_id) == 0) {
                        return SURGISIM_ERR_POLICY_INVALID; /* Duplicate zone_id */
                    }
                }
                o->zone_count++;
                cur = skip_ws(cur);
                if (*cur == ',') { cur = skip_ws(cur + 1); continue; }
                if (*cur == ']') break;
                return SURGISIM_ERR_POLICY_INVALID;
            }
            cur++;
            seen |= 512U;
        } else {
            if (skip_json_val(&cur) != SURGISIM_OK) return SURGISIM_ERR_POLICY_INVALID;
        }

        cur = skip_ws(cur);
        if (*cur == ',') { cur = skip_ws(cur + 1); continue; }
        if (*cur == '}') break;
        return SURGISIM_ERR_POLICY_INVALID;
    }
    if (seen != 1023U || o->organ_id[0] == '\0' || o->min_x >= o->max_x ||
        o->min_y >= o->max_y || o->min_z >= o->max_z || o->zone_count == 0U) {
        return SURGISIM_ERR_POLICY_INVALID;
    }
    *p = cur + 1;
    return SURGISIM_OK;
}

static surgisim_status_t parse_rule_obj(const char **p, surgisim_policy_rule_t *r) {
    const char *cur = skip_ws(*p);
    uint32_t seen = 0U;
    char cond_s[32], out_s[16];
    if (*cur != '{') return SURGISIM_ERR_POLICY_INVALID;
    cur = skip_ws(cur + 1);
    memset(r, 0, sizeof(*r));

    while (*cur != '}') {
        char key[32];
        if (parse_str_at(&cur, key, sizeof(key)) != SURGISIM_OK) return SURGISIM_ERR_POLICY_INVALID;
        cur = skip_ws(cur);
        if (*cur != ':') return SURGISIM_ERR_POLICY_INVALID;
        cur = skip_ws(cur + 1);

        if (strcmp(key, "rule_id") == 0) {
            if (parse_str_at(&cur, r->rule_id, sizeof(r->rule_id)) != SURGISIM_OK) return SURGISIM_ERR_POLICY_INVALID;
            seen |= 1U;
        } else if (strcmp(key, "priority") == 0) {
            if (parse_uint32_at(&cur, &r->priority) != SURGISIM_OK || r->priority == 0U) return SURGISIM_ERR_POLICY_INVALID;
            seen |= 2U;
        } else if (strcmp(key, "condition_type") == 0) {
            if (parse_str_at(&cur, cond_s, sizeof(cond_s)) != SURGISIM_OK ||
                parse_condition(cond_s, &r->condition_type) != SURGISIM_OK) return SURGISIM_ERR_POLICY_INVALID;
            seen |= 4U;
        } else if (strcmp(key, "criticality_match") == 0) {
            if (parse_str_at(&cur, r->criticality_match, sizeof(r->criticality_match)) != SURGISIM_OK) return SURGISIM_ERR_POLICY_INVALID;
            seen |= 8U;
        } else if (strcmp(key, "threshold") == 0) {
            if (parse_double_at(&cur, &r->threshold) != SURGISIM_OK || r->threshold < 0.0) return SURGISIM_ERR_POLICY_INVALID;
            seen |= 16U;
        } else if (strcmp(key, "outcome") == 0) {
            if (parse_str_at(&cur, out_s, sizeof(out_s)) != SURGISIM_OK ||
                parse_outcome(out_s, &r->outcome) != SURGISIM_OK) return SURGISIM_ERR_POLICY_INVALID;
            seen |= 32U;
        } else if (strcmp(key, "reason_code") == 0) {
            if (parse_str_at(&cur, r->reason_code, sizeof(r->reason_code)) != SURGISIM_OK) return SURGISIM_ERR_POLICY_INVALID;
            seen |= 64U;
        } else if (strcmp(key, "guideline_ref") == 0) {
            if (parse_str_at(&cur, r->guideline_ref, sizeof(r->guideline_ref)) != SURGISIM_OK) return SURGISIM_ERR_POLICY_INVALID;
            seen |= 128U;
        } else {
            if (skip_json_val(&cur) != SURGISIM_OK) return SURGISIM_ERR_POLICY_INVALID;
        }

        cur = skip_ws(cur);
        if (*cur == ',') { cur = skip_ws(cur + 1); continue; }
        if (*cur == '}') break;
        return SURGISIM_ERR_POLICY_INVALID;
    }
    if (seen != 255U || r->rule_id[0] == '\0' || r->reason_code[0] == '\0') {
        return SURGISIM_ERR_POLICY_INVALID;
    }
    *p = cur + 1;
    return SURGISIM_OK;
}

static int cmp_zones_deterministic(const void *a, const void *b) {
    const surgisim_policy_zone_t *za = (const surgisim_policy_zone_t *)a;
    const surgisim_policy_zone_t *zb = (const surgisim_policy_zone_t *)b;
    return strcmp(za->zone_id, zb->zone_id);
}

static int cmp_organs_deterministic(const void *a, const void *b) {
    const surgisim_policy_organ_t *oa = (const surgisim_policy_organ_t *)a;
    const surgisim_policy_organ_t *ob = (const surgisim_policy_organ_t *)b;
    return strcmp(oa->organ_id, ob->organ_id);
}

static int cmp_rules_deterministic(const void *a, const void *b) {
    const surgisim_policy_rule_t *ra = (const surgisim_policy_rule_t *)a;
    const surgisim_policy_rule_t *rb = (const surgisim_policy_rule_t *)b;
    if (ra->priority < rb->priority) return -1;
    if (ra->priority > rb->priority) return 1;
    return strcmp(ra->rule_id, rb->rule_id);
}

/* Canonical serialization independent of JSON whitespace, key order, or file paths */
static surgisim_status_t compute_canonical_sha256(surgisim_policy_bundle_t *b) {
    surgisim_sha256_ctx_t ctx;
    uint8_t digest[SURGISIM_SHA256_DIGEST_BYTES];
    char line[512];
    uint32_t i, j;
    int n;

    surgisim_sha256_init(&ctx);
    n = snprintf(line, sizeof(line), "SCHEMA=%u|ID=%s|VER=%s|UNMATCHED=%s|ORGANS=%u|RULES=%u\n",
        b->schema_version, b->policy_id, b->policy_version,
        surgisim_outcome_str(b->unmatched_outcome), b->organ_count, b->rule_count);
    if (n <= 0 || n >= (int)sizeof(line)) return SURGISIM_ERR_POLICY_INVALID;
    surgisim_sha256_update(&ctx, (const uint8_t *)line, (size_t)n);

    for (i = 0U; i < b->organ_count; i++) {
        const surgisim_policy_organ_t *o = &b->organs[i];
        n = snprintf(line, sizeof(line), "ORGAN=%s|%s|%s|%.6f:%.6f:%.6f:%.6f:%.6f:%.6f|%u\n",
            o->organ_id, o->coordinate_frame, o->units,
            o->min_x, o->max_x, o->min_y, o->max_y, o->min_z, o->max_z, o->zone_count);
        if (n <= 0 || n >= (int)sizeof(line)) return SURGISIM_ERR_POLICY_INVALID;
        surgisim_sha256_update(&ctx, (const uint8_t *)line, (size_t)n);
        for (j = 0U; j < o->zone_count; j++) {
            const surgisim_policy_zone_t *z = &o->zones[j];
            n = snprintf(line, sizeof(line), "ZONE=%s|%s|%s|%.6f:%.6f:%.6f:%.6f\n",
                z->zone_id, z->zone_type, z->criticality, z->center_x, z->center_y, z->center_z, z->radius);
            if (n <= 0 || n >= (int)sizeof(line)) return SURGISIM_ERR_POLICY_INVALID;
            surgisim_sha256_update(&ctx, (const uint8_t *)line, (size_t)n);
        }
    }
    for (i = 0U; i < b->rule_count; i++) {
        const surgisim_policy_rule_t *r = &b->rules[i];
        n = snprintf(line, sizeof(line), "RULE=%s|%u|%d|%s|%.6f|%d|%s\n",
            r->rule_id, r->priority, (int)r->condition_type, r->criticality_match,
            r->threshold, (int)r->outcome, r->reason_code);
        if (n <= 0 || n >= (int)sizeof(line)) return SURGISIM_ERR_POLICY_INVALID;
        surgisim_sha256_update(&ctx, (const uint8_t *)line, (size_t)n);
    }

    surgisim_sha256_final(&ctx, digest);
    for (i = 0U; i < SURGISIM_SHA256_DIGEST_BYTES; i++) {
        snprintf(&b->sha256_hex[i * 2U], 3U, "%02x", (unsigned int)digest[i]);
    }
    b->sha256_hex[64] = '\0';
    return SURGISIM_OK;
}

surgisim_status_t surgisim_policy_bundle_load(
    const char *policy_path,
    surgisim_policy_bundle_t *out_bundle
) {
    char buf[SURGISIM_MAX_POLICY_FILE_BYTES];
    const char *cur;
    char unmatched_s[16] = {0};
    uint32_t seen = 0U;
    surgisim_status_t st;
    unsigned long major = 0UL;
    char *endptr = NULL;

    if (policy_path == NULL || policy_path[0] == '\0' || out_bundle == NULL) {
        return SURGISIM_ERR_INVALID_ARG;
    }
    memset(out_bundle, 0, sizeof(*out_bundle));

    st = surgisim_json_read_file(policy_path, buf, sizeof(buf), NULL);
    if (st == SURGISIM_ERR_CONFIG_MISSING) {
        return SURGISIM_ERR_POLICY_MISSING;
    }
    if (st != SURGISIM_OK) {
        return SURGISIM_ERR_POLICY_INVALID;
    }

    cur = skip_ws(buf);
    if (*cur != '{') return SURGISIM_ERR_POLICY_INVALID;
    cur = skip_ws(cur + 1);

    while (*cur != '}') {
        char key[32];
        if (parse_str_at(&cur, key, sizeof(key)) != SURGISIM_OK) return SURGISIM_ERR_POLICY_INVALID;
        cur = skip_ws(cur);
        if (*cur != ':') return SURGISIM_ERR_POLICY_INVALID;
        cur = skip_ws(cur + 1);

        if (strcmp(key, "schema_version") == 0) {
            if (parse_uint32_at(&cur, &out_bundle->schema_version) != SURGISIM_OK) return SURGISIM_ERR_POLICY_INVALID;
            seen |= 1U;
        } else if (strcmp(key, "policy_id") == 0) {
            if (parse_str_at(&cur, out_bundle->policy_id, sizeof(out_bundle->policy_id)) != SURGISIM_OK) return SURGISIM_ERR_POLICY_INVALID;
            seen |= 2U;
        } else if (strcmp(key, "policy_version") == 0) {
            if (parse_str_at(&cur, out_bundle->policy_version, sizeof(out_bundle->policy_version)) != SURGISIM_OK) return SURGISIM_ERR_POLICY_INVALID;
            seen |= 4U;
        } else if (strcmp(key, "unmatched_outcome") == 0) {
            if (parse_str_at(&cur, unmatched_s, sizeof(unmatched_s)) != SURGISIM_OK ||
                parse_outcome(unmatched_s, &out_bundle->unmatched_outcome) != SURGISIM_OK) return SURGISIM_ERR_POLICY_INVALID;
            seen |= 8U;
        } else if (strcmp(key, "organs") == 0) {
            if (*cur != '[') return SURGISIM_ERR_POLICY_INVALID;
            cur = skip_ws(cur + 1);
            while (*cur != ']') {
                uint32_t j;
                if (out_bundle->organ_count >= SURGISIM_POLICY_MAX_ORGANS) return SURGISIM_ERR_POLICY_INVALID;
                if (parse_organ_obj(&cur, &out_bundle->organs[out_bundle->organ_count]) != SURGISIM_OK) return SURGISIM_ERR_POLICY_INVALID;
                for (j = 0U; j < out_bundle->organ_count; j++) {
                    if (strcmp(out_bundle->organs[j].organ_id, out_bundle->organs[out_bundle->organ_count].organ_id) == 0) {
                        return SURGISIM_ERR_POLICY_INVALID;
                    }
                }
                out_bundle->organ_count++;
                cur = skip_ws(cur);
                if (*cur == ',') { cur = skip_ws(cur + 1); continue; }
                if (*cur == ']') break;
                return SURGISIM_ERR_POLICY_INVALID;
            }
            cur++;
            seen |= 16U;
        } else if (strcmp(key, "rules") == 0) {
            if (*cur != '[') return SURGISIM_ERR_POLICY_INVALID;
            cur = skip_ws(cur + 1);
            while (*cur != ']') {
                uint32_t j;
                if (out_bundle->rule_count >= SURGISIM_POLICY_MAX_RULES) return SURGISIM_ERR_POLICY_INVALID;
                if (parse_rule_obj(&cur, &out_bundle->rules[out_bundle->rule_count]) != SURGISIM_OK) return SURGISIM_ERR_POLICY_INVALID;
                for (j = 0U; j < out_bundle->rule_count; j++) {
                    if (strcmp(out_bundle->rules[j].rule_id, out_bundle->rules[out_bundle->rule_count].rule_id) == 0) {
                        return SURGISIM_ERR_POLICY_INVALID;
                    }
                }
                out_bundle->rule_count++;
                cur = skip_ws(cur);
                if (*cur == ',') { cur = skip_ws(cur + 1); continue; }
                if (*cur == ']') break;
                return SURGISIM_ERR_POLICY_INVALID;
            }
            cur++;
            seen |= 32U;
        } else {
            if (skip_json_val(&cur) != SURGISIM_OK) return SURGISIM_ERR_POLICY_INVALID;
        }

        cur = skip_ws(cur);
        if (*cur == ',') { cur = skip_ws(cur + 1); continue; }
        if (*cur == '}') break;
        return SURGISIM_ERR_POLICY_INVALID;
    }

    if (seen != 63U || out_bundle->schema_version != SURGISIM_SUPPORTED_SCHEMA_VER ||
        out_bundle->policy_id[0] == '\0' || out_bundle->organ_count == 0U ||
        out_bundle->rule_count == 0U || out_bundle->unmatched_outcome == SURGISIM_DECISION_ALLOW) {
        return SURGISIM_ERR_POLICY_INVALID;
    }

    major = strtoul(out_bundle->policy_version, &endptr, 10);
    if (endptr == out_bundle->policy_version || *endptr != '.' || major != SURGISIM_SUPPORTED_POLICY_MAJOR) {
        return SURGISIM_ERR_POLICY_INVALID;
    }
    {
        /* Validate strict SemVer MAJOR.MINOR.PATCH digits */
        const char *minor_p = endptr + 1;
        char *patch_dot = NULL;
        (void)strtoul(minor_p, &patch_dot, 10);
        if (patch_dot == minor_p || *patch_dot != '.' || !isdigit((unsigned char)patch_dot[1])) {
            return SURGISIM_ERR_POLICY_INVALID;
        }
        char *ver_end = NULL;
        (void)strtoul(patch_dot + 1, &ver_end, 10);
        if (ver_end == patch_dot + 1 || *ver_end != '\0') {
            return SURGISIM_ERR_POLICY_INVALID;
        }
    }
    out_bundle->major_version = (uint32_t)major;

    /* Sort organs, zones, and rules deterministically for canonical SHA-256 */
    for (uint32_t oi = 0U; oi < out_bundle->organ_count; oi++) {
        qsort(out_bundle->organs[oi].zones, out_bundle->organs[oi].zone_count,
              sizeof(surgisim_policy_zone_t), cmp_zones_deterministic);
    }
    qsort(out_bundle->organs, out_bundle->organ_count, sizeof(surgisim_policy_organ_t), cmp_organs_deterministic);
    qsort(out_bundle->rules, out_bundle->rule_count, sizeof(surgisim_policy_rule_t), cmp_rules_deterministic);
    return compute_canonical_sha256(out_bundle);
}

surgisim_status_t surgisim_policy_meta_load(
    const char *policy_path,
    surgisim_policy_meta_t *out_meta
) {
    surgisim_policy_bundle_t bundle;
    surgisim_status_t st;

    if (out_meta == NULL) {
        return SURGISIM_ERR_INVALID_ARG;
    }
    memset(out_meta, 0, sizeof(*out_meta));
    st = surgisim_policy_bundle_load(policy_path, &bundle);
    if (st != SURGISIM_OK) {
        return st;
    }
    snprintf(out_meta->policy_version, sizeof(out_meta->policy_version), "%s", bundle.policy_version);
    snprintf(out_meta->fingerprint_hex, sizeof(out_meta->fingerprint_hex), "%s", bundle.sha256_hex);
    out_meta->rule_count = bundle.rule_count;
    out_meta->major_version = bundle.major_version;
    return SURGISIM_OK;
}
