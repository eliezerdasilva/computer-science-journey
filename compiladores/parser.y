/* Garante que o header gerado pelo Bison (parser.tab.h) conheça AstNode */
%code requires {
#include "ast.h"
}

%{
/* Headers usados nas ações em C das regras gramaticais */
#include "ast.h"
#include "semantic.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* Funções e variáveis externas vindas do lexer (lexer.l) e tratamento de erro */
extern int yylex(void);
extern int linha_atual;
void yyerror(const char *s);

/* Raiz final da AST e flag de erro sintático compartilhadas com main.c */
AstNode *raiz = NULL;
int tem_erro = 0;
%}

/* Tipos possíveis que um token ou regra da gramática pode carregar em $$ / $1, $2... */
%union {
    double num;      /* valor numérico (token NUM) */
    char *str;       /* texto/nome/cor alocado (IDENT, STRING, COR) */
    AstNode *node;   /* ponteiro para nó da AST */
}

/* Tokens (símbolos terminais produzidos pelo lexer) */
%token TELA PIXEL LINHA RETANGULO CIRCULO TEXTO COR_FUNDO ANIMA SALVA
%token VAR SE SENAO FIM REPETE VEZES MOVE PARA EM SEGUNDOS QUADRO FPS
%token E OU NAO
%token ATRIB EQ NE LT GT LE GE
%token <str> IDENT STRING COR
%token <num> NUM

/* Não-terminais que retornam um nó da AST (AstNode *) */
%type <node> programa lista_cmds cmd desenho controle animacao
%type <node> expressao expr_logica expr_rel expr_arit expr_termo expr_fator

/* Precedência e associatividade dos operadores (do menor para o maior) */
%left OU
%left E
%nonassoc NAO
%nonassoc EQ NE LT GT LE GE
%left '+' '-'
%left '*' '/' '%'
%right UMINUS

%%

/* Símbolo inicial: transforma o bloco temporário de comandos no nó raiz AST_PROGRAMA */
programa:
    lista_cmds  {
        raiz = ast_novo(AST_PROGRAMA, $1->u.bloco.n ? $1->u.bloco.n : 1);
        raiz->u.programa.n = $1->u.bloco.n;
        for (int i = 0; i < $1->u.bloco.n; i++)
            raiz->u.programa.itens[i] = $1->u.bloco.itens[i];
        /* Libera apenas a estrutura do bloco temporário; os nós filhos seguem na raiz */
        free($1->u.bloco.itens);
        free($1);
        $$ = raiz;
    }
  ;

/* Acumula comandos em sequência dentro de um nó temporário AST_BLOCO */
lista_cmds:
    /* vazio */             { $$ = ast_novo(AST_BLOCO, 4); }
  | lista_cmds cmd          { ast_bloco_push($1, $2); $$ = $1; }
  ;

/* Comandos gerais da linguagem: desenho, controle, animação, declaração e atribuição */
cmd:
    desenho ';'             { $$ = $1; }
  | controle                { $$ = $1; }
  | animacao                { $$ = $1; }
  | VAR IDENT ATRIB expressao ';'
        /* Cria nó AST_VAR com nome da variável e expressão inicial */
        { AstNode *n = ast_novo(AST_VAR, 0); n->linha = linha_atual;
          n->u.var.nome = $2; n->u.var.expr = $4; $$ = n; }
  | IDENT ATRIB expressao ';'
        /* Cria nó AST_ATRIBUICAO para atualizar o valor de uma variável */
        { AstNode *n = ast_novo(AST_ATRIBUICAO, 0); n->linha = linha_atual;
          n->u.atrib.nome = $1; n->u.atrib.expr = $3; $$ = n; }
  ;

/* Primitivas de desenho, cor de fundo e salvamento: montam nós com expressões e cor RGB */
desenho:
    TELA expressao ',' expressao ',' COR
        { AstNode *n = ast_novo(AST_TELA, 0); n->linha = linha_atual;
          n->u.tela.w = $2; n->u.tela.h = $4;
          n->u.tela.cor = (int)ast_cor($6, linha_atual)->u.num; $$ = n; }
  | PIXEL expressao ',' expressao ',' COR
        { AstNode *n = ast_novo(AST_PIXEL, 0); n->linha = linha_atual;
          n->u.pixel.x = $2; n->u.pixel.y = $4;
          n->u.pixel.cor = (int)ast_cor($6, linha_atual)->u.num; $$ = n; }
  | LINHA expressao ',' expressao ',' expressao ',' expressao ',' COR
        { AstNode *n = ast_novo(AST_LINHA, 0); n->linha = linha_atual;
          n->u.linha.x1=$2; n->u.linha.y1=$4; n->u.linha.x2=$6; n->u.linha.y2=$8;
          n->u.linha.cor = (int)ast_cor($10, linha_atual)->u.num; $$ = n; }
  | RETANGULO expressao ',' expressao ',' expressao ',' expressao ',' COR
        { AstNode *n = ast_novo(AST_RETANGULO, 0); n->linha = linha_atual;
          n->u.retangulo.x=$2; n->u.retangulo.y=$4; n->u.retangulo.w=$6; n->u.retangulo.h=$8;
          n->u.retangulo.cor = (int)ast_cor($10, linha_atual)->u.num; $$ = n; }
  | CIRCULO expressao ',' expressao ',' expressao ',' COR
        { AstNode *n = ast_novo(AST_CIRCULO, 0); n->linha = linha_atual;
          n->u.circulo.cx=$2; n->u.circulo.cy=$4; n->u.circulo.r=$6;
          n->u.circulo.cor = (int)ast_cor($8, linha_atual)->u.num; $$ = n; }
  | TEXTO STRING EM expressao ',' expressao ',' COR
        { AstNode *n = ast_novo(AST_TEXTO, 0); n->linha = linha_atual;
          n->u.texto.texto = $2; n->u.texto.x = $4; n->u.texto.y = $6;
          n->u.texto.cor = (int)ast_cor($8, linha_atual)->u.num; $$ = n; }
  | COR_FUNDO COR
        { AstNode *n = ast_novo(AST_COR_FUNDO, 0); n->linha = linha_atual;
          n->u.cor_fundo.cor = (int)ast_cor($2, linha_atual)->u.num; $$ = n; }
  | SALVA STRING
        { AstNode *n = ast_novo(AST_SALVA, 0); n->linha = linha_atual;
          n->u.salva.arquivo = $2; $$ = n; }
  ;

