import pytest
from app.services.molecule_generator import MoleculeGenerator
from app.services.property_predictor import PropertyPredictor

def test_molecule_generator():
    gen = MoleculeGenerator()
    smiles = gen.generate(2)
    assert len(smiles) == 2
    for s in smiles:
        assert gen.is_valid(s)

def test_property_predictor():
    predictor = PropertyPredictor()
    # It hasn't been trained in the test environment, so we expect a ValueError
    with pytest.raises(ValueError):
        predictor.predict("CCO")

    feat = predictor._compute_descriptors("CCO")
    assert feat is not None
