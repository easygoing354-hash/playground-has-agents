/* Moves a rendered key view to a new camera position.

   Every pixel of the key view is a point in space. The points are joined into a sheet of triangles, the
   sheet is cut wherever one object stands in front of another, and the result is drawn from the new camera.

   cc -O3 -march=native -ffast-math -shared -fPIC warp.c -o warp.so -lm */
#include <math.h>
#include <stdlib.h>
#include <string.h>

/* A point in the new picture. iz is 1/depth, or -1 if the point is behind the camera. */
typedef struct { float x, y, iz; } V;

/* The first and last whole pixel inside a span, kept within the picture. */
static inline int first(float v) { return (int)ceilf(fmaxf(v, 0)); }
static inline int last(float v, int size) { return (int)floorf(fminf(v, size - 1)); }

static inline int cut(float a, float b, float before, float after, float tol) {
    /* On a flat surface 1/depth changes in a straight line across the picture, so a break in that line is an edge. */
    float e1 = fabsf(b - (2 * a - before)), e2 = fabsf(a - (2 * b - after));
    return fminf(e1, e2) > tol * fmaxf(a, b);
}

/* Colours one pixel, unless something nearer is already there. */
static inline void put(float *restrict zb, float *restrict out, int o, float iz, const float *c) {
    if (iz <= zb[o]) return;
    zb[o] = iz;
    for (int k = 0; k < 3; k++) out[o * 3 + k] = c[k];
}

/* Draws the triangle between points ia, ib and ic. */
static void tri(const V *p, const float *rgb, int ia, int ib, int ic, float *zb, float *out, int W, int H) {
    const V *a = p + ia, *b = p + ib, *c = p + ic;
    const float *ca = rgb + ia * 3, *cb = rgb + ib * 3, *cc = rgb + ic * 3;
    float left = fminf(a->x, fminf(b->x, c->x)), right = fmaxf(a->x, fmaxf(b->x, c->x));
    float top = fminf(a->y, fminf(b->y, c->y)), bottom = fmaxf(a->y, fmaxf(b->y, c->y));
    if (right < 0 || bottom < 0 || left >= W || top >= H) return;
    int x0 = first(left), x1 = last(right, W), y0 = first(top), y1 = last(bottom, H);
    if (x0 > x1 || y0 > y1) return;
    float d = (b->x - a->x) * (c->y - a->y) - (c->x - a->x) * (b->y - a->y);
    if (fabsf(d) < 1e-9f) return;
    d = 1 / d;
    const float e = -1e-4f;
    for (int y = y0; y <= y1; y++)
        for (int x = x0; x <= x1; x++) {
            float u = ((x - a->x) * (c->y - a->y) - (c->x - a->x) * (y - a->y)) * d;
            float v = ((b->x - a->x) * (y - a->y) - (x - a->x) * (b->y - a->y)) * d;
            float w = 1 - u - v;
            if (u < e || v < e || w < e) continue;
            float col[3], iz = w * a->iz + u * b->iz + v * c->iz;
            for (int k = 0; k < 3; k++) col[k] = w * ca[k] + u * cb[k] + v * cc[k];
            put(zb, out, y * W + x, iz, col);
        }
}

/* Finds where each point of the key view lands in the new picture. */
static void move_points(V *restrict p, const float *restrict iz, const float *restrict off, int w, int h,
                        const float *restrict m, float f, float F, int W, int H) {
    float cx = (w - 1) * .5f, cy = (h - 1) * .5f, CX = (W - 1) * .5f, CY = (H - 1) * .5f;
    for (int y = 0; y < h; y++)
        for (int x = 0; x < w; x++) {
            int i = y * w + x;
            float z = 1 / iz[i], X = (x - cx) / f * z, Y = (y - cy) / f * z;
            float a = m[0] * X + m[1] * Y + m[2] * z + m[3];
            float b = m[4] * X + m[5] * Y + m[6] * z + m[7];
            float c = m[8] * X + m[9] * Y + m[10] * z + m[11];
            if (off) {
                a += off[i * 3];
                b += off[i * 3 + 1];
                c += off[i * 3 + 2];
            }
            if (c < .02f) {
                p[i] = (V){-1e6f, -1e6f, -1};
                continue;
            }
            p[i].iz = 1 / c;
            p[i].x = a / c * F + CX;
            p[i].y = b / c * F + CY;
        }
}

/* across[i], down[i]: is the join to the next pixel cut? */
static void find_cuts(unsigned char *restrict across, unsigned char *restrict down, const float *restrict iz, int w, int h, float tol) {
    for (int y = 0; y < h; y++)
        for (int x = 0; x < w; x++) {
            int i = y * w + x;
            if (x + 1 < w) across[i] = cut(iz[i], iz[i + 1], x ? iz[i - 1] : iz[i], x + 2 < w ? iz[i + 2] : iz[i + 1], tol);
            if (y + 1 < h) down[i] = cut(iz[i], iz[i + w], y ? iz[i - w] : iz[i], y + 2 < h ? iz[i + 2 * w] : iz[i + w], tol);
        }
}

