from dataclasses import dataclass, field
from typing import Dict, List

@dataclass
class PropuestaV63:
    id_proyecto: str
    tipo_partida: str
    votos_pos: int
    votos_neg: int
    eps_porcentaje: int
    coste_centimos: int
    caja_disponible_centimos: int
    horas_requeridas: Dict[str, int] = field(default_factory=dict)
    capacidad_disponible: Dict[str, int] = field(default_factory=dict)

    def validar(self):
        tot = self.votos_pos + self.votos_neg
        if tot <= 0: raise ValueError("VIOLACION_QUORUM")
        if not (0 <= self.eps_porcentaje <= 50): raise ValueError("EPS_FUERA_DE_RANGO")
        if 100 * self.votos_pos < (100 - self.eps_porcentaje) * tot:
            raise ValueError("RECHAZO_POSITIVITY_GATE")
        if self.coste_centimos > self.caja_disponible_centimos:
            raise ValueError("RECHAZO_CAJA")
        for p, h in self.horas_requeridas.items():
            if h < 0 or h > self.capacidad_disponible.get(p, 0):
                raise ValueError(f"RECHAZO_CAPACIDAD_HUMANA:{p}")
        return True

def comparar_desempate_cruzado(a: PropuestaV63, b: PropuestaV63) -> int:
    lhs = a.votos_pos * (b.votos_pos + b.votos_neg)
    rhs = b.votos_pos * (a.votos_pos + a.votos_neg)
    if lhs != rhs: return 1 if lhs > rhs else -1
    if a.coste_centimos != b.coste_centimos: return 1 if a.coste_centimos < b.coste_centimos else -1
    return 0

@dataclass
class PodaVerificableV63:
    id_registro: str
    es_constitucional_o_doctrinal: bool
    ciclo_cerrado: bool
    saldo_pendiente_centimos: int
    auditoria_zk_valida: bool
    bloque_cierre: int
    bloque_actual: int
    ttl_bloques: int
    sello_zk_sha256: str

    def es_purgable_de_red(self) -> bool:
        if self.es_constitucional_o_doctrinal or len(self.sello_zk_sha256) != 64: return False
        if not (self.ciclo_cerrado and self.auditoria_zk_valida) or self.saldo_pendiente_centimos != 0: return False
        return (self.bloque_actual - self.bloque_cierre) >= self.ttl_bloques

def ejecutar_auditoria_v63():
    pa = PropuestaV63("PRJ_A", "F_SOBERANO_PROYECTO", 99, 1, 15, 500000, 1000000, {"rust": 40}, {"rust": 80})
    pb = PropuestaV63("PRJ_B", "F_SOBERANO_PROYECTO", 2895, 227, 15, 500000, 1000000, {"rust": 40}, {"rust": 80})
    pa.validar(); pb.validar()
    cmp_res = comparar_desempate_cruzado(pa, pb)
    poda = PodaVerificableV63("REG_2026_Q1", False, True, 0, True, 1000, 2000, 500, "c" * 64)
    assert cmp_res == 1 and poda.es_purgable_de_red() is True
    return {"invariantes": "ARCH_PARAMS_2026_V63", "desempate_99_1_vs_2895_227": "GANA_PRJ_A (309078 > 289500)", "poda_verificable_O1": True, "token_economy": 0, "arithmetic": "INT_ONLY"}
