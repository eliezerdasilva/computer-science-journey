"""
Multi Layer Perceptron (MLP) - uma camada oculta (tanh), saída linear e backpropagation.
Referência: Hagan, Neural Network Design (Backpropagation).
Rótulos -1/+1; predição por sign. Adaptado para o dataset cancer_mama.csv.
"""
import numpy as np


class MLP:
    def __init__(self, n_oculta=5, lr=0.01, n_epocas=500, seed=42):
        self.n_oculta, self.lr, self.n_epocas, self.seed = n_oculta, lr, n_epocas, seed
        self.W1 = self.b1 = self.W2 = self.b2 = None
        self.historico_erro = []

    def _forward(self, X):
        Z1 = X @ self.W1 + self.b1
        A1 = np.tanh(Z1)
        Z2 = A1 @ self.W2 + self.b2
        return Z1, A1, Z2

    def _predicao(self, X):
        _, _, Z2 = self._forward(X)
        # np.sign devolve 0 quando Z2 == 0; nesse caso assumimos +1
        return np.where(Z2.ravel() >= 0, 1, -1)

    def treinar(self, X, y):
        # Reinicializa os pesos a cada chamada (treino "novo")
        rng = np.random.RandomState(self.seed)
        n, d = X.shape
        y_col = y.reshape(-1, 1)
        self.W1 = rng.normal(0, np.sqrt(2.0 / d), (d, self.n_oculta))
        self.b1 = np.zeros(self.n_oculta)
        self.W2 = rng.normal(0, np.sqrt(2.0 / self.n_oculta), (self.n_oculta, 1))
        self.b2 = np.zeros(1)
        self.historico_erro = []
        for _ in range(self.n_epocas):
            Z1, A1, Z2 = self._forward(X)
            erro = y_col - Z2
            self.historico_erro.append(np.mean(erro ** 2))
            dZ2 = -2.0 * erro / n
            dW2 = A1.T @ dZ2
            db2 = np.sum(dZ2, axis=0)
            dZ1 = (dZ2 @ self.W2.T) * (1 - A1 ** 2)
            dW1 = X.T @ dZ1
            db1 = np.sum(dZ1, axis=0)
            self.W1 -= self.lr * dW1
            self.b1 -= self.lr * db1
            self.W2 -= self.lr * dW2
            self.b2 -= self.lr * db2
        return self