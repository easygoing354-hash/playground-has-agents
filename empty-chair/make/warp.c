/* Moves a rendered key view to a new camera position.

   Every pixel of the key view is a point in space. The points are joined into a sheet of triangles, the
   sheet is cut wherever one object stands in front of another, and the result is drawn from the new camera.

   cc -O3 -march=native -ffast-math -shared -fPIC warp.c -o warp.so -lm */
#include <math.h>
#include <stdlib.h>
#include <string.h>

typedef struct { float x, y, iz; } V;

static inline int cut(float a, float b, float before, float after, float tol) {
    /* On a flat surface 1/depth changes in a straight line across the picture, so a break in that line is an edge. */
    float e1 = fabsf(b - (2 * a - before)), e2 = fabsf(a - (2 * b - after));
    float e = e1 < e2 ? e1 : e2;
    return e > tol * (a > b ? a : b);
}

static inline void put(float *restrict zb, float *restrict out, int o, float iz, const float *c) {
    if (iz > zb[o]) { zb[o] = iz; out[o * 3] = c[0]; out[o * 3 + 1] = c[1]; out[o * 3 + 2] = c[2]; }
}

static void tri(const V *a, const V *b, const V *c, const float *ca, const float *cb, const float *cc, float *zb, float *out, int W, int H) {
    float x0 = fminf(a->x, fminf(b->x, c->x)), x1 = fmaxf(a->x, fmaxf(b->x, c->x));
    float y0 = fminf(a->y, fminf(b->y, c->y)), y1 = fmaxf(a->y, fmaxf(b->y, c->y));
    if (x1 < 0 || y1 < 0 || x0 >= W || y0 >= H) return;
    int ix0 = (int)ceilf(fmaxf(x0, 0)), ix1 = (int)floorf(fminf(x1, W - 1)), iy0 = (int)ceilf(fmaxf(y0, 0)), iy1 = (int)floorf(fminf(y1, H - 1));
    if (ix0 > ix1 || iy0 > iy1) return;
    float d = (b->x - a->x) * (c->y - a->y) - (c->x - a->x) * (b->y - a->y);
    if (fabsf(d) < 1e-9f) return;
    d = 1 / d;
    const float e = -1e-4f;
    for (int y = iy0; y <= iy1; y++)
        for (int x = ix0; x <= ix1; x++) {
            float u = ((x - a->x) * (c->y - a->y) - (c->x - a->x) * (y - a->y)) * d;
            float v = ((b->x - a->x) * (y - a->y) - (x - a->x) * (b->y - a->y)) * d;
            float w = 1 - u - v;
            if (u < e || v < e || w < e) continue;
            float col[3], iz = w * a->iz + u * b->iz + v * c->iz;
            for (int k = 0; k < 3; k++) col[k] = w * ca[k] + u * cb[k] + v * cc[k];
            put(zb, out, y * W + x, iz, col);
        }
}

/* rgb: key colours, iz: 1/depth, off: how far each point has swayed (world units, may be null).
   m: 3x4 matrix from key-camera space to new-camera space. f: focal length in key pixels, F: in new pixels. */