/* Draws two triangles for each square of four points, or one if the square is cut. Marks the points beside a cut. */
static void draw_sheet(const V *p, const float *rgb, const unsigned char *across, const unsigned char *down, unsigned char *edge,
                       int w, int h, float *zb, float *out, int W, int H) {
    for (int y = 0; y + 1 < h; y++)
        for (int x = 0; x + 1 < w; x++) {
            int a = y * w + x, b = a + 1, c = a + w, d = c + 1;
            if (p[a].iz < 0 || p[b].iz < 0 || p[c].iz < 0 || p[d].iz < 0) continue;
            int top = across[a], bottom = across[c], left = down[a], right = down[b];
            if (!top && !left && !bottom && !right) {
                tri(p, rgb, a, b, c, zb, out, W, H);
                tri(p, rgb, b, d, c, zb, out, W, H);
                continue;
            }
            edge[a] = edge[b] = edge[c] = edge[d] = 1;
            if (!top && !left) tri(p, rgb, a, b, c, zb, out, W, H);
            else if (!bottom && !right) tri(p, rgb, b, d, c, zb, out, W, H);
            else if (!top && !right) tri(p, rgb, a, b, d, zb, out, W, H);
            else if (!bottom && !left) tri(p, rgb, a, d, c, zb, out, W, H);
        }
}

/* A pixel beside a cut still covers its own small square. zoom: new focal length / old. */
static void draw_edges(const V *p, const float *rgb, const float *iz, const unsigned char *edge, int n, float zoom,
                       float *zb, float *out, int W, int H) {
    for (int i = 0; i < n; i++) {
        if (!edge[i] || p[i].iz < 0) continue;
        float s = fminf(zoom * (p[i].iz / iz[i]) * .53f, 6);
        int x0 = first(p[i].x - s), x1 = last(p[i].x + s, W), y0 = first(p[i].y - s), y1 = last(p[i].y + s, H);
        for (int y = y0; y <= y1; y++)
            for (int x = x0; x <= x1; x++) put(zb, out, y * W + x, p[i].iz, rgb + i * 3);
    }
}

/* rgb: key colours, iz: 1/depth, off: how far each point has swayed (world units, may be null).
   m: 3x4 matrix from key-camera space to new-camera space. f: focal length in key pixels, F: in new pixels.
   Fills out (colours) and zb (1/depth, 0 where nothing was drawn). Returns 1, or 0 if memory ran out. */
int warp(const float *restrict rgb, const float *restrict iz, const float *restrict off, int w, int h, const float *restrict m, float f, float F,
         float *restrict out, float *restrict zb, int W, int H, float tol) {
    size_t n = (size_t)w * h, N = (size_t)W * H;
    V *p = malloc(n * sizeof *p);
    unsigned char *across = calloc(n, 1), *down = calloc(n, 1), *edge = calloc(n, 1);
    int ok = p && across && down && edge;
    if (ok) {
        memset(zb, 0, N * sizeof *zb);
        memset(out, 0, N * 3 * sizeof *out);
        move_points(p, iz, off, w, h, m, f, F, W, H);
        find_cuts(across, down, iz, w, h, tol);
        draw_sheet(p, rgb, across, down, edge, w, h, zb, out, W, H);
        draw_edges(p, rgb, iz, edge, n, F / f, zb, out, W, H);
    }
    free(p);
    free(across);
    free(down);
    free(edge);
    return ok;
}

/* Edge pixels are a blend of both sides. Give each one the colour of the nearest clean pixel on its own side. */
void defringe(const float *restrict rgb, const float *restrict iz, int w, int h, float tol, float *restrict out) {
    static const int dx[8] = {1, -1, 0, 0, 1, 1, -1, -1}, dy[8] = {0, 0, 1, -1, 1, -1, 1, -1};
    memcpy(out, rgb, sizeof(float) * w * h * 3);
    for (int y = 2; y < h - 2; y++)
        for (int x = 2; x < w - 2; x++) {
            int i = y * w + x;
            for (int k = 0; k < 8; k++) {
                int step = dy[k] * w + dx[k], other = i + step, own = i - step, own2 = i - 2 * step;
                if (fabsf(iz[other] - iz[i]) <= 3 * tol * fmaxf(iz[other], iz[i])) continue;
                if (fabsf(iz[own] - iz[i]) >= tol * iz[i] || fabsf(iz[own2] - iz[i]) >= tol * 2 * iz[i]) continue;
                for (int c = 0; c < 3; c++) out[i * 3 + c] = rgb[own * 3 + c];
                break;
            }
        }
}
