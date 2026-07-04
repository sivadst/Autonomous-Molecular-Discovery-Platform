import pandas as pd
import numpy as np
from rdkit import Chem
from rdkit.Chem import Descriptors
from app.services.molecule_generator import MoleculeGenerator
import os

def generate_synthetic_data(num_samples=500, output_path="data/synthetic.csv"):
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    gen = MoleculeGenerator()
    smiles_list = gen.generate(num_samples)

    data = []
    for smiles in smiles_list:
        mol = Chem.MolFromSmiles(smiles)
        if mol:
            mw = Descriptors.MolWt(mol)
            logp = Descriptors.MolLogP(mol)
            # Heuristic synthetic properties
            logs = -0.01 * mw + 0.5 * logp + np.random.normal(0, 0.5)
            data.append({"smiles": smiles, "logS": logs, "logP": logp})

    df = pd.DataFrame(data)
    df.to_csv(output_path, index=False)
    print(f"Generated {len(df)} synthetic samples at {output_path}")
    return df

if __name__ == "__main__":
    generate_synthetic_data()
