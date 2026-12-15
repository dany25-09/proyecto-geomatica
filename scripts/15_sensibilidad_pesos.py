"""Ejecutar con Python 3, pandas, NumPy y SciPy. No requiere conexión a PostGIS."""
from pathlib import Path
import pandas as pd
import numpy as np
from scipy.stats import spearmanr, pearsonr

root = Path(__file__).resolve().parent
if root.name == "scripts":
    root = root.parent

def leer(nombre):
    df = pd.read_csv(root / "csv" / (nombre + ".csv"), index_col="upl_id").sort_index()
    if df.index.tolist() != [f"UPL{i:02d}" for i in range(1,34)]:
        raise ValueError(nombre + " no contiene las 33 claves únicas esperadas")
    return df

a = leer("acceso_upl")
e1 = leer("e1_socioeconomico")
e2 = leer("e2_cob_transporte")
e3 = leer("e3_acceso_red_upl")
for fuente, campo in [(e1,"estrato_moda"), (e1,"poblacion"), (e2,"cob_transporte"), (e3,"idx_red")]:
    np.testing.assert_allclose(fuente[campo], a[campo], atol=1e-12, rtol=0, equal_nan=True)
print("Habitantes", e1.poblacion.sum(), "UPL con solape máximo < 90 %", (e1.localidad_pct < 90).sum())
d = a.dropna(subset=["idx_acceso"]).copy()
m = d.estrato_moda.between(1,6)
if len(d)!=30 or m.sum()!=29 or d.index[~m].tolist()!=["UPL07"]:
    raise ValueError("Revisar exclusiones territoriales")
np.testing.assert_allclose((.6*a.cob_transporte+.4*a.idx_red).round(4),a.idx_acceso,rtol=0,atol=1e-12,equal_nan=True)
def clase(s):
    return np.searchsorted([.35,.45,.55,.65],s,side="right")
res = []
for w in [.4,.5,.6,.7,.8]:
    v = (w*d.cob_transporte + (1-w)*d.idx_red).round(4)
    rho, p = spearmanr(v[m], d.estrato_moda[m])
    r, pr = pearsonr(v[m],d.estrato_moda[m])
    d[f"acceso_{round(100*w)}"] = v
    res.append(dict(peso_troncal=w,peso_red=round(1-w,1),media_30=v.mean(),rho_estrato_29=rho,p_spearman=p,r_pearson_29=r,p_pearson=pr,rho_con_base_30=spearmanr(d.idx_acceso,v)[0],cambios_clase_30=int((clase(v)!=clase(d.idx_acceso)).sum()),mayor=v.idxmax(),menor=v.idxmin()))
out = root / "csv" / "sensibilidad_pesos"
out.mkdir(exist_ok=True)
tabla = pd.DataFrame(res)
print(tabla.round(5).to_string(index=False))
tabla.to_csv(out/"escenarios.csv",index=False, float_format="%.8f", lineterminator="\n")
d.to_csv(out/"detalle_upl.csv", float_format="%.10g", lineterminator="\n")
