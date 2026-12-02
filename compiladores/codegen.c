#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "ast.h"

/* Mapeamento simples de variaveis da DSL para indices do array em C */
static char *nomes_vars[256];
static int num_vars = 0;

static int indice_var(const char *nome) {
    for (int i = 0; i < num_vars; i++) {
        if (strcmp(nomes_vars[i], nome) == 0) {
            return i;
        }
    }
    if (num_vars < 256) {
        nomes_vars[num_vars] = strdup(nome);
        return num_vars++;
    }
    return 0;
}

static void limpa_vars_codegen(void) {
    for (int i = 0; i < num_vars; i++) {
        free(nomes_vars[i]);
        nomes_vars[i] = NULL;
    }
    num_vars = 0;
}

/* Verifica se a AST possui algum comando de animacao (ANIMA, QUADRO ou MOVE) */
static int tem_animacao(AstNode *n) {
    if (!n) return 0;

    switch (n->tipo) {
        case AST_ANIMA:
        case AST_QUADRO:
        case AST_MOVE:
            return 1;

        case AST_PROGRAMA:
            for (int i = 0; i < n->u.programa.n; i++) {
                if (tem_animacao(n->u.programa.itens[i])) return 1;
            }
            return 0;

        case AST_BLOCO:
            for (int i = 0; i < n->u.bloco.n; i++) {
                if (tem_animacao(n->u.bloco.itens[i])) return 1;
            }
            return 0;

        case AST_SE:
            if (tem_animacao(n->u.se.entao)) return 1;
            if (n->u.se.senao && tem_animacao(n->u.se.senao)) return 1;
            return 0;

        case AST_REPETE:
            return tem_animacao(n->u.repete.corpo);

        default:
            return 0;
    }
}

/* Emite expressoes da DSL convertidas para expressao valida em C */
static void emite_expr(FILE *out, AstNode *e) {
    if (!e) {
        fprintf(out, "0");
        return;
    }

    switch (e->tipo) {
        case AST_NUM:
            fprintf(out, "(%.6g)", e->u.num);
            break;

        case AST_IDENT: {
            int idx = indice_var(e->u.ident);
            fprintf(out, "(v[%d])", idx);
            break;
        }

        case AST_UNOP:
            if (e->u.unop.op == OP_NEG) {
                fprintf(out, "(-");
                emite_expr(out, e->u.unop.operando);
                fprintf(out, ")");
            } else {
                fprintf(out, "(!");
                emite_expr(out, e->u.unop.operando);
                fprintf(out, ")");
            }
            break;

        case AST_BINOP: {
            const char *op_c = "+";
            switch (e->u.binop.op) {
                case OP_ADD: op_c = "+";  break;
                case OP_SUB: op_c = "-";  break;
                case OP_MUL: op_c = "*";  break;
                case OP_DIV: op_c = "/";  break;
                case OP_MOD: op_c = "%%"; break;
                case OP_EQ:  op_c = "=="; break;
                case OP_NE:  op_c = "!="; break;
                case OP_LT:  op_c = "<";  break;
                case OP_LE:  op_c = "<="; break;
                case OP_GT:  op_c = ">";  break;
                case OP_GE:  op_c = ">="; break;
                case OP_AND: op_c = "&&"; break;
                case OP_OR:  op_c = "||"; break;
                default:     op_c = "+";  break;
            }
            fprintf(out, "(");
            emite_expr(out, e->u.binop.esq);
            fprintf(out, " %s ", op_c);
            emite_expr(out, e->u.binop.dir);
            fprintf(out, ")");
            break;
        }

        default:
            fprintf(out, "0");
            break;
    }
}

static void emite_bloco(FILE *out, AstNode *bloco, int anim_ativa);

