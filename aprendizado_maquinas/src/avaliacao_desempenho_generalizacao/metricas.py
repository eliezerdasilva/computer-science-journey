"""Módulo de métricas de avaliação de classificação (implementação manual, sem sklearn.metrics)."""
import numpy as np
 
 
def _div(a, b):
    """Divisão segura: retorna 0.0 se o denominador for zero."""
    return a / b if b != 0 else 0.0
 
 
def padronizar_rotulos(v, positivo=1):
    """Converte rótulos {-1,+1} ou {0,1} para {0,1}, com 1 = classe Positiva."""
    v = np.asarray(v).ravel()
    return (v == positivo).astype(int)
 
 
def matriz_confusao(y_real, y_prev):
    """Contagem explícita de VP, VN, FP, FN (y_real e y_prev em {0,1}, 1 = positivo)."""
    vp = vn = fp = fn = 0
    for r, p in zip(y_real, y_prev):
        if r == 1 and p == 1:
            vp += 1
        elif r == 0 and p == 0:
            vn += 1
        elif r == 0 and p == 1:
            fp += 1
        else:
            fn += 1
    return vp, vn, fp, fn
 
 
def calcular_metricas(vp, vn, fp, fn):
    acur = _div(vp + vn, vp + vn + fp + fn)
    prec = _div(vp, vp + fp)
    revo = _div(vp, vp + fn)
    espe = _div(vn, vn + fp)
    f1 = _div(2 * prec * revo, prec + revo)
    return dict(acur=acur, prec=prec, revo=revo, espe=espe, f1=f1)
 
 
def avaliar(y_real, y_prev, titulo=""):
    """Recebe vetores reais e previstos (já em {0,1}), exibe matriz de confusão e métricas."""
    vp, vn, fp, fn = matriz_confusao(y_real, y_prev)
    m = calcular_metricas(vp, vn, fp, fn)
    print(f"--- {titulo} ---")
    print("Matriz de Confusão:")
    print(f"                 Previsto +   Previsto -")
    print(f"  Real +         VP = {vp:<5d}    FN = {fn:<5d}")
    print(f"  Real -         FP = {fp:<5d}    VN = {vn:<5d}")
    print(f"Acurácia     : {m['acur']:.3f}")
    print(f"Precisão     : {m['prec']:.3f}")
    print(f"Revocação    : {m['revo']:.3f}")
    print(f"Especificid. : {m['espe']:.3f}")
    print(f"F1-Score     : {m['f1']:.3f}")
    return dict(vp=vp, vn=vn, fp=fp, fn=fn, **m)
 
 
def teste_modulo():
    """Exemplo 1 da aula (10 pacientes, positivo = 1)."""
    real = [1, 1, 1, 1, 0, 0, 0, 0, 0, 0]
    prev = [1, 1, 1, 0, 1, 0, 0, 0, 0, 0]
    return avaliar(real, prev, "Teste do módulo - Exemplo 1")
 
 
if __name__ == "__main__":
    teste_modulo()
 