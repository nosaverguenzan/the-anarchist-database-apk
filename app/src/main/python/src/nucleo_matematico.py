from dataclasses import dataclass, field
from functools import cmp_to_key
import hashlib
import json
import os
from typing import Dict, List

TOKEN_ECONOMY = 0  # Invariante absoluto: prohibido cualquier token o moneda interna

@dataclass(frozen=True)
class PropuestaVoto:
    id_propuesta: str
    v_pos: int
    v_neg: int
    coste_centimos: int
    minutos_por_perfil: Dict[str, int]
    es_enmienda_genesis: bool = False

    def __post_init__(self):
        for campo, valor in [
            ("v_pos", self.v_pos),
            ("v_neg", self.v_neg),
            ("coste_centimos", self.coste_centimos),
        ]:
            if not isinstance(valor, int) or isinstance(valor, bool) or valor < 0:
                raise ValueError(f"INT_ONLY violado en {campo}: {valor}")
        for perfil, mins in self.minutos_por_perfil.items():
            if not isinstance(mins, int) or isinstance(mins, bool) or mins < 0:
                raise ValueError(f"INT_ONLY violado en minutos de perfil {perfil}: {mins}")

    def supera_positivity_gate(self, eps_porcentaje: int = 15) -> bool:
        """100 * V+ >= (100 - EPS) * (V+ + V-) en aritmética entera."""
        total = self.v_pos + self.v_neg
        if total == 0:
            return False
        return (100 * self.v_pos) >= ((100 - eps_porcentaje) * total)

def comparar_positividad_cruzada(a: PropuestaVoto, b: PropuestaVoto) -> int:
    """Multiplicación cruzada exacta en enteros (prohibido float)."""
    izq = a.v_pos * (b.v_pos + b.v_neg)
    der = b.v_pos * (a.v_pos + a.v_neg)
    if izq > der:
        return 1
    if izq < der:
        return -1
    if a.v_pos > b.v_pos:
        return 1
    if a.v_pos < b.v_pos:
        return -1
    return 0

def resolver_mochila_multidimensional(
    candidatas: List[PropuestaVoto],
    caja_disponible_centimos: int,
    capacidad_minutos_perfil: Dict[str, int],
    eps_porcentaje: int = 15
) -> List[PropuestaVoto]:
    validas = [p for p in candidatas if p.supera_positivity_gate(eps_porcentaje)]
    validas.sort(key=cmp_to_key(lambda x, y: -comparar_positividad_cruzada(x, y)))

    seleccionadas: List[PropuestaVoto] = []
    caja_restante = caja_disponible_centimos
    cap_restante = dict(capacidad_minutos_perfil)

    for p in validas:
        if p.coste_centimos > caja_restante:
            continue
        if not all(mins <= cap_restante.get(perfil, 0) for perfil, mins in p.minutos_por_perfil.items()):
            continue

        seleccionadas.append(p)
        caja_restante -= p.coste_centimos
        for perfil, mins in p.minutos_por_perfil.items():
            cap_restante[perfil] -= mins

    return seleccionadas

@dataclass
class BloqueGenesis:
    numero_bloque: int = 0
    principios: Dict[str, str] = field(default_factory=dict)  # Pendiente de consenso asambleario
    clausulas_petreas: bool = False  # Siempre False: todo es enmendable

    @classmethod
    def cargar_desde_json(cls, ruta_json: str) -> "BloqueGenesis":
        if not os.path.exists(ruta_json):
            return cls()
        with open(ruta_json, "r", encoding="utf-8") as f:
            datos = json.load(f)
        return cls(numero_bloque=0, principios=datos.get("principios", {}), clausulas_petreas=False)

    def aplicar_enmienda(self, clave: str, nuevo_texto: str, propuesta: PropuestaVoto) -> bool:
        if self.clausulas_petreas:
            raise RuntimeError("VIOLACIÓN DOCTRINAL: El Bloque Génesis no admite cláusulas pétreas.")
        if not propuesta.es_enmienda_genesis or not propuesta.supera_positivity_gate():
            return False
        self.principios[clave] = nuevo_texto
        return True

@dataclass
class RegistroOperativo:
    id_registro: str
    ciclo_cerrado: bool
    saldo_pendiente_centimos: int
    auditoria_zk_valida: bool
    bloque_cierre: int
    ttl_bloques: int
    es_inmune_poda: bool = False

    def auditar_y_podar(self, bloque_actual: int) -> Dict[str, str]:
        if self.es_inmune_poda:
            return {"estado": "PROTEGIDO", "motivo": "Documento constitucional o doctrinal inmune a TTL"}
        if not self.ciclo_cerrado or not self.auditoria_zk_valida:
            return {"estado": "ACTIVO", "motivo": "Ciclo abierto o sin auditoría ZK válida"}
        if self.saldo_pendiente_centimos != 0:
            return {"estado": "ACTIVO", "motivo": "Saldo pendiente distinto de cero"}
        if (bloque_actual - self.bloque_cierre) < self.ttl_bloques:
            return {"estado": "EN_VENTANA_TTL", "motivo": "Aún no ha expirado TTL_BLOQUES"}

        payload_sello = json.dumps({
            "id": self.id_registro,
            "bloque_cierre": self.bloque_cierre,
            "bloque_purga": bloque_actual,
            "saldo": 0
        }, sort_keys=True).encode("utf-8")
        sello_sha256 = hashlib.sha256(payload_sello).hexdigest()
        return {
            "estado": "PURGADO_DE_RED",
            "sello_zk_sha256": sello_sha256,
            "nota": "Datos eliminados de red; conservación histórica opcional solo en nodo local."
        }