/* Emite um comando individual da DSL traduzido para C + libgd */
static void emite_cmd(FILE *out, AstNode *n, int anim_ativa) {
    if (!n) return;

    switch (n->tipo) {
        case AST_VAR: {
            int idx = indice_var(n->u.var.nome);
            fprintf(out, "    v[%d] = ", idx);
            emite_expr(out, n->u.var.expr);
            fprintf(out, ";\n");
            break;
        }

        case AST_ATRIBUICAO: {
            int idx = indice_var(n->u.atrib.nome);
            fprintf(out, "    v[%d] = ", idx);
            emite_expr(out, n->u.atrib.expr);
            fprintf(out, ";\n");
            break;
        }

        case AST_TELA:
            fprintf(out, "    largura = (int)(");
            emite_expr(out, n->u.tela.w);
            fprintf(out, ");\n");
            fprintf(out, "    altura = (int)(");
            emite_expr(out, n->u.tela.h);
            fprintf(out, ");\n");
            fprintf(out, "    if (largura < 1) largura = 1;\n");
            fprintf(out, "    if (altura < 1) altura = 1;\n");
            fprintf(out, "    if (canvas) gdImageDestroy(canvas);\n");
            fprintf(out, "    canvas = gdImageCreateTrueColor(largura, altura);\n");
            fprintf(out, "    gdImageFilledRectangle(canvas, 0, 0, largura - 1, altura - 1, cor_gd(canvas, 0x%06X));\n", n->u.tela.cor);
            break;

        case AST_COR_FUNDO:
            fprintf(out, "    if (canvas) gdImageFilledRectangle(canvas, 0, 0, largura - 1, altura - 1, cor_gd(canvas, 0x%06X));\n", n->u.cor_fundo.cor);
            break;

        case AST_PIXEL:
            fprintf(out, "    if (canvas) gdImageSetPixel(canvas, (int)(");
            emite_expr(out, n->u.pixel.x);
            fprintf(out, "), (int)(");
            emite_expr(out, n->u.pixel.y);
            fprintf(out, "), cor_gd(canvas, 0x%06X));\n", n->u.pixel.cor);
            break;

        case AST_LINHA:
            fprintf(out, "    if (canvas) gdImageLine(canvas, (int)(");
            emite_expr(out, n->u.linha.x1);
            fprintf(out, "), (int)(");
            emite_expr(out, n->u.linha.y1);
            fprintf(out, "), (int)(");
            emite_expr(out, n->u.linha.x2);
            fprintf(out, "), (int)(");
            emite_expr(out, n->u.linha.y2);
            fprintf(out, "), cor_gd(canvas, 0x%06X));\n", n->u.linha.cor);
            break;

        case AST_RETANGULO:
            fprintf(out, "    if (canvas) {\n");
            fprintf(out, "        int _rx = (int)(");
            emite_expr(out, n->u.retangulo.x);
            fprintf(out, ");\n");
            fprintf(out, "        int _ry = (int)(");
            emite_expr(out, n->u.retangulo.y);
            fprintf(out, ");\n");
            fprintf(out, "        int _rw = (int)(");
            emite_expr(out, n->u.retangulo.w);
            fprintf(out, ");\n");
            fprintf(out, "        int _rh = (int)(");
            emite_expr(out, n->u.retangulo.h);
            fprintf(out, ");\n");
            fprintf(out, "        if (_rw < 1) _rw = 1;\n");
            fprintf(out, "        if (_rh < 1) _rh = 1;\n");
            fprintf(out, "        gdImageFilledRectangle(canvas, _rx, _ry, _rx + _rw, _ry + _rh, cor_gd(canvas, 0x%06X));\n", n->u.retangulo.cor);
            fprintf(out, "    }\n");
            break;

        case AST_CIRCULO:
            fprintf(out, "    if (canvas) {\n");
            fprintf(out, "        int _d = (int)(2 * (");
            emite_expr(out, n->u.circulo.r);
            fprintf(out, "));\n");
            fprintf(out, "        if (_d < 1) _d = 1;\n");
            fprintf(out, "        gdImageFilledEllipse(canvas, (int)(");
            emite_expr(out, n->u.circulo.cx);
            fprintf(out, "), (int)(");
            emite_expr(out, n->u.circulo.cy);
            fprintf(out, "), _d, _d, cor_gd(canvas, 0x%06X));\n", n->u.circulo.cor);
            fprintf(out, "    }\n");
            break;

        case AST_TEXTO:
            fprintf(out, "    if (canvas) gdImageString(canvas, gdFontGetMediumBold(), (int)(");
            emite_expr(out, n->u.texto.x);
            fprintf(out, "), (int)(");
            emite_expr(out, n->u.texto.y);
            fprintf(out, "), (unsigned char *)(\"%s\"), cor_gd(canvas, 0x%06X));\n",
                    n->u.texto.texto ? n->u.texto.texto : "", n->u.texto.cor);
            break;

        case AST_SE:
            fprintf(out, "    if (");
            emite_expr(out, n->u.se.cond);
            fprintf(out, ") {\n");
            emite_bloco(out, n->u.se.entao, anim_ativa);
            fprintf(out, "    }");
            if (n->u.se.senao) {
                fprintf(out, " else {\n");
                emite_bloco(out, n->u.se.senao, anim_ativa);
                fprintf(out, "    }");
            }
            fprintf(out, "\n");
            break;

        case AST_REPETE:
            fprintf(out, "    for (int _rep = 0; _rep < (int)(");
            emite_expr(out, n->u.repete.vezes);
            fprintf(out, "); _rep++) {\n");
            emite_bloco(out, n->u.repete.corpo, anim_ativa);
            fprintf(out, "    }\n");
            break;

        case AST_ANIMA:
            /* Delay em centesimos de segundo (unidade usada pelo formato GIF na libgd) */
            fprintf(out, "    fps = (%d > 0) ? %d.0 : 12.0;\n", n->u.anima.fps, n->u.anima.fps);
            fprintf(out, "    delay_cs = (int)(100.0 / fps);\n");
            fprintf(out, "    if (delay_cs < 1) delay_cs = 1;\n");
            break;

        case AST_QUADRO:
            fprintf(out, "    /* --- Inicio de QUADRO --- */\n");
            emite_bloco(out, n->u.quadro.corpo, anim_ativa);
            if (anim_ativa) {
                fprintf(out, "    adicionar_quadro_gif(canvas, gif_out, &gif_iniciado, largura, altura, delay_cs);\n");
            }
            fprintf(out, "    /* --- Fim de QUADRO --- */\n");
            break;

        case AST_MOVE: {
            int idx_alvo = indice_var(n->u.move.alvo);
            fprintf(out, "    {\n");
            fprintf(out, "        double _dur = ");
            emite_expr(out, n->u.move.segundos);
            fprintf(out, ";\n");
            fprintf(out, "        double _x_alvo = ");
            emite_expr(out, n->u.move.x);
            fprintf(out, ";\n");
            fprintf(out, "        double _y_alvo = ");
            emite_expr(out, n->u.move.y);
            fprintf(out, ";\n");
            fprintf(out, "        int _passos = (int)(_dur * fps);\n");
            fprintf(out, "        if (_passos < 1) _passos = 1;\n");
            fprintf(out, "        double _x_ini = v[%d];\n", idx_alvo);
            fprintf(out, "        for (int _p = 1; _p <= _passos; _p++) {\n");
            fprintf(out, "            double _t = (double)_p / (double)_passos;\n");
            fprintf(out, "            v[%d] = _x_ini + (_x_alvo - _x_ini) * _t;\n", idx_alvo);
            fprintf(out, "            (void)_y_alvo;\n");
            if (anim_ativa) {
                fprintf(out, "            adicionar_quadro_gif(canvas, gif_out, &gif_iniciado, largura, altura, delay_cs);\n");
            }
            fprintf(out, "        }\n");
            fprintf(out, "    }\n");
            break;
        }

        case AST_SALVA:
            fprintf(out, "    snprintf(arquivo_png, sizeof(arquivo_png), \"%s\");\n",
                    n->u.salva.arquivo ? n->u.salva.arquivo : "saida.png");
            break;

        default:
            break;
    }
}

