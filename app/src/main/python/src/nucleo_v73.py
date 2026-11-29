from dataclasses import dataclass
import re
from typing import Dict, List

SHA256_RE = re.compile(r"^[a-f0-9]{64}$")

@dataclass
class MCPCapabilityToken:
    node_id: str
    scope: str
    permissions: List[str]
    ttl_seconds: int

    def __post_init__(self):
        if self.scope not in ("L5_LOCAL", "L6_REGIONAL", "L7_FEDERATED"):
            raise ValueError("SCOPE_INVALIDO")
        if not (0 < self.ttl_seconds <= 3600) or not self.permissions:
            raise ValueError("TTL_O_PERMISOS_INVALIDOS")
        for p in self.permissions:
            if not (p.startswith("read:") or p.startswith("verify:")):
                raise ValueError(f"PERMISO_ESCRITURA_PROHIBIDO:{p}")

@dataclass
class ProyectoCandidatoL7:
    id_proyecto: str
    votos_pos: int
    votos_neg: int
    coste_centimos: int
    horas_por_perfil: Dict[str, int]

    def pasa_positivity_gate(self, epsilon: int = 20) -> bool:
        tot = self.votos_pos + self.votos_neg
        return tot > 0 and (100 * self.votos_pos >= (100 - epsilon) * tot)

def desempate_entero_exacto(a: ProyectoCandidatoL7, b: ProyectoCandidatoL7) -> int:
    lhs = a.votos_pos * (b.votos_pos + b.votos_neg)
    rhs = b.votos_pos * (a.votos_pos + a.votos_neg)
    if lhs != rhs: return 1 if lhs > rhs else -1
    if a.coste_centimos != b.coste_centimos: return 1 if a.coste_centimos < b.coste_centimos else -1
    return 0

def resolver_mochila_multidimensional(candidatos: List[ProyectoCandidatoL7], caja_libre_centimos: int, capacidad_perfiles: Dict[str, int], epsilon: int = 20) -> List[ProyectoCandidatoL7]:
    aprobados = [p for p in candidatos if p.pasa_positivity_gate(epsilon) and p.coste_centimos <= caja_libre_centimos and all(p.horas_por_perfil.get(k, 0) <= capacidad_perfiles.get(k, 0) for k in p.horas_por_perfil)]
    mejor_sel, mejor_val = [], -1
    def bt(idx: int, caja: int, cap: Dict[str, int], act: List[ProyectoCandidatoL7], val: int):
        nonlocal mejor_sel, mejor_val
        if val > mejor_val: mejor_val, mejor_sel = val, list(act)
        if idx >= len(aprobados): return
        p = aprobados[idx]
        if p.coste_centimos <= caja and all(p.horas_por_perfil.get(k, 0) <= cap.get(k, 0) for k in p.horas_por_perfil):
            nc = {k: cap.get(k, 0) - p.horas_por_perfil.get(k, 0) for k in cap}
            act.append(p); bt(idx + 1, caja - p.coste_centimos, nc, act, val + p.votos_pos); act.pop()
        bt(idx + 1, caja, cap, act, val)
    bt(0, caja_libre_centimos, capacidad_perfiles, [], 0)
    return mejor_sel

@dataclass
class RegistroPodaFederadaL7:
    id_ciclo: str
    es_genesis_o_doctrinal: bool
    ciclo_cerrado: bool
    saldo_abierto_centimos: int
    prueba_zk_noir_valida: bool
    bloque_cierre: int
    bloque_actual: int
    ttl_bloques: int
    sello_estado_sha256: str

    def autorizar_purga_red(self) -> bool:
        if self.es_genesis_o_doctrinal or not SHA256_RE.match(self.sello_estado_sha256): return False
        if not (self.ciclo_cerrado and self.prueba_zk_noir_valida) or self.saldo_abierto_centimos != 0: return False
        return (self.bloque_actual - self.bloque_cierre) >= self.ttl_bloques

def recompensa_verificable_rlvr(respuesta_json: dict, hashes_validos: set) -> float:
    txt = str(respuesta_json).lower()
    if any(t in txt for t in ("token", "criptomoneda", "gas fee", "staking", "float", "f64", "almacenamiento infinito", "cláusula pétrea")): return 0.0
    score = 0.0
    citas = respuesta_json.get("citas_doctrinales", [])
    if citas and all(c.get("sha256") in hashes_validos for c in citas): score += 0.35
    score += 0.45 * (sum(1 for r in ("coop-erp", "demos-gov", "fiscal-commons", "poda verificable") if r in txt) / 4.0)
    if respuesta_json.get("aritmetica") == "INT_ONLY" and respuesta_json.get("scale_complexity") == "O(1)": score += 0.20
    return round(score, 4)

def ejecutar_auditoria_v73():
    tok = MCPCapabilityToken("NODO_L5_MOVIL", "L5_LOCAL", ["read:corpus_doctrinal", "verify:zk_noir_proof"], 600)
    cands = [
        ProyectoCandidatoL7("IMP_SOLAR", 99, 1, 600000, {"ingenieria": 80, "logistica": 40}),
        ProyectoCandidatoL7("RED_MALLA", 2895, 227, 400000, {"ingenieria": 50, "logistica": 30}),
        ProyectoCandidatoL7("ARCHIVO_CC0", 85, 10, 350000, {"ingenieria": 30, "logistica": 20}),
    ]
    assert desempate_entero_exacto(cands, cands) == 1
    sel = resolver_mochila_multidimensional(cands, 1000000, {"ingenieria": 110, "logistica": 70})
    poda = RegistroPodaFederadaL7("L7_2026_Q4", False, True, 0, True, 1000, 2000, 500, "a" * 64)
    assert poda.autorizar_purga_red() is True
    h_demo = "b" * 64
    rlvr = recompensa_verificable_rlvr({"aritmetica": "INT_ONLY", "scale_complexity": "O(1)", "resumen": "coop-erp demos-gov fiscal-commons poda verificable", "citas_doctrinales": [{"sha256": h_demo}]}, {h_demo})
    assert rlvr >= 0.80
    return {"especificacion": "ARCH_PARAMS_2026_V73", "mcp_token": tok.scope, "desempate_99_1_vs_2895_227": "GANA_IMP_SOLAR", "mochila_seleccion": [p.id_proyecto for p in sel], "poda_O1_autorizada": True, "rlvr_score": rlvr}
