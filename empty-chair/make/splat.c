/* Draws soft moving specks (snow, embers, dust) with a depth test.
   cc -O3 -march=native -ffast-math -shared -fPIC splat.c -o splat.so -lm
   p: n rows of x0 y0 x1 y1 radius iz r g b alpha. Light is added; alpha hides what is behind. */
#include <math.h>
void splat(const float *restrict p, int n, float *restrict img, const float *restrict iz, int W, int H) {
    for (int k = 0; k < n; k++, p += 10) {
        float r = p[4], R = r * 2.2f, dx = p[2] - p[0], dy = p[3] - p[1], L = dx * dx + dy * dy;
        int x0 = (int)fmaxf(fminf(p[0], p[2]) - R, 0), x1 = (int)fminf(fmaxf(p[0], p[2]) + R + 1, W - 1);
        int y0 = (int)fmaxf(fminf(p[1], p[3]) - R, 0), y1 = (int)fminf(fmaxf(p[1], p[3]) + R + 1, H - 1);
        for (int y = y0; y <= y1; y++)
            for (int x = x0; x <= x1; x++) {
                int i = y * W + x;
                if (iz[i] > p[5]) continue;
                float t = L > 1e-6f ? ((x - p[0]) * dx + (y - p[1]) * dy) / L : 0;
                t = t < 0 ? 0 : t > 1 ? 1 : t;
                float ex = x - p[0] - t * dx, ey = y - p[1] - t * dy, a = expf(-(ex * ex + ey * ey) / (r * r) * 1.4f);
                if (a < .01f) continue;
                float keep = 1 - a * p[9];
                for (int c = 0; c < 3; c++) img[i * 3 + c] = img[i * 3 + c] * keep + a * p[6 + c];
            }
    }
}
