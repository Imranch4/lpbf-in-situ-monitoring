"""Calculs statistiques communs : l'observation est toujours un plot ou une pièce, jamais une image."""
import numpy as np


def intervalle(tirages: np.ndarray, confiance: float) -> tuple[float, float]:
    """Bornes qui contiennent la part voulue des tirages bootstrap."""
    marge = 100 * (1 - confiance) / 2
    bas, haut = np.percentile(tirages, [marge, 100 - marge])
    return float(bas), float(haut)


def p_bootstrap(tirages: np.ndarray) -> float:
    """Double de la part des tirages où l'effet change de signe. Jamais zéro : on compte un tirage de plus."""
    rares = min((tirages <= 0).sum(), (tirages >= 0).sum())
    return min(1.0, 2 * (float(rares) + 1) / (len(tirages) + 1))


def delta_cliff(a: np.ndarray, b: np.ndarray) -> float:
    """Part des paires où a > b, moins la part où a < b. Vaut 1 si tout a dépasse tout b, 0 si mélangés."""
    return float(np.sign(np.subtract.outer(a, b)).mean())


def tirer(nombre: int, tirages: int, hasard: np.random.Generator) -> np.ndarray:
    """Numéros des observations tirées au sort avec remise : une ligne par tirage."""
    return hasard.integers(0, nombre, (tirages, nombre))


def baisse_pct(reference: np.ndarray, autre: np.ndarray, axis=None) -> np.ndarray:
    """Baisse de la médiane, en % de la médiane de référence. Positif = plus petit que la référence."""
    return 100 * (1 - np.median(autre, axis=axis) / np.median(reference, axis=axis))


def pente_meme_endroit(y: np.ndarray, x: np.ndarray, poids: np.ndarray | None = None) -> np.ndarray:
    """Pente de y selon x, en comparant les plots au même endroit du trajet.

    y et x : une ligne par plot, une colonne par endroit. On retire la moyenne de chaque plot,
    puis celle de chaque endroit. poids : nombre de fois où chaque plot est tiré, une ligne par tirage.
    """
    y = y - y.mean(1, keepdims=True)
    x = x - x.mean(1, keepdims=True)
    if poids is None:
        poids = np.ones((1, len(y)))
    n = poids.sum(1)
    xy, xx = x @ y.T, x @ x.T
    # Retirer la moyenne pondérée de chaque endroit revient à cette soustraction, sans refaire les tableaux.
    haut = poids @ np.diag(xy) - np.einsum("bi,ij,bj->b", poids, xy, poids, optimize=True) / n
    bas = poids @ np.diag(xx) - np.einsum("bi,ij,bj->b", poids, xx, poids, optimize=True) / n
    return haut / bas


def compter(tirages: np.ndarray, nombre: int) -> np.ndarray:
    """Transforme des numéros tirés en nombre de fois où chaque observation sort."""
    decalage = np.arange(len(tirages))[:, None] * nombre
    return np.bincount((tirages + decalage).ravel(), minlength=len(tirages) * nombre).reshape(len(tirages), nombre).astype(float)
