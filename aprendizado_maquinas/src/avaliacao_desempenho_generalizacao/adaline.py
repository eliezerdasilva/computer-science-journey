"""ADALINE (Adaptive Linear Neuron) - gradiente descendente em lote, saída linear, rótulos -1/+1."""
import numpy as np
 
 
class ADALINE:
    def __init__(self, lr=0.01, n_epocas=500, seed=42):
        self.lr, self.n_epocas, self.seed = lr, n_epocas, seed
        self.w = None
        self.b = None
        self.historico_erro = []
 
    def treinar(self, X, y):
        rng = np.random.RandomState(self.seed)
        n, d = X.shape
        self.w = rng.normal(0, 0.01, d)   # pesos pequenos e não nulos
        self.b = 0.0
        self.historico_erro = []
        for _ in range(self.n_epocas):
            z = X @ self.w + self.b
            erro = y - z
            self.historico_erro.append(np.mean(erro ** 2))
            self.w += self.lr * (2.0 / n) * (X.T @ erro)
            self.b += self.lr * (2.0 / n) * erro.sum()
        return self
 
    def _predicao(self, X):
        return np.where(X @ self.w + self.b >= 0, 1, -1)
 