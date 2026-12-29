"""Vérifie que les bibliothèques s'installent ensemble et se chargent."""
import importlib

import pytest

from verifier_poste import bibliotheques_attendues, version_installee


@pytest.mark.parametrize(
    "module",
    ["matplotlib.pyplot", "numpy", "pandas", "pyarrow.parquet", "scipy.signal", "scipy.stats", "skimage.measure",
     "sklearn.linear_model", "statsmodels.api", "yaml"],
)
def test_module_se_charge(module):
    importlib.import_module(module)


def test_versions_fixees_respectees():
    attendues = bibliotheques_attendues()
    assert attendues, "requirements.txt est vide"
    assert {nom: version_installee(nom) for nom in attendues} == attendues