void warp(const float *restrict rgb, const float *restrict iz, const float *restrict off, int w, int h, const float *restrict m, float f, float F,
          float *restrict out, float *restrict zb, int W, int H, float tol) {
    V *p = malloc(sizeof(V) * w * h);
    unsigned char *edge = calloc(w * h, 1);
    memset(zb, 0, sizeof(float) * W * H);
    memset(out, 0, sizeof(float) * W * H * 3);
    float cx = (w - 1) * .5f, cy = (h - 1) * .5f, CX = (W - 1) * .5f, CY = (H - 1) * .5f;
    for (int y = 0; y < h; y++)
        for (int x = 0; x < w; x++) {
            int i = y * w + x;
            float z = 1 / iz[i], X = (x - cx) / f * z, Y = (y - cy) / f * z;
            float a = m[0] * X + m[1] * Y + m[2] * z + m[3], b = m[4] * X + m[5] * Y + m[6] * z + m[7], c = m[8] * X + m[9] * Y + m[10] * z + m[11];
            if (off) { a += off[i * 3]; b += off[i * 3 + 1]; c += off[i * 3 + 2]; }
            if (c < .02f) { p[i].iz = -1; p[i].x = p[i].y = -1e6f; continue; }
            p[i].iz = 1 / c;
            p[i].x = a / c * F + CX;
            p[i].y = b / c * F + CY;
        }
    /* right[i], down[i]: is the join to the next pixel cut? */
    unsigned char *right = calloc(w * h, 1), *down = calloc(w * h, 1);
    for (int y = 0; y < h; y++)
        for (int x = 0; x < w; x++) {
            int i = y * w + x;
            if (x + 1 < w) right[i] = cut(iz[i], iz[i + 1], x ? iz[i - 1] : iz[i], x + 2 < w ? iz[i + 2] : iz[i + 1], tol);
            if (y + 1 < h) down[i] = cut(iz[i], iz[i + w], y ? iz[i - w] : iz[i], y + 2 < h ? iz[i + 2 * w] : iz[i + w], tol);
        }
    for (int y = 0; y + 1 < h; y++)
        for (int x = 0; x + 1 < w; x++) {
            int i = y * w + x, a = i, b = i + 1, c = i + w, d = i + w + 1;
            if (p[a].iz < 0 || p[b].iz < 0 || p[c].iz < 0 || p[d].iz < 0) continue;
            int top = right[a], bottom = right[c], left = down[a], rgt = down[b];
            if (!top && !left && !bottom && !rgt) {
                tri(&p[a], &p[b], &p[c], rgb + a * 3, rgb + b * 3, rgb + c * 3, zb, out, W, H);
                tri(&p[b], &p[d], &p[c], rgb + b * 3, rgb + d * 3, rgb + c * 3, zb, out, W, H);
            } else {
                edge[a] = edge[b] = edge[c] = edge[d] = 1;
                if (!top && !left) tri(&p[a], &p[b], &p[c], rgb + a * 3, rgb + b * 3, rgb + c * 3, zb, out, W, H);
                else if (!bottom && !rgt) tri(&p[b], &p[d], &p[c], rgb + b * 3, rgb + d * 3, rgb + c * 3, zb, out, W, H);
                else if (!top && !rgt) tri(&p[a], &p[b], &p[d], rgb + a * 3, rgb + b * 3, rgb + d * 3, zb, out, W, H);
                else if (!bottom && !left) tri(&p[a], &p[d], &p[c], rgb + a * 3, rgb + d * 3, rgb + c * 3, zb, out, W, H);
            }
        }
    /* A pixel beside a cut still covers its own small square. */
    for (int i = 0; i < w * h; i++) {
        if (!edge[i] || p[i].iz < 0) continue;
        float s = F / f * (p[i].iz / iz[i]) * .53f;
        if (s > 6) s = 6;
        int x0 = (int)ceilf(fmaxf(p[i].x - s, 0)), x1 = (int)floorf(fminf(p[i].x + s, W - 1)), y0 = (int)ceilf(fmaxf(p[i].y - s, 0)), y1 = (int)floorf(fminf(p[i].y + s, H - 1));
        for (int y = y0; y <= y1; y++)
            for (int x = x0; x <= x1; x++) put(zb, out, y * W + x, p[i].iz, rgb + i * 3);
    }
    free(p); free(edge); free(right); free(down);
}

/* Edge pixels are a blend of both sides. Give each one the colour of the nearest clean pixel on its own side. */
void defringe(const float *restrict rgb, const float *restrict iz, int w, int h, float tol, float *restrict out) {
    memcpy(out, rgb, sizeof(float) * w * h * 3);
    static const int dx[8] = {1, -1, 0, 0, 1, 1, -1, -1}, dy[8] = {0, 0, 1, -1, 1, -1, 1, -1};
    for (int y = 2; y < h - 2; y++)
        for (int x = 2; x < w - 2; x++) {
            int i = y * w + x;
            for (int k = 0; k < 8; k++) {
                int n = i + dy[k] * w + dx[k], o = i - dy[k] * w - dx[k], q = i - 2 * dy[k] * w - 2 * dx[k];
                if (fabsf(iz[n] - iz[i]) > 3 * tol * fmaxf(iz[n], iz[i]) && fabsf(iz[o] - iz[i]) < tol * iz[i] && fabsf(iz[q] - iz[i]) < tol * 2 * iz[i]) {
                    for (int c = 0; c < 3; c++) out[i * 3 + c] = rgb[o * 3 + c];
                    break;
                }
            }
        }
}
