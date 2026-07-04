import random
from rdkit import Chem
from rdkit.Chem import Descriptors
from rdkit.Chem.FilterCatalog import FilterCatalog, FilterCatalogParams

class MoleculeGenerator:
    def __init__(self):
        params = FilterCatalogParams()
        params.AddCatalog(FilterCatalogParams.FilterCatalogs.BRENK)
        params.AddCatalog(FilterCatalogParams.FilterCatalogs.NIH)
        self.catalog = FilterCatalog(params)

        # Base scaffolds for generation
        self.scaffolds = [
            "c1ccccc1", # Benzene
            "c1ccncc1", # Pyridine
            "O=C(Nc1ccccc1)c2ccccc2", # Benzamide
            "c1cnc2[nH]ccc2c1", # Purine
            "O=C1NC(=O)NC(=O)C1", # Barbituric acid
        ]

    def _generate_random_smiles(self) -> str:
        scaffold = random.choice(self.scaffolds)
        mol = Chem.MolFromSmiles(scaffold)
        if mol is None:
            return scaffold

        # Add random atoms/bonds
        emol = Chem.EditableMol(mol)
        for _ in range(random.randint(1, 3)):
            atom_idx = emol.AddAtom(Chem.Atom(random.choice([6, 7, 8])))
            attach_to = random.randint(0, mol.GetNumAtoms() - 1)
            try:
                emol.AddBond(atom_idx, attach_to, order=Chem.rdchem.BondType.SINGLE)
            except Exception:
                pass

        try:
            new_mol = emol.GetMol()
            Chem.SanitizeMol(new_mol)
            return Chem.MolToSmiles(new_mol)
        except Exception:
            return scaffold

    def generate(self, n=1) -> list[str]:
        mols = []
        while len(mols) < n:
            smiles = self._generate_random_smiles()
            if self.is_valid(smiles) and self.is_drug_like(smiles):
                mols.append(smiles)
        return mols

    def mutate(self, smiles: str) -> str:
        mol = Chem.MolFromSmiles(smiles)
        if not mol:
            return smiles

        # Simple mutation: Add a methyl group
        emol = Chem.EditableMol(mol)
        atom_idx = emol.AddAtom(Chem.Atom(6))
        attach_to = random.randint(0, mol.GetNumAtoms() - 1)
        try:
            emol.AddBond(atom_idx, attach_to, order=Chem.rdchem.BondType.SINGLE)
            new_mol = emol.GetMol()
            Chem.SanitizeMol(new_mol)
            return Chem.MolToSmiles(new_mol)
        except Exception:
            return smiles

    def crossover(self, smiles1: str, smiles2: str) -> str:
        mol1 = Chem.MolFromSmiles(smiles1)
        mol2 = Chem.MolFromSmiles(smiles2)
        if not mol1 or not mol2:
            return smiles1

        # Simple pseudo-crossover: Combine fragments if possible, else return mutate
        try:
            combined = Chem.CombineMols(mol1, mol2)
            Chem.SanitizeMol(combined)
            return Chem.MolToSmiles(combined)
        except Exception:
            return self.mutate(smiles1)

    def is_valid(self, smiles: str) -> bool:
        mol = Chem.MolFromSmiles(smiles)
        return mol is not None

    def is_drug_like(self, smiles: str) -> bool:
        mol = Chem.MolFromSmiles(smiles)
        if mol is None:
            return False

        mw = Descriptors.MolWt(mol)
        logp = Descriptors.MolLogP(mol)
        hbd = Descriptors.NumHDonors(mol)
        hba = Descriptors.NumHAcceptors(mol)

        # Lipinski Rule of 5
        if mw > 500 or logp > 5 or hbd > 5 or hba > 10:
            return False

        # Optional: Check structural alerts
        if self.catalog.HasMatch(mol):
            return False

        return True
