// Native tinylid: the WebAssembly build translated to C by wasm2c, wrapped in a small API.
#include <stdlib.h>
#include <string.h>
#include "tinylid.h"

typedef struct { w2c_tinylid inst; u32 h; int n; } Lid;

static int rt_ready = 0;

static u8 *mem(Lid *l) { return w2c_tinylid_memory(&l->inst)->data; }

void *lid_create(const unsigned char *model, size_t len) {
    if (!rt_ready) { wasm_rt_init(); rt_ready = 1; }
    Lid *l = calloc(1, sizeof(Lid));
    wasm2c_tinylid_instantiate(&l->inst);
    u32 p = w2c_tinylid_tinylid_alloc(&l->inst, (u32)len);
    memcpy(mem(l) + p, model, len);
    l->h = w2c_tinylid_tinylid_load(&l->inst, p, (u32)len);
    w2c_tinylid_tinylid_dealloc(&l->inst, p, (u32)len);
    if (!l->h) { wasm2c_tinylid_free(&l->inst); free(l); return NULL; }
    l->n = (int)w2c_tinylid_tinylid_num_languages(&l->inst, l->h);
    return l;
}

int lid_count(void *p) { return p ? ((Lid *)p)->n : 0; }

/* copies the language code (NUL-terminated, at most 15 chars) into out[16] */
void lid_lang(void *p, int i, char *out) {
    Lid *l = p;
    u32 q = w2c_tinylid_tinylid_language(&l->inst, l->h, (u32)i);
    memcpy(out, mem(l) + q, 16);
    out[15] = 0;
}

/* x: 16 kHz mono; out: lid_count floats. 0 on success. */
int lid_predict(void *p, const float *x, size_t n, float *out) {
    Lid *l = p;
    u32 a = w2c_tinylid_tinylid_alloc(&l->inst, (u32)(n * 4));
    u32 o = w2c_tinylid_tinylid_alloc(&l->inst, (u32)(l->n * 4));
    memcpy(mem(l) + a, x, n * 4);
    int rc = (int)w2c_tinylid_tinylid_predict(&l->inst, l->h, a, (u32)n, 16000, 0, o);
    memcpy(out, mem(l) + o, l->n * 4);
    w2c_tinylid_tinylid_dealloc(&l->inst, a, (u32)(n * 4));
    w2c_tinylid_tinylid_dealloc(&l->inst, o, (u32)(l->n * 4));
    return rc;
}

void lid_destroy(void *p) {
    Lid *l = p;
    if (!l) return;
    w2c_tinylid_tinylid_free(&l->inst, l->h);
    wasm2c_tinylid_free(&l->inst);
    free(l);
}
