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

# Mass-enclosing density isosurfaces: select threshold by cumulative density mass.
from skimage.measure import marching_cubes
flat=np.sort(rho.ravel())[::-1]; cumulative=np.cumsum(flat,dtype=np.float64); total=cumulative[-1]
surfaces=[]
for fraction in (.55,.90,.98):
    idx=int(np.searchsorted(cumulative,fraction*total)); threshold=float(flat[idx])
    verts,faces,_,_=marching_cubes(rho,level=threshold,spacing=(step,step,step),allow_degenerate=False)
    verts=(verts-lim+step/2)*scale
    surfaces.append({"fraction":fraction,"threshold_e_per_bohr3":threshold,"vertices":len(verts),"faces":len(faces)})
    np.savez_compressed(out/("iso_%02d.npz"%round(fraction*100)),vertices=verts,faces=faces)
(out/"isosurfaces.json").write_text(json.dumps(surfaces,indent=2))