static void emite_bloco(FILE *out, AstNode *bloco, int anim_ativa) {
    if (!bloco) return;
    for (int i = 0; i < bloco->u.bloco.n; i++) {
        emite_cmd(out, bloco->u.bloco.itens[i], anim_ativa);
    }
}

int executar_programa(AstNode *raiz) {
    if (!raiz || raiz->tipo != AST_PROGRAMA) return 1;

    FILE *out = fopen("saida_gerada.c", "w");
    if (!out) {
        perror("Erro ao criar saida_gerada.c");
        return 1;
    }

    int anim_ativa = tem_animacao(raiz);
    limpa_vars_codegen();

    /* Cabecalhos e auxiliares do programa C gerado */
    fprintf(out, "#include <stdio.h>\n");
    fprintf(out, "#include <stdlib.h>\n");
    fprintf(out, "#include <gd.h>\n");
    fprintf(out, "#include <gdfontmb.h>\n");
    fprintf(out, "#include <gdfonts.h>\n\n");

    fprintf(out, "static int cor_gd(gdImagePtr img, int rgb) {\n");
    fprintf(out, "    int r = (rgb >> 16) & 0xFF;\n");
    fprintf(out, "    int g = (rgb >> 8) & 0xFF;\n");
    fprintf(out, "    int b = rgb & 0xFF;\n");
    fprintf(out, "    return gdImageColorResolve(img, r, g, b);\n");
    fprintf(out, "}\n\n");

    if (anim_ativa) {
        fprintf(out, "static void adicionar_quadro_gif(gdImagePtr canvas, FILE *gif_out, int *gif_iniciado,\n");
        fprintf(out, "                                 int largura, int altura, int delay_cs) {\n");
        fprintf(out, "    if (!canvas || !gif_out || largura < 1 || altura < 1) return;\n");
        fprintf(out, "    if (!(*gif_iniciado)) {\n");
        fprintf(out, "        gdImageGifAnimBegin(canvas, gif_out, 1, 0);\n");
        fprintf(out, "        *gif_iniciado = 1;\n");
        fprintf(out, "    }\n");
        fprintf(out, "    gdImageGifAnimAdd(canvas, gif_out, 1, 0, 0, delay_cs, gdDisposalNone, NULL);\n");
        fprintf(out, "}\n\n");
    }

    fprintf(out, "int main(void) {\n");
    fprintf(out, "    double v[256] = {0};\n");
    fprintf(out, "    gdImagePtr canvas = NULL;\n");
    fprintf(out, "    int largura = 640, altura = 480;\n");
    fprintf(out, "    double fps = 12.0;\n");
    fprintf(out, "    int delay_cs = 8;\n");
    fprintf(out, "    char arquivo_png[512] = \"saida.png\";\n");

    if (anim_ativa) {
        fprintf(out, "    FILE *gif_out = fopen(\"animacao.gif\", \"wb\");\n");
        fprintf(out, "    int gif_iniciado = 0;\n");
    }
    fprintf(out, "\n");

    /* Percorre todos os comandos da raiz */
    for (int i = 0; i < raiz->u.programa.n; i++) {
        emite_cmd(out, raiz->u.programa.itens[i], anim_ativa);
    }

    if (anim_ativa) {
        fprintf(out, "\n    if (gif_out) {\n");
        fprintf(out, "        if (gif_iniciado) gdImageGifAnimEnd(gif_out);\n");
        fprintf(out, "        fclose(gif_out);\n");
        fprintf(out, "    }\n");
    }

    fprintf(out, "\n    if (canvas) {\n");
    fprintf(out, "        FILE *fp = fopen(arquivo_png, \"wb\");\n");
    fprintf(out, "        if (fp) {\n");
    fprintf(out, "            gdImagePng(canvas, fp);\n");
    fprintf(out, "            fclose(fp);\n");
    fprintf(out, "        }\n");
    fprintf(out, "        gdImageDestroy(canvas);\n");
    fprintf(out, "    }\n\n");

    if (anim_ativa) {
        fprintf(out, "    system(\"xdg-open animacao.gif >/dev/null 2>&1 &\");\n");
    } else {
        fprintf(out, "    char cmd_abrir[1024];\n");
        fprintf(out, "    snprintf(cmd_abrir, sizeof(cmd_abrir), \"xdg-open \\\"%%s\\\" >/dev/null 2>&1 &\", arquivo_png);\n");
        fprintf(out, "    system(cmd_abrir);\n");
    }

    fprintf(out, "    return 0;\n");
    fprintf(out, "}\n");

    fclose(out);
    limpa_vars_codegen();

    /* Etapa one-step: compila o C gerado com gcc + libgd e executa o binario */
    int rc_gcc = system("gcc -O2 -o saida_gerada saida_gerada.c -lgd -lm");
    if (rc_gcc != 0) {
        fprintf(stderr, "Erro ao compilar saida_gerada.c com gcc.\n");
        return 1;
    }

    int rc_run = system("./saida_gerada");
    return (rc_run == 0) ? 0 : 1;
}