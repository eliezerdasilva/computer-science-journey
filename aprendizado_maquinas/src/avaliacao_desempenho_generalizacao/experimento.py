"""Protocolo experimental (3 etapas) - ADALINE vs MLP no dataset cancer_mama.csv."""
import sys
import numpy as np
import pandas as pd
from metricas import avaliar, teste_modulo, padronizar_rotulos
from adaline import ADALINE
from mlp import MLP

CSV = sys.argv[1] if len(sys.argv) > 1 else "cancer_mama.csv"
SEMENTE = 42
FRACAO_TREINO = 0.70


def dividir_estratificado(y, frac, seed):
    """Embaralha mantendo a proporção das classes. Retorna índices de treino e teste."""
    rng = np.random.RandomState(seed)
    tr, te = [], []
    for c in np.unique(y):
        idx = rng.permutation(np.where(y == c)[0])
        k = int(round(frac * len(idx)))
        tr += list(idx[:k]); te += list(idx[k:])
    return rng.permutation(tr), rng.permutation(te)


def zscore_fit(X):
    mu, sd = X.mean(axis=0), X.std(axis=0)
    sd[sd == 0] = 1.0
    return mu, sd


def rodar(nome, fabrica, X, y01):
    y = 2 * y01 - 1                        # rótulos -1/+1 para treino
    print("=" * 60); print(f"MODELO: {nome}  (semente {SEMENTE}, classe Positiva = maligno=1)"); print("=" * 60)
    res = {}

    # Etapa 1: 100% treino / 100% avaliação (normalização com todos os dados)
    mu, sd = zscore_fit(X)
    Xn = (X - mu) / sd
    m = fabrica().treinar(Xn, y)
    res[1] = avaliar(y01, padronizar_rotulos(m._predicao(Xn)), f"{nome} - Etapa 1 (completo 100%)")

    # Divisão fixa 70/30 (mesma para os dois modelos)
    tr, te = dividir_estratificado(y01, FRACAO_TREINO, SEMENTE)
    print(f"\nTreino: {len(tr)} amostras | Teste: {len(te)} amostras")
    print(f"Malignos no treino: {y01[tr].sum()} | no teste: {y01[te].sum()}")

    # Etapa 2: pesos reinicializados, normalização só com o treino
    mu, sd = zscore_fit(X[tr])
    Xtr, Xte = (X[tr] - mu) / sd, (X[te] - mu) / sd
    m = fabrica().treinar(Xtr, y[tr])
    res[2] = avaliar(y01[tr], padronizar_rotulos(m._predicao(Xtr)), f"{nome} - Etapa 2 (treino 70%)")

    # Etapa 3: mesmos pesos, sem retreinar
    res[3] = avaliar(y01[te], padronizar_rotulos(m._predicao(Xte)), f"{nome} - Etapa 3 (teste 30%)")
    return res


def tabela(nome, res):
    print(f"\nTabela - {nome}")
    print(f"{'Etapa':<20}{'VP':>4}{'VN':>5}{'FP':>4}{'FN':>4}{'Acur':>8}{'Prec':>8}{'Revoc':>8}{'Espec':>8}{'F1':>8}")
    for k, lab in {1: "1 completo 100%", 2: "2 treino 70%", 3: "3 teste 30%"}.items():
        r = res[k]
        print(f"{lab:<20}{r['vp']:>4}{r['vn']:>5}{r['fp']:>4}{r['fn']:>4}{r['acur']:>8.3f}{r['prec']:>8.3f}{r['revo']:>8.3f}{r['espe']:>8.3f}{r['f1']:>8.3f}")


if __name__ == "__main__":
    teste_modulo()
    print()
    df = pd.read_csv(CSV)
    X = df.drop(columns="maligno").values.astype(float)
    y01 = df["maligno"].values.astype(int)
    print(f"Dataset: {X.shape[0]} amostras, {X.shape[1]} atributos, malignos={y01.sum()}, benignos={(y01==0).sum()}\n")
    r_ad = rodar("ADALINE", lambda: ADALINE(lr=0.05, n_epocas=500, seed=SEMENTE), X, y01)
    print()
    r_mlp = rodar("MLP", lambda: MLP(n_oculta=8, lr=0.05, n_epocas=800, seed=SEMENTE), X, y01)
    print()
    tabela("ADALINE", r_ad); tabela("MLP", r_mlp)