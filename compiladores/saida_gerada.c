#include <stdio.h>
#include <stdlib.h>
#include <gd.h>
#include <gdfontmb.h>
#include <gdfonts.h>

static int cor_gd(gdImagePtr img, int rgb) {
    int r = (rgb >> 16) & 0xFF;
    int g = (rgb >> 8) & 0xFF;
    int b = rgb & 0xFF;
    return gdImageColorResolve(img, r, g, b);
}

int main(void) {
    double v[256] = {0};
    gdImagePtr canvas = NULL;
    int largura = 640, altura = 480;
    double fps = 12.0;
    int delay_cs = 8;
    char arquivo_png[512] = "saida.png";

    largura = (int)((100));
    altura = (int)((100));
    if (largura < 1) largura = 1;
    if (altura < 1) altura = 1;
    if (canvas) gdImageDestroy(canvas);
    canvas = gdImageCreateTrueColor(largura, altura);
    gdImageFilledRectangle(canvas, 0, 0, largura - 1, altura - 1, cor_gd(canvas, 0xFFFFFF));
    v[0] = (10);
    v[1] = (10);
    v[1] = (5);
    if (canvas) gdImageFilledRectangle(canvas, 0, 0, largura - 1, altura - 1, cor_gd(canvas, 0x000000));
    if (canvas) {
        int _d = (int)(2 * ((20)));
        if (_d < 1) _d = 1;
        gdImageFilledEllipse(canvas, (int)((50)), (int)((50)), _d, _d, cor_gd(canvas, 0xFF0000));
    }
    if (canvas) {
        int _d = (int)(2 * ((20)));
        if (_d < 1) _d = 1;
        gdImageFilledEllipse(canvas, (int)((50)), (int)((50)), _d, _d, cor_gd(canvas, 0xFF0000));
    }
    snprintf(arquivo_png, sizeof(arquivo_png), "/tmp/teste.png");

    if (canvas) {
        FILE *fp = fopen(arquivo_png, "wb");
        if (fp) {
            gdImagePng(canvas, fp);
            fclose(fp);
        }
        gdImageDestroy(canvas);
    }

    char cmd_abrir[1024];
    snprintf(cmd_abrir, sizeof(cmd_abrir), "xdg-open \"%s\" >/dev/null 2>&1 &", arquivo_png);
    system(cmd_abrir);
    return 0;
}