/* Estruturas de fluxo: condicional SE/SENAO e laço REPETE */
controle:
    SE expressao lista_cmds FIM
        /* SE sem SENAO: ponteiro senao fica NULL */
        { AstNode *n = ast_novo(AST_SE, 0); n->linha = linha_atual;
          n->u.se.cond = $2; n->u.se.entao = $3; n->u.se.senao = NULL; $$ = n; }
  | SE expressao lista_cmds SENAO lista_cmds FIM
        /* SE com SENAO: liga condição, bloco verdadeiro e bloco falso */
        { AstNode *n = ast_novo(AST_SE, 0); n->linha = linha_atual;
          n->u.se.cond = $2; n->u.se.entao = $3; n->u.se.senao = $5; $$ = n; }
  | REPETE expressao VEZES lista_cmds FIM
        /* REPETE: guarda expressão de repetições e bloco do corpo */
        { AstNode *n = ast_novo(AST_REPETE, 0); n->linha = linha_atual;
          n->u.repete.vezes = $2; n->u.repete.corpo = $4; $$ = n; }
  ;

/* Comandos ligados a animação: FPS, deslocamento MOVE e blocos QUADRO */
animacao:
    ANIMA FPS NUM ';'
        { AstNode *n = ast_novo(AST_ANIMA, 0); n->linha = linha_atual;
          n->u.anima.fps = (int)$3; $$ = n; }
  | MOVE IDENT PARA '(' expressao ',' expressao ')' EM expressao SEGUNDOS ';'
        { AstNode *n = ast_novo(AST_MOVE, 0); n->linha = linha_atual;
          n->u.move.alvo = $2; n->u.move.x = $5; n->u.move.y = $7;
          n->u.move.segundos = $10; $$ = n; }
  | QUADRO lista_cmds FIM
        { AstNode *n = ast_novo(AST_QUADRO, 0); n->linha = linha_atual;
          n->u.quadro.corpo = $2; $$ = n; }
  ;

/* Ponto de entrada de qualquer expressão */
expressao: expr_logica { $$ = $1; } ;

/* Expressões lógicas: OU, E e negação NAO */
expr_logica:
    expr_logica OU expr_logica   { $$ = ast_binop(OP_OR,  $1, $3, linha_atual); }
  | expr_logica E  expr_logica   { $$ = ast_binop(OP_AND, $1, $3, linha_atual); }
  | NAO expr_logica              { $$ = ast_unop(OP_NOT, $2, linha_atual); }
  | expr_rel                     { $$ = $1; }
  ;

/* Expressões relacionais de igualdade e comparação */
expr_rel:
    expr_rel EQ expr_rel   { $$ = ast_binop(OP_EQ, $1, $3, linha_atual); }
  | expr_rel NE expr_rel   { $$ = ast_binop(OP_NE, $1, $3, linha_atual); }
  | expr_rel LT expr_rel   { $$ = ast_binop(OP_LT, $1, $3, linha_atual); }
  | expr_rel GT expr_rel   { $$ = ast_binop(OP_GT, $1, $3, linha_atual); }
  | expr_rel LE expr_rel   { $$ = ast_binop(OP_LE, $1, $3, linha_atual); }
  | expr_rel GE expr_rel   { $$ = ast_binop(OP_GE, $1, $3, linha_atual); }
  | expr_arit              { $$ = $1; }
  ;

/* Adição e subtração */
expr_arit:
    expr_arit '+' expr_termo   { $$ = ast_binop(OP_ADD, $1, $3, linha_atual); }
  | expr_arit '-' expr_termo   { $$ = ast_binop(OP_SUB, $1, $3, linha_atual); }
  | expr_termo                 { $$ = $1; }
  ;

/* Multiplicação, divisão e resto da divisão (precedência maior que + e -) */
expr_termo:
    expr_termo '*' expr_fator  { $$ = ast_binop(OP_MUL, $1, $3, linha_atual); }
  | expr_termo '/' expr_fator  { $$ = ast_binop(OP_DIV, $1, $3, linha_atual); }
  | expr_termo '%' expr_fator  { $$ = ast_binop(OP_MOD, $1, $3, linha_atual); }
  | expr_fator                 { $$ = $1; }
  ;

/* Elementos básicos e agrupamento: números, variáveis, parênteses e menos unário */
expr_fator:
    NUM                        { $$ = ast_num($1, linha_atual); }
  | IDENT                      { $$ = ast_ident($1, linha_atual); }
  | '(' expressao ')'          { $$ = $2; }
  | '-' expr_fator %prec UMINUS { $$ = ast_unop(OP_NEG, $2, linha_atual); }
  ;

%%

/* Callback chamado pelo Bison quando ocorre um erro de sintaxe */
void yyerror(const char *s) {
    fprintf(stderr, "Erro sintático (linha %d): %s\n", linha_atual, s);
    tem_erro = 1;
}
```[cite: 3, 9, 10]