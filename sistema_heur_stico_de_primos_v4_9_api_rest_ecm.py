#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
================================================================================
SISTEMA HEURÍSTICO DE PRIMOS v4.9 — API REST + ECM + FATORAÇÃO HÍBRIDA
================================================================================
Autor: Leandro Israel Sarnik (CPF: 074.260.949-95)
Local e Data: Campo Largo, Paraná, Brasil — 10 de Dezembro de 2026
Licença: Creative Commons Attribution 4.0 International (CC BY 4.0)
Dependências: Nenhuma (100% Biblioteca Padrão Python 3)
Uso: python3 sistema_heuristico_primos-v4.9_api.py --host 127.0.0.1 --port 8000
================================================================================
"""

import argparse
import ast
import hashlib
import json
import math
import operator
import random
import time
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Dict, List, Optional, Set, Tuple
from urllib.parse import parse_qs, urlparse

random.seed(42)

LIMIAR_CRIPTOGRAFICO = 1 << 64
RESIDUOS_QUAD_64 = frozenset((x * x) & 63 for x in range(64))
RESIDUOS_QUAD_60 = frozenset((x * x) % 60 for x in range(60))


# ==============================================================================
# INICIALIZAÇÃO: CRIVO DE TRIAL DIVISION
# ==============================================================================

def _gerar_primos_trial(limite: int = 8000) -> Tuple[int, ...]:
    crivo = bytearray(b"\x01") * (limite + 1)
    crivo[0:2] = b"\x00\x00"
    for i in range(2, math.isqrt(limite) + 1):
        if crivo[i]:
            crivo[i * i : limite + 1 : i] = b"\x00" * len(range(i * i, limite + 1, i))
    return tuple(i for i in range(29, limite + 1) if crivo[i])


PRIMOS_TRIAL_29_8000 = _gerar_primos_trial(8000)
PRIMOS_PEQUENOS_2_7993 = (2, 3, 5, 7, 11, 13, 17, 19, 23) + PRIMOS_TRIAL_29_8000


# ==============================================================================
# MÓDULOS 1 A 4: PENEIRA FAST (RODA 510.510 + LEI 16) + CERTIFICAÇÃO + TAGS
# ==============================================================================

def lei_16_malha_quadrados(n: int) -> bool:
    if n < 4:
        return True
    if (n & 63) not in RESIDUOS_QUAD_64:
        return True
    raiz = math.isqrt(n)
    return raiz * raiz != n


def estagio_1_peneira_fast(n: int) -> bool:
    if n < 2:
        return False
    if n in (2, 3, 5, 7, 11, 13, 17, 19, 23):
        return True
    if (n & 1) == 0:
        return False
    if n % 3 == 0 or n % 5 == 0 or n % 7 == 0:
        return False
    if n % 11 == 0 or n % 13 == 0 or n % 17 == 0 or n % 19 == 0 or n % 23 == 0:
        return False
    s = str(n)
    if len(s) >= 2:
        if len(set(s)) == 1 and len(s) not in (19, 23):
            return False
        if (len(s) & 1) == 0 and s == s[::-1]:
            return False
    if not lei_16_malha_quadrados(n):
        return False
    return True


def estagio_2_trial_division(n: int) -> bool:
    for p in PRIMOS_TRIAL_29_8000:
        if n % p == 0:
            return False
    return True


def miller_rabin(n: int, k: int = 40) -> bool:
    if n < 2:
        return False
    if n in (2, 3):
        return True
    if (n & 1) == 0:
        return False
    r, d = 0, n - 1
    while (d & 1) == 0:
        r += 1
        d >>= 1
    for _ in range(k):
        a = random.randrange(2, n - 1)
        x = pow(a, d, n)
        if x == 1 or x == n - 1:
            continue
        for _ in range(r - 1):
            x = pow(x, 2, n)
            if x == n - 1:
                break
        else:
            return False
    return True


def eh_primo_v49(n: int, k_mr: int = 40) -> bool:
    if not estagio_1_peneira_fast(n):
        return False
    if n <= 529:
        return True
    if n >= LIMIAR_CRIPTOGRAFICO:
        if not estagio_2_trial_division(n):
            return False
    return miller_rabin(n, k=k_mr)


def classificar_especiais(p: int) -> List[str]:
    tags = []
    if ((p + 1) & p) == 0:
        tags.append("Mersenne")
    if p > 2 and ((p - 1) & (p - 2)) == 0:
        exp = (p - 1).bit_length() - 1
        if (exp & (exp - 1)) == 0:
            tags.append("Fermat")
    if p > 5 and (((p - 1) >> 1) & 1):
        if miller_rabin((p - 1) >> 1, k=20):
            tags.append("Primo Seguro")
    return tags


# ==============================================================================
# ESTÁGIO 3C: ECM — ELLIPTIC CURVE METHOD (LENSTRA 1985)
# Curva de Montgomery: By² = x³ + Ax² + x (mod N)
# Coordenadas projetivas (X:Z) — sem inversões até o final
# ==============================================================================

ECM_LIMITES = {
    64: {"B1": 50_000, "B2": 5_000_000, "curvas": 20},
    72: {"B1": 110_000, "B2": 11_000_000, "curvas": 30},
    80: {"B1": 250_000, "B2": 25_000_000, "curvas": 40},
    96: {"B1": 1_000_000, "B2": 100_000_000, "curvas": 60},
}


def _lcm_ate(B: int) -> int:
    """Calcula lcm(1, 2, ..., B) via fatoração por crivo."""
    resultado = 1
    crivo = bytearray(b"\x01") * (B + 1)
    for p in range(2, B + 1):
        if crivo[p]:
            for i in range(p * p, B + 1, p):
                crivo[i] = 0
            pk = p
            while pk * p <= B:
                pk *= p
            resultado *= pk
    return resultado


class CurvaMontgomery:
    """Curva de Montgomery By² = x³ + Ax² + x (mod N) em coordenadas projetivas (X:Z)."""

    __slots__ = ("A", "B", "N", "C4")

    def __init__(self, A: int, B: int, N: int):
        self.A = A % N
        self.B = B % N
        self.N = N
        # C4 = (A+2)/4 mod N — pré-computado para acelerar duplicação
        try:
            self.C4 = (A + 2) * pow(4, -1, N) % N
        except ValueError:
            self.C4 = 0

    def add(self, P: Tuple[int, int], Q: Tuple[int, int], diff: Tuple[int, int]) -> Tuple[int, int]:
        """Adição diferencial: P + Q dado P-Q = diff. 6 mults mod N."""
        xP, zP = P
        xQ, zQ = Q
        xD, zD = diff
        N = self.N
        u = (xP - zP) * (xQ + zQ) % N
        v = (xP + zP) * (xQ - zQ) % N
        add = u + v
        sub = u - v
        return (zD * add * add % N, xD * sub * sub % N)

    def double(self, P: Tuple[int, int]) -> Tuple[int, int]:
        """Duplicação de ponto. 4 mults mod N (fórmula canônica de Montgomery)."""
        x, z = P
        N = self.N
        s = (x + z) * (x + z) % N  # (x+z)²
        t = (x - z) * (x - z) % N  # (x-z)²
        diff = (s - t) % N         # 4xz
        x2n = s * t % N
        z2n = diff * (t + self.C4 * diff) % N
        return x2n, z2n

    def mul_escalar(self, k: int, P: Tuple[int, int]) -> Tuple[int, int]:
        """Montgomery Ladder — escalar-multiplicação k·P em tempo constante."""
        R0 = (1, 0)  # ponto no infinito (0:1)
        R1 = P
        for bit in bin(k)[2:]:
            if bit == "0":
                R1 = self.add(R0, R1, P)
                R0 = self.double(R0)
            else:
                R0 = self.add(R0, R1, P)
                R1 = self.double(R1)
        return R0


class ECM:
    """
    Fatorador ECM — Elliptic Curve Method (Lenstra 1985).
    Usa curvas de Montgomery com coordenadas projetivas.
    """

    def __init__(self, B1: int = 50_000, B2: int = 5_000_000, seed: int = 42):
        self.B1 = B1
        self.B2 = B2
        self.rng = random.Random(seed)
        self.k_stage1 = _lcm_ate(B1)

    def _curva_aleatoria(self, N: int) -> Tuple[Optional[CurvaMontgomery], Tuple[int, int]]:
        """Gera curva de Montgomery válida + ponto inicial (Suyama)."""
        while True:
            sigma = self.rng.randrange(6, N)
            u = (sigma * sigma - 5) % N
            v = (4 * sigma) % N
            diff = (v - u) % N
            num = pow(diff, 3, N) * (3 * u + v) % N
            den = 4 * pow(u, 3, N) * v % N
            try:
                A = (num * pow(den, -1, N) - 2) % N
            except ValueError:
                g = math.gcd(den, N)
                if 1 < g < N:
                    return None, (g, 0)
                continue
            B = v * pow(u, 3, N) % N
            if math.gcd(B, N) != 1:
                g = math.gcd(B, N)
                if 1 < g < N:
                    return None, (g, 0)
                continue
            curva = CurvaMontgomery(A, B, N)
            try:
                x0 = pow(u, 3, N) * pow(v, 3, N) % N
            except ValueError:
                continue
            P0 = (x0, 1)
            return curva, P0

    def _stage1(self, N: int, curva: CurvaMontgomery, P: Tuple[int, int]) -> Tuple[Optional[int], Tuple[int, int]]:
        """Stage 1: calcula k·P onde k = lcm(1..B1)."""
        Q = curva.mul_escalar(self.k_stage1, P)
        xQ, zQ = Q
        g = math.gcd(zQ, N)
        if g == N:
            return None, Q
        if g > 1:
            return g, Q
        return None, Q

    def _stage2_simples(self, N: int, curva: CurvaMontgomery, P_B1: Tuple[int, int]) -> Optional[int]:
        """Stage 2 simples: testa primos p em (B1, B2] via diferenças."""
        if self.B2 <= self.B1:
            return None
        tamanho = self.B2 - self.B1
        crivo = bytearray(b"\x01") * (tamanho + 1)
        for p in range(2, math.isqrt(self.B2) + 1):
            inicio = max(p * p, ((self.B1 + 1 + p - 1) // p) * p)
            for i in range(inicio - self.B1, tamanho + 1, p):
                crivo[i] = 0
        prod = 1
        for d in range(1, tamanho + 1):
            if crivo[d - 1]:
                resto = d
                Q = (1, 0)
                R = P_B1
                for bit in bin(resto)[2:]:
                    if bit == "0":
                        R = curva.add(Q, R, P_B1)
                        Q = curva.double(Q)
                    else:
                        Q = curva.add(Q, R, P_B1)
                        R = curva.double(R)
                xQ, zQ = Q
                prod = prod * (xQ - zQ) % N
                if prod == 0:
                    return None
                if d % 100 == 0:
                    g = math.gcd(prod, N)
                    if g == N:
                        return None
                    if g > 1:
                        return g
        g = math.gcd(prod, N)
        if 1 < g < N:
            return g
        return None

    def fatorar(self, N: int, num_curvas: Optional[int] = None) -> Tuple[Optional[int], int]:
        """Tenta fatorar N via ECM. Retorna (fator, curvas_testadas)."""
        if (N & 1) == 0:
            return 2, 0
        if num_curvas is None:
            bits = N.bit_length()
            for lim in sorted(ECM_LIMITES.keys()):
                if bits <= lim:
                    num_curvas = ECM_LIMITES[lim]["curvas"]
                    break
            else:
                num_curvas = 60
        for tentativa in range(num_curvas):
            curva, P = self._curva_aleatoria(N)
            if curva is None:
                if 1 < P[0] < N:
                    return P[0], tentativa + 1
                continue
            fator, P_B1 = self._stage1(N, curva, P)
            if fator is not None:
                return fator, tentativa + 1
            fator = self._stage2_simples(N, curva, P_B1)
            if fator is not None:
                return fator, tentativa + 1
        return None, num_curvas


def ecm_com_ajuste(N: int) -> Tuple[Optional[int], int, str]:
    """Wrapper que ajusta B1/B2 automaticamente conforme o tamanho de N."""
    bits = N.bit_length()
    if bits <= 64:
        params = ECM_LIMITES[64]
    elif bits <= 72:
        params = ECM_LIMITES[72]
    elif bits <= 80:
        params = ECM_LIMITES[80]
    else:
        params = ECM_LIMITES[96]
    ecm = ECM(B1=params["B1"], B2=params["B2"], seed=42)
    fator, tentativas = ecm.fatorar(N, num_curvas=params["curvas"])
    return fator, tentativas, f"ECM (B1={params['B1']}, B2={params['B2']})"


# ==============================================================================
# MÓDULO 5: FATORADOR RECURSIVO HÍBRIDO (Lei 16 + Bhaskara + ECM + Brent)
# ==============================================================================

class FatoradorRecursivoV49:
    def __init__(self, limite_bhaskara: int = 25_000, max_ciclos_brent: int = 4_000_000):
        self.limite_bhaskara = limite_bhaskara
        self.max_ciclos_brent = max_ciclos_brent

    def _pollard_rho_brent(self, N: int) -> Tuple[Optional[int], int]:
        if (N & 1) == 0:
            return 2, 1
        passos = 0
        for _ in range(1, 20):
            y = random.randrange(2, N - 1)
            c = random.randrange(1, N - 1)
            m, g, r, q = 128, 1, 1, 1
            while g == 1:
                x = y
                for _ in range(r):
                    y = (y * y + c) % N
                k = 0
                while k < r and g == 1:
                    ys = y
                    lb = min(m, r - k)
                    for _ in range(lb):
                        y = (y * y + c) % N
                        q = (q * abs(x - y)) % N
                    passos += lb
                    g = math.gcd(q, N)
                    k += m
                if passos >= self.max_ciclos_brent:
                    return None, passos
                r <<= 1
            if g == N:
                while True:
                    ys = (ys * ys + c) % N
                    passos += 1
                    g = math.gcd(abs(x - ys), N)
                    if g > 1:
                        break
            if 1 < g < N:
                return g, passos
        return None, passos

    def _dividir_ramo_composto(self, N: int) -> Tuple[Optional[int], Optional[int], int, str]:
        # Estágio 3A: Lei 16 (Quadrado Perfeito)
        if not lei_16_malha_quadrados(N):
            r = math.isqrt(N)
            return r, r, 1, "Lei 16 (Quadrado)"

        # Estágio 3B: Bhaskara + Lei 16 Mod 64/60 (fatores próximos)
        soma = math.isqrt(4 * N)
        if soma * soma < 4 * N:
            soma += 1
        if (soma & 1) != 0:
            soma += 1
        it = 0
        for S in range(soma, N + 2, 2):
            it += 1
            if it > self.limite_bhaskara:
                break
            delta = S * S - 4 * N
            if (delta & 63) not in RESIDUOS_QUAD_64:
                continue
            if (delta % 60) not in RESIDUOS_QUAD_60:
                continue
            rd = math.isqrt(delta)
            if rd * rd == delta:
                f1 = (S - rd) // 2
                f2 = (S + rd) // 2
                if f1 > 1 and f1 * f2 == N:
                    return f1, f2, it, "Bhaskara+Lei16 (Mod 64/60)"

        # Estágio 3C: ECM (fatores médios 64-80 bits) — NOVO v4.9
        bits = N.bit_length()
        if 40 <= bits <= 128:
            fator_ecm, tentativas, desc = ecm_com_ajuste(N)
            if fator_ecm is not None and 1 < fator_ecm < N:
                return fator_ecm, N // fator_ecm, it + tentativas * 1000, desc

        # Estágio 3D: Pollard-Brent (fallback)
        fator, pb = self._pollard_rho_brent(N)
        if fator and 1 < fator < N:
            return fator, N // fator, it + pb, "Pollard-Brent"
        return None, None, it + pb, "Limite Atingido"

    def fatorar_completo(self, N: int) -> Dict[str, object]:
        t0 = time.perf_counter()
        if N < 2:
            return {
                "N": str(N), "bits": N.bit_length(), "digitos": len(str(abs(N))),
                "eh_primo": False, "tags_especiais": [], "fatores": [], "pendentes": [],
                "forma_canonica": str(N), "passos": 0, "tempo_ms": 0.0,
                "metodos": [], "completa": True
            }
        if eh_primo_v49(N):
            tags = classificar_especiais(N)
            dt = (time.perf_counter() - t0) * 1000.0
            return {
                "N": str(N), "bits": N.bit_length(), "digitos": len(str(N)),
                "eh_primo": True, "tags_especiais": tags, "fatores": [str(N)],
                "pendentes": [], "forma_canonica": f"{N} (PRIMO)", "passos": 1,
                "tempo_ms": round(dt, 4), "metodos": ["Peneira v4.9 + Certificação"],
                "completa": True
            }
        primos, pendentes, metodos = [], [], set()
        passos, atual = 0, N
        for p in PRIMOS_PEQUENOS_2_7993:
            if p * p > atual:
                break
            if atual % p == 0:
                metodos.add("Crivo/Roda (<=7993)")
                while atual % p == 0:
                    primos.append(p)
                    atual //= p
                    passos += 1
        pilha = [atual] if atual > 1 else []
        while pilha:
            ramo = pilha.pop()
            if eh_primo_v49(ramo):
                primos.append(ramo)
                continue
            f1, f2, ps, mt = self._dividir_ramo_composto(ramo)
            passos += ps
            metodos.add(mt)
            if f1 and f2:
                pilha.extend([f1, f2])
            else:
                pendentes.append(ramo)
        primos.sort()
        partes = [f"{p}^{e}" if e > 1 else f"{p}" for p, e in sorted(Counter(primos).items())]
        if pendentes:
            partes.extend(f"[{c} composto]" for c in pendentes)
        dt = (time.perf_counter() - t0) * 1000.0
        return {
            "N": str(N), "bits": N.bit_length(), "digitos": len(str(N)), "eh_primo": False,
            "tags_especiais": [], "fatores": [str(f) for f in primos],
            "pendentes": [str(p) for p in pendentes], "forma_canonica": " * ".join(partes),
            "passos": passos, "tempo_ms": round(dt, 4), "metodos": sorted(metodos),
            "completa": len(pendentes) == 0
        }


# ==============================================================================
# MÓDULO 6: MINERAÇÃO DE CADEIAS PRIMITIVAS
# ==============================================================================

def buscar_cadeia_cunningham(start: int, comprimento: int, tipo: int = 1) -> Dict[str, object]:
    if not eh_primo_v49(start):
        return {"start": start, "tipo": tipo, "cadeia": [], "sucesso": False}
    cadeia, atual = [start], start
    for _ in range(comprimento - 1):
        prox = 2 * atual + 1 if tipo == 1 else 2 * atual - 1
        if eh_primo_v49(prox):
            cadeia.append(prox)
            atual = prox
        else:
            break
    return {
        "start": start, "tipo": tipo, "cadeia": cadeia,
        "comprimento_atingido": len(cadeia), "sucesso": len(cadeia) == comprimento
    }


def buscar_bi_twin_chain(n: int, comprimento: int) -> Dict[str, object]:
    if n % 2 != 0 or n < 4:
        return {"n": n, "pares_gemeos": [], "primos": [], "sucesso": False}
    pares, atual = [], n
    for _ in range(comprimento):
        p1, p2 = atual - 1, atual + 1
        if not (eh_primo_v49(p1) and eh_primo_v49(p2)):
            break
        pares.append((p1, p2))
        atual *= 2
    return {
        "n": n, "comprimento_atingido": len(pares), "pares_gemeos": pares,
        "primos": [p for par in pares for p in par], "sucesso": len(pares) == comprimento
    }


def procurar_bi_twin_chain(comprimento: int, n_max: int = 500_000) -> Dict[str, object]:
    for n in range(4, n_max + 1, 2):
        res = buscar_bi_twin_chain(n, comprimento)
        if res["sucesso"]:
            return res
    return {"n": None, "comprimento_atingido": 0, "pares_gemeos": [], "primos": [], "sucesso": False}


# ==============================================================================
# MÓDULO 7: PARSER AST SEGURO
# ==============================================================================

_OPERADORES_SEGUROS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.FloorDiv: operator.floordiv, ast.Pow: operator.pow,
    ast.USub: operator.neg, ast.UAdd: operator.pos,
}


def avaliar_expressao_inteira(expr: str) -> int:
    limpo = str(expr).strip().replace("^", "**").replace("_", "")
    if not limpo:
        raise ValueError("Entrada vazia.")
    if limpo.isdigit():
        return int(limpo)

    def _eval(node):
        if isinstance(node, ast.Constant) and isinstance(node.value, float):
            raise ValueError("Apenas inteiros são permitidos. Não use pontos decimais.")
        if isinstance(node, ast.Constant) and isinstance(node.value, int):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in _OPERADORES_SEGUROS:
            e, d = _eval(node.left), _eval(node.right)
            if isinstance(node.op, ast.Pow) and d > 4096:
                raise ValueError("Expoente máximo: 4096.")
            return _OPERADORES_SEGUROS[type(node.op)](e, d)
        if isinstance(node, ast.UnaryOp) and type(node.op) in _OPERADORES_SEGUROS:
            return _OPERADORES_SEGUROS[type(node.op)](_eval(node.operand))
        raise ValueError(f"Expressão inválida: '{expr}'")

    res = _eval(ast.parse(limpo, mode="eval").body)
    if not isinstance(res, int):
        raise ValueError("Resultado deve ser inteiro.")
    return res


# ==============================================================================
# MÓDULO 7: PAINEL WEB E SERVIDOR API REST
# ==============================================================================

HTML_PAINEL_WEB = """<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="UTF-8"><title>Primos v4.9</title>
<style>body{font-family:sans-serif;background:#0f172a;color:#f8fafc;padding:24px}.c{max-width:900px;margin:auto;background:#1e293b;padding:24px;border-radius:10px}.row{display:flex;gap:10px;margin-bottom:12px}input{flex:1;padding:10px;background:#0f172a;color:#fff;border:1px solid #475569;border-radius:5px}button{padding:10px 15px;background:#2563eb;color:#fff;border:none;border-radius:5px;cursor:pointer}.p{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:15px}.p button{background:#334155;font-size:12px}pre{background:#0b1120;padding:15px;border-radius:5px;color:#a7f3d0;overflow-x:auto}.b{padding:4px 8px;border-radius:4px;font-weight:bold;display:inline-block;margin-bottom:10px}.ok{background:#14532d;color:#86efac}.cp{background:#1e3a8a;color:#93c5fd}.er{background:#7f1d1d;color:#fca5a5}.ecm{background:#7c2d12;color:#fdba74}h3{margin-top:20px;color:#38bdf8}</style></head>
<body><div class="c"><h1>Sistema Heurístico v4.9 — ECM Edition</h1>
<div class="row"><input id="n" value="2147483647"><button onclick="fat()">Fatorar</button></div>
<div class="p">
<button onclick="s('2147483647')">Mersenne M31</button>
<button onclick="s('1018081')">1009²</button>
<button onclick="s('2**64 - 1')">2^64-1</button>
<button onclick="s('100003 * 100057 * 1000003')">3 Primos</button>
<button onclick="s('1000000007 * 1000000009')">ECM 60 bits</button>
<button onclick="s('2.5')">Erro Float</button>
</div>
<h3>Mineração Matemática (Cadeias Primitivas)</h3>
<div class="row"><input id="cstart" value="2"><input id="ccomp" value="5" style="max-width:80px"><input id="ctipo" value="1" style="max-width:60px"><button onclick="cun()">Cunningham</button></div>
<div class="row"><input id="bnmax" value="100000"><input id="bcomp" value="3" style="max-width:80px"><button onclick="btw()">Buscar Bi-Twin</button></div>
<div id="badge"></div><pre id="out">Aguardando...</pre></div>
<script>
function s(v){document.getElementById('n').value=v;fat();}
async function fat(){await post('/fatorar',{n:document.getElementById('n').value});}
async function cun(){const q=`start=${document.getElementById('cstart').value}&comp=${document.getElementById('ccomp').value}&tipo=${document.getElementById('ctipo').value}`;await get('/cunningham?'+q);}
async function btw(){const q=`comp=${document.getElementById('bcomp').value}&nmax=${document.getElementById('bnmax').value}`;await get('/bitwin?'+q);}
async function post(u,b){const o=document.getElementById('out'),bd=document.getElementById('badge');o.textContent='...';try{const r=await fetch(u,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)});const d=await r.json();let badge='';if(d.erro)badge='<span class="b er">ERRO</span>';else if(d.eh_primo)badge='<span class="b ok">PRIMO</span>';else{const met=(d.metodos||[]).join(',');const usaEcm=met.includes('ECM');badge=usaEcm?'<span class="b ecm">FATORADO VIA ECM</span>':'<span class="b cp">COMPOSTO</span>';}bd.innerHTML=badge;o.textContent=JSON.stringify(d,null,2);}catch(e){o.textContent='Erro: '+e;}}
async function get(u){const o=document.getElementById('out'),bd=document.getElementById('badge');o.textContent='...';try{const r=await fetch(u);const d=await r.json();bd.innerHTML=d.sucesso?'<span class="b ok">CADEIA ENCONTRADA</span>':'<span class="b cp">NÃO ENCONTRADA</span>';o.textContent=JSON.stringify(d,null,2);}catch(e){o.textContent='Erro: '+e;}}
</script></body></html>"""

FATORADOR_GLOBAL = FatoradorRecursivoV49()


class HandlerAPIPrimos(BaseHTTPRequestHandler):
    def _enviar_json(self, codigo: int, payload: Dict[str, object]) -> None:
        corpo = json.dumps(payload, indent=2, ensure_ascii=False).encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def _enviar_html(self, html: str) -> None:
        corpo = html.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def do_OPTIONS(self):
        self._enviar_json(200, {"status": "ok"})

    def do_GET(self):
        p = urlparse(self.path)
        if p.path == "/":
            self._enviar_html(HTML_PAINEL_WEB)
            return
        if p.path == "/health":
            self._enviar_json(200, {
                "status": "online",
                "versao": "4.9",
                "motores": [
                    "Roda 510.510", "Lei 16", "Bhaskara Mod 64/60",
                    "ECM (Lenstra 1985)", "Pollard-Brent",
                    "Cunningham", "Bi-Twin Chain"
                ]
            })
            return
        if p.path == "/fatorar":
            qs = parse_qs(p.query)
            try:
                expr = qs.get("n", [""])[0]
                if not expr:
                    raise ValueError("Parâmetro 'n' obrigatório.")
                self._enviar_json(200, FATORADOR_GLOBAL.fatorar_completo(avaliar_expressao_inteira(expr)))
            except Exception as e:
                self._enviar_json(400, {"erro": str(e)})
            return
        if p.path == "/cunningham":
            qs = parse_qs(p.query)
            try:
                self._enviar_json(200, buscar_cadeia_cunningham(
                    int(qs.get("start", ["2"])[0]),
                    int(qs.get("comp", ["5"])[0]),
                    int(qs.get("tipo", ["1"])[0])
                ))
            except Exception as e:
                self._enviar_json(400, {"erro": str(e)})
            return
        if p.path == "/bitwin":
            qs = parse_qs(p.query)
            try:
                self._enviar_json(200, procurar_bi_twin_chain(
                    int(qs.get("comp", ["3"])[0]),
                    int(qs.get("nmax", ["100000"])[0])
                ))
            except Exception as e:
                self._enviar_json(400, {"erro": str(e)})
            return
        self._enviar_json(404, {"erro": f"Endpoint '{p.path}' não encontrado."})

    def do_POST(self):
        p = urlparse(self.path)
        try:
            dados = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))).decode("utf-8"))
        except Exception:
            self._enviar_json(400, {"erro": "JSON inválido."})
            return
        if p.path == "/fatorar":
            try:
                self._enviar_json(200, FATORADOR_GLOBAL.fatorar_completo(avaliar_expressao_inteira(str(dados.get("n", "")))))
            except Exception as e:
                self._enviar_json(400, {"erro": str(e)})
            return
        if p.path == "/lote":
            lista = dados.get("numeros", [])
            if not isinstance(lista, list) or not lista:
                self._enviar_json(400, {"erro": "Campo 'numeros' vazio."})
                return
            if len(lista) > 100:
                self._enviar_json(400, {"erro": "Máx 100 por lote."})
                return
            res = []
            for it in lista:
                try:
                    res.append(FATORADOR_GLOBAL.fatorar_completo(avaliar_expressao_inteira(str(it))))
                except Exception as e:
                    res.append({"entrada": str(it), "erro": str(e)})
            self._enviar_json(200, {"total": len(res), "resultados": res})
            return
        if p.path == "/cunningham":
            try:
                self._enviar_json(200, buscar_cadeia_cunningham(
                    int(dados.get("start", 2)), int(dados.get("comp", 5)), int(dados.get("tipo", 1))
                ))
            except Exception as e:
                self._enviar_json(400, {"erro": str(e)})
            return
        if p.path == "/bitwin":
            try:
                self._enviar_json(200, buscar_bi_twin_chain(int(dados.get("n", 6)), int(dados.get("comp", 3))))
            except Exception as e:
                self._enviar_json(400, {"erro": str(e)})
            return
        self._enviar_json(404, {"erro": "Endpoint não encontrado."})

    def log_message(self, fmt, *args):
        print(f"[API v4.9] {self.address_string()} - {fmt % args}")


def calcular_sha256_arquivo() -> str:
    try:
        with open(__file__, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()
    except Exception:
        return "EXECUTAR_LOCALMENTE_PARA_HASH_DO_ARQUIVO"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="API REST Primos v4.9")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    servidor = ThreadingHTTPServer((args.host, args.port), HandlerAPIPrimos)
    print("=" * 82)
    print("SISTEMA HEURÍSTICO DE PRIMOS v4.9 — API REST + ECM (LENSTRA 1985)")
    print("=" * 82)
    print(f" Arquivo       : sistema_heuristico_primos-v4.9_api.py")
    print(f" SHA-256       : {calcular_sha256_arquivo()}")
    print(f" Painel Web    : http://{args.host}:{args.port}/")
    print(f" Health Check  : http://{args.host}:{args.port}/health")
    print(f" Fatoração GET : /fatorar?n=143")
    print(f" Fatoração POST: /fatorar {{\"n\": \"2**64-1\"}}")
    print(f" Lote POST     : /lote {{\"numeros\": [...]}}")
    print(f" Cunningham GET: /cunningham?start=2&comp=5&tipo=1")
    print(f" Bi-Twin GET   : /bitwin?comp=3&nmax=100000")
    print(" Ctrl+C para encerrar.")
    print("=" * 82)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor encerrado.")
        servidor.server_close()