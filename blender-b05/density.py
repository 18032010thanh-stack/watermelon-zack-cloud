"""Isolated neutral C/O UHF density, NOT molecular density or measured electron positions."""
import sys,json,numpy as np,pyscf
from pathlib import Path
from pyscf import gto,scf,lib
from pyscf.dft import numint
lib.num_threads(2)
element=sys.argv[1]; out=Path(sys.argv[2]);out.mkdir(exist_ok=True,parents=True)
mol=gto.M(atom=f"{element} 0 0 0",basis="def2-svp",spin=2,charge=0,unit="Bohr",verbose=0)
mf=scf.UHF(mol);mf.conv_tol=1e-10;mf.kernel()
assert mf.converged
dm=np.asarray(mf.make_rdm1()).sum(axis=0)
# Uniform grid, with integrated electron-count check. Isotropic ensemble via cubic-axis permutation.
step=.10; lim=8.; axis=np.arange(-lim+step/2,lim,step)
rho=np.empty((len(axis),)*3,dtype=np.float32)
yz=np.stack(np.meshgrid(axis,axis,indexing="ij"),axis=-1).reshape(-1,2)
for i,x in enumerate(axis):
    xyz=np.column_stack([np.full(len(yz),x),yz])
    ao=numint.eval_ao(mol,xyz)
    rho[i]=numint.eval_rho(mol,ao,dm,hermi=1).reshape(len(axis),len(axis))
rho=np.maximum(rho,0)
rho=(rho+rho.transpose(1,2,0)+rho.transpose(2,0,1))/3
electrons=float(rho.sum(dtype=np.float64)*step**3)
assert abs(electrons-mol.nelectron)<.2,(electrons,mol.nelectron)
rng=np.random.default_rng(240)
p=rho.ravel().astype(np.float64);p/=p.sum()
idx=rng.choice(len(p),size=35000,p=p)
points=np.column_stack(np.unravel_index(idx,rho.shape))*step-lim+step/2
points+=rng.uniform(-step/2,step/2,points.shape)
radii=np.linalg.norm(points,axis=1);scale=3.2/np.quantile(radii,.98)
np.save(out/"points.npy",(points*scale).astype(np.float32))
(out/"density.json").write_text(json.dumps({"element":element,"electron_count_expected":mol.nelectron,"electron_count_integrated":electrons,"method":"UHF/def2-SVP isolated neutral atom, spin=2; average of three cyclic axis permutations (not exact spherical average); Monte Carlo samples of total density, not simultaneous electrons","pyscf":pyscf.__version__,"energy_hartree":mf.e_tot,"grid_spacing_bohr":step,"grid_limit_bohr":lim,"point_count":len(points),"display_units_per_bohr":scale,"sources":["https://pyscf.org/contributor/dft_developer.html","https://pyscf.org/pyscf_api_docs/pyscf.dft.html"]},indent=2))
print("DENSITY PASS",element,electrons,mf.e_tot)

# Radial average of the calculated density, not a fitted arbitrary shell.
# Compress display dynamic range explicitly; never describe this mapping as physical opacity.
rr=np.sqrt(axis[:,None,None]**2+axis[None,:,None]**2+axis[None,None,:]**2)
edges=np.linspace(0,lim,81)
counts,_=np.histogram(rr,bins=edges)
mass,_=np.histogram(rr,bins=edges,weights=rho.astype(np.float64))
avg=mass/np.maximum(counts,1)
(out/"radial.json").write_text(json.dumps({"r_bohr":((edges[:-1]+edges[1:])/2).tolist(),"rho_e_bohr3":avg.tolist(),"mapping":"Spherical radial average of UHF electron density; display compression, no physical opacity"},indent=2))
