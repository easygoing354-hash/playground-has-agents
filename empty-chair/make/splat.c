/* Draws soft moving specks (snow, embers, dust) with a depth test.
   cc -O3 -march=native -ffast-math -shared -fPIC splat.c -o splat.so -lm
   p: n rows of x0 y0 x1 y1 radius iz r g b alpha. Light is added; alpha hides what is behind. */
#include <math.h>

void splat(const float *restrict p, int n, float *restrict img, const float *restrict iz, int W, int H) {
    for (int k = 0; k < n; k++, p += 10) {
        float ax = p[0], ay = p[1], bx = p[2], by = p[3], r = p[4], near = p[5], alpha = p[9];
        const float *color = p + 6;
        float dx = bx - ax, dy = by - ay, L = dx * dx + dy * dy, reach = r * 2.2f;
        int x0 = (int)fmaxf(fminf(ax, bx) - reach, 0), x1 = (int)fminf(fmaxf(ax, bx) + reach + 1, W - 1);
        int y0 = (int)fmaxf(fminf(ay, by) - reach, 0), y1 = (int)fminf(fmaxf(ay, by) + reach + 1, H - 1);
        for (int y = y0; y <= y1; y++)
            for (int x = x0; x <= x1; x++) {
                int i = y * W + x;
                if (iz[i] > near) continue;
                /* t: how far along its path the speck passes closest to this pixel, 0 to 1 */
                float t = L > 1e-6f ? ((x - ax) * dx + (y - ay) * dy) / L : 0;
                t = fminf(fmaxf(t, 0), 1);
                float ex = x - ax - t * dx, ey = y - ay - t * dy;
                float a = expf(-(ex * ex + ey * ey) / (r * r) * 1.4f);
                if (a < .01f) continue;
                float keep = 1 - a * alpha;
                for (int c = 0; c < 3; c++) img[i * 3 + c] = img[i * 3 + c] * keep + a * color[c];
            }
    }
}
