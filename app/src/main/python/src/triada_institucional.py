from dataclasses import dataclass, field
from typing import Dict, List, Tuple

# --- HERRAMIENTA A: COOP-ERP (Producción y Crédito Mutuo) ---

def repartir_plusvalia_fiduciaria(
    excedente_centimos: int,
    tau_puntos_basicos: int,  # ej. 1000 = 10.00%
    minutos_por_persona: Dict[str, int]
) -> Tuple[int, Dict[str, int]]:
    """
    Reparte (100% - tau) en céntimos enteros sin perder ni 1 céntimo por redondeo.
    Devuelve (aporte_comun_centimos, dict_pago_por_persona).
    """
    if excedente_centimos < 0 or not (0 <= tau_puntos_basicos <= 10000):
        raise ValueError("Parámetros fuera de rango entero válido")
    total_minutos = sum(minutos_por_persona.values())
    if total_minutos <= 0:
        raise ValueError("Debe haber al menos 1 minuto trabajado")

    aporte_comun = (excedente_centimos * tau_puntos_basicos) // 10000
    repartible = excedente_centimos - aporte_comun

    pagos: Dict[str, int] = {}
    restos: List[Tuple[int, str]] = []
    asignado = 0

    for persona, mins in minutos_por_persona.items():
        if mins < 0 or not isinstance(mins, int):
            raise ValueError(f"Minutos inválidos para {persona}")
        numerador = repartible * mins
        base = numerador // total_minutos
        resto = numerador % total_minutos
        pagos[persona] = base
        asignado += base
        restos.append((resto, persona))

    # Reparto determinista de los céntimos residuales
    restos.sort(key=lambda x: (-x[0], x[1]))
    for i in range(repartible - asignado):
        pagos[restos[i][1]] += 1

    assert aporte_comun + sum(pagos.values()) == excedente_centimos
    return aporte_comun, pagos

class CamaraCreditoMutuo:
    def __init__(self):
        self.saldos: Dict[str, int] = {}

    def registrar_intercambio(self, emisor: str, receptor: str, valor_centimos: int, limite_descubierto: int):
        if valor_centimos <= 0 or not isinstance(valor_centimos, int):
            raise ValueError("El intercambio debe ser un entero positivo en céntimos")
        saldo_emisor = self.saldos.get(emisor, 0) - valor_centimos
        if saldo_emisor < -limite_descubierto:
            raise ValueError(f"Límite de crédito mutuo excedido para {emisor}")
        self.saldos[emisor] = saldo_emisor
        self.saldos[receptor] = self.saldos.get(receptor, 0) + valor_centimos
        assert sum(self.saldos.values()) == 0, "Violación de conservación: Sum(B_i) != 0"

# --- HERRAMIENTA B: DEMOS-GOV (Schulze + Gini + Revocación) ---

def ganador_schulze(opciones: List[str], papeletas: List[List[str]]) -> List[str]:
    """Ordena opciones mediante caminos más fuertes de Schulze en enteros."""
    n = len(opciones)
    idx = {op: i for i, op in enumerate(opciones)}
    d = [[0] * n for _ in range(n)]

    for voto in papeletas:
        pos = {op: r for r, op in enumerate(voto) if op in idx}
        for i in range(n):
            for j in range(n):
                if i != j and pos.get(opciones[i], n) < pos.get(opciones[j], n):
                    d[i][j] += 1

    p = [[0] * n for _ in range(n)]
    for i in range(n):
        for j in range(n):
            if i != j and d[i][j] > d[j][i]:
                p[i][j] = d[i][j]

    for i in range(n):
        for j in range(n):
            if i != j:
                for k in range(n):
                    if i != k and j != k:
                        p[j][k] = max(p[j][k], min(p[j][i], p[i][k]))

    victorias = [sum(1 for j in range(n) if i != j and p[i][j] > p[j][i]) for i in range(n)]
    ranking = sorted(range(n), key=lambda i: (-victorias[i], opciones[i]))
    return [opciones[i] for i in ranking]

def calcular_gini_puntos_basicos(pesos: List[int]) -> int:
    """Calcula el Índice de Gini en puntos básicos enteros (0 = igualdad total, 10000 = máxima concentración)."""
    n = len(pesos)
    if n == 0 or sum(pesos) == 0:
        return 0
    ordenados = sorted(pesos)
    suma_ponderada = sum((2 * (i + 1) - n - 1) * x for i, x in enumerate(ordenados))
    return (suma_ponderada * 10000) // (n * sum(ordenados))

# --- HERRAMIENTA C: FISCAL-COMMONS (Techo M_base y Fondo Soberano) ---

@dataclass
class ProyectoFiscal:
    id_proyecto: str
    coste_centimos: int
    apoyos: int = 0
    banderas_bloqueo: int = 0

@dataclass
class FiscalCommons:
    recaudacion_total_centimos: int
    tau_admin_puntos_basicos: int  # ej. 500 = 5.00% techo administrativo máximo
    gasto_admin_centimos: int = 0
    proyectos: Dict[str, ProyectoFiscal] = field(default_factory=dict)

    def asignar_gasto_administrativo(self, nuevo_gasto_centimos: int):
        techo = (self.recaudacion_total_centimos * self.tau_admin_puntos_basicos) // 10000
        if self.gasto_admin_centimos + nuevo_gasto_centimos > techo:
            raise ValueError(f"Techo administrativo TAU_ADMIN superado (máximo {techo} céntimos)")
        self.gasto_admin_centimos += nuevo_gasto_centimos

    def crear_proyecto(self, id_proyecto: str, coste_centimos: int):
        self.proyectos[id_proyecto] = ProyectoFiscal(id_proyecto, coste_centimos)

    def apoyar_proyecto(self, id_proyecto: str):
        self.proyectos[id_proyecto].apoyos += 1

    def abanderar_proyecto(self, id_proyecto: str):
        self.proyectos[id_proyecto].banderas_bloqueo += 1

    def esta_bloqueado(self, id_proyecto: str, umbral_banderas_pct: int = 20) -> bool:
        p = self.proyectos[id_proyecto]
        total = p.apoyos + p.banderas_bloqueo
        if total == 0:
            return False
        return (100 * p.banderas_bloqueo) >= (umbral_banderas_pct * total)
