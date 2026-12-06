"""Generate deterministic molecular geometry from verified PubChem identities, not MD."""
import hashlib,json,sys,math
from pathlib import Path
from rdkit import Chem,rdBase
from rdkit.Chem import AllChem,rdMolDescriptors
SPECS={
 "watermelon":("beta-D-glucose",64689,"C([C@@H]1[C@H]([C@@H]([C@H]([C@@H](O1)O)O)O)O)O","C6H12O6","C",6,6),
 "coffee":("water",962,"O","H2O","O",8,8)}
ep=sys.argv[1]; out=Path(sys.argv[2]); out.mkdir(parents=True,exist_ok=True)
name,cid,smiles,formula,focus,p,n=SPECS[ep]
m=Chem.AddHs(Chem.MolFromSmiles(smiles))
params=AllChem.ETKDGv3(); params.randomSeed=42
assert AllChem.EmbedMolecule(m,params)==0
assert AllChem.UFFOptimizeMolecule(m,maxIters=1000)==0
assert rdMolDescriptors.CalcMolFormula(m)==formula
conf=m.GetConformer()
atoms=[{"id":a.GetIdx(),"element":a.GetSymbol(),"xyz_angstrom":list(conf.GetAtomPosition(a.GetIdx())),"vdw_angstrom":Chem.GetPeriodicTable().GetRvdw(a.GetAtomicNum())} for a in m.GetAtoms()]
bonds=[{"a":b.GetBeginAtomIdx(),"b":b.GetEndAtomIdx(),"order":b.GetBondTypeAsDouble()} for b in m.GetBonds()]
assert all(math.isfinite(x) for a in atoms for x in a["xyz_angstrom"])
assert len(atoms)==(24 if ep=="watermelon" else 3) and len(bonds)==(24 if ep=="watermelon" else 2)
assert len(Chem.GetMolFrags(m))==1
sdf=Chem.MolToMolBlock(m)+"\n$$$$\n"
(out/"molecule.sdf").write_text(sdf)
doc={"episode":ep,"name":name,"cid":cid,"formula":formula,"focus":focus,"protons":p,"neutrons":n,"atoms":atoms,"bonds":bonds,"provenance":{"identity":"https://pubchem.ncbi.nlm.nih.gov/compound/"+str(cid),"method":"RDKit ETKDGv3 seed 42 + UFF; generated conformer, not experimental or liquid simulation","rdkit":rdBase.rdkitVersion,"smiles":smiles,"sdf_sha256":hashlib.sha256(sdf.encode()).hexdigest(),"rights":"Generated coordinates; factual molecular identity from PubChem; no external mesh imported. RDKit BSD-3-Clause."},"representation":{"molecule":"Illustrative packing of one component, not composition of whole food; space-fill radii from RDKit, uniform display factor 0.85","atom":"Illustrative radial density, not calculated carbon/oxygen electron density","nucleus":"Schematic C-12 or O-16, not measured nucleon positions","physical_scale":"No literal scale/cut counter; scene-local normalized coordinates; independent ledger not altered"}}
(out/"molecule.json").write_text(json.dumps(doc,indent=2))
print("DATA PASS",ep,formula,len(atoms),len(bonds),rdBase.rdkitVersion)
