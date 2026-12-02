TELA 640, 360, #0F172A;
ANIMA FPS 6;

VAR x = 90;
VAR y = 180;
VAR raio = 26;

QUADRO
    COR_FUNDO #0F172A;
    RETANGULO 0, 290, 640, 70, #1E293B;
    LINHA 90, 180, 550, 180, #334155;
    CIRCULO x, y, raio, #38BDF8;
    TEXTO "Passo 1: Posicao inicial" EM 24, 24, #F8FAFC;
FIM

x = 320;

QUADRO
    COR_FUNDO #0F172A;
    RETANGULO 0, 290, 640, 70, #1E293B;
    LINHA 90, 180, 550, 180, #334155;
    CIRCULO x, y, raio, #FACC15;
    TEXTO "Passo 2: Meio do trajeto" EM 24, 24, #FEF08A;
FIM

x = 550;

QUADRO
    COR_FUNDO #0F172A;
    RETANGULO 0, 290, 640, 70, #1E293B;
    LINHA 90, 180, 550, 180, #334155;
    CIRCULO x, y, raio, #22C55E;
    TEXTO "Passo 3: Destino final" EM 24, 24, #86EFAC;
FIM

SALVA "animacao_suave.png";
