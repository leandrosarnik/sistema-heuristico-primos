#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Sistema Heuristico de Primos - v6.5 (Full Stack & RSA Audit Edition)
Arquitetura: Roda Primorial 30030 + MDC em Bloco + Lei 16 + Lucas-Selfridge
             + Auditoria Criptografica RSA (NIST FIPS 186-5)
             + Rastreamento Reverso de Cadeias de Cunningham
             + Classificacao Modular (mod 3, mod 4, mod 30)
             + Mineracao Continua com Exportacao JSON
             + Dashboard de Estatisticas (matplotlib)
             + API REST (Flask) com Auditoria RSA
             + Historico Persistente (SQLite)
Uso: Pesquisa matematica, benchmarking, auditoria RSA, mineracao continua,
     dashboard analitico, API de integracao e historico persistente.
Autor: Leandro Israel Sarnik
Versao: 6.5
"""
import os
import time
import math
import secrets
import argparse
import multiprocessing as mp
import json
import sqlite3
from datetime import datetime
from pathlib import Path
from collections import defaultdict
from typing import Optional

# ==============================================================================
# 1. FILTRO DE ALTA DENSIDADE (RODA 30030 + PRODUCT TREE GCD)
# ==============================================================================
class FiltroCompostosAltaDensidade:
    def __init__(self, limite_primos_bloco: int = 50_000):
        self.limite_bloco = limite_primos_bloco
        self.roda_mod = 30030
        self.residuos_validos = frozenset(
            r for r in range(1, self.roda_mod, 2)
            if math.gcd(r, self.roda_mod) == 1
        )
        primos_bloco = self._gerar_primos_pequenos(limite_primos_bloco)
        self.produto_primos = math.prod(primos_bloco)
        self.qtd_primos_bloco = len(primos_bloco)

    @staticmethod
    def _gerar_primos_pequenos(limite: int) -> list:
        crivo = bytearray(b"\x01") * (limite + 1)
        crivo[0:2] = b"\x00\x00"
        for i in range(2, math.isqrt(limite) + 1):
            if crivo[i]:
                crivo[i * i : limite + 1 : i] = b"\x00" * ((limite - i * i) // i + 1)
        return [p for p in range(17, limite + 1) if crivo[p]]

    def candidato_viavel(self, n: int) -> bool:
        if n < 2:
            return False
        if n in (2, 3, 5, 7, 11, 13):
            return True
        if (n & 1) == 0:
            return False
        if (n % self.roda_mod) not in self.residuos_validos:
            return False
        g = math.gcd(n, self.produto_primos)
        if n <= self.limite_bloco:
            return g == n
        return g == 1

# ==============================================================================
# 2. LEI 16 + LUCAS-SELFRIDGE (BAILLIE-PSW)
# ==============================================================================
def lei_16_quadratica(n: int) -> bool:
    if (n & 1) == 0:
        return False
    if (n & 7) == 1:
        r = math.isqrt(n)
        if r * r == n:
            return False
    return True

def _jacobi(a: int, n: int) -> int:
    if n <= 0 or (n & 1) == 0:
        return 0
    a %= n
    t = 1
    while a != 0:
        while (a & 1) == 0:
            a >>= 1
            r = n & 7
            if r == 3 or r == 5:
                t = -t
        a, n = n, a
        if (a & 3) == 3 and (n & 3) == 3:
            t = -t
        a %= n
    return t if n == 1 else 0

def filtro_lucas_selfridge(n: int) -> bool:
    d = 5
    sinal = 1
    while True:
        d_atual = d * sinal
        j = _jacobi(d_atual, n)
        if j == -1:
            break
        if j == 0:
            return abs(d_atual) == n
        d += 2
        sinal = -sinal
    q = (1 - d_atual) // 4
    d_exp = n + 1
    s = 0
    while (d_exp & 1) == 0:
        d_exp >>= 1
        s += 1
    u = 1
    v = 1
    qk = q % n
    for bit in bin(d_exp)[3:]:
        u = (u * v) % n
        v = (v * v - 2 * qk) % n
        qk = (qk * qk) % n
        if bit == "1":
            u_novo = u + v
            if u_novo & 1:
                u_novo += n
            u_novo = (u_novo >> 1) % n
            v_novo = d_atual * u + v
            if v_novo & 1:
                v_novo += n
            v_novo = (v_novo >> 1) % n
            u, v = u_novo, v_novo
        qk = (qk * q) % n
    if u == 0 or v == 0:
        return True
    for _ in range(s - 1):
        v = (v * v - 2 * qk) % n
        qk = (qk * qk) % n
        if v == 0:
            return True
    return False

def eh_primo_v6(n: int, filtro: FiltroCompostosAltaDensidade) -> bool:
    if not filtro.candidato_viavel(n):
        return False
    if n <= filtro.limite_bloco:
        return True
    if not lei_16_quadratica(n):
        return False
    if pow(2, n - 1, n) != 1:
        return False
    return filtro_lucas_selfridge(n)

def eh_primo_simples(n: int) -> bool:
    if n < 2:
        return False
    if n in (2, 3, 5, 7, 11, 13):
        return True
    if n % 2 == 0 or n % 3 == 0 or n % 5 == 0:
        return False
    for i in range(5, int(math.isqrt(n)) + 1, 6):
        if n % i == 0 or n % (i + 2) == 0:
            return False
    return True

# ==============================================================================
# 2.5 AUDITORIA CRIPTOGRÁFICA RSA (NIST FIPS 186-5)
# ==============================================================================
def auditar_par_rsa(p: int, q: int, filtro: FiltroCompostosAltaDensidade) -> dict:
    alertas = []
    p_primo = eh_primo_v6(p, filtro)
    q_primo = eh_primo_v6(q, filtro)
    
    if not p_primo:
        alertas.append("CRITICO: Fator p falhou no teste de primalidade Baillie-PSW/Lei 16.")
    if not q_primo:
        alertas.append("CRITICO: Fator q falhou no teste de primalidade Baillie-PSW/Lei 16.")
    if p == q:
        alertas.append("CRITICO: p e q sao identicos (N e um quadrado perfeito, facilmente quebravel).")

    n = p * q
    bits_n = n.bit_length()
    bits_p = p.bit_length()
    bits_q = q.bit_length()

    if bits_n < 2048:
        alertas.append(f"AVISO NIST FIPS 186-5: Modulo N possui {bits_n} bits (minimo recomendado: 2048 bits).")

    if abs(bits_p - bits_q) > 2:
        alertas.append(f"AVISO: Desbalanceamento de tamanho entre p ({bits_p} bits) e q ({bits_q} bits).")

    diff = abs(p - q)
    limite_fermat = 1 << max(1, (bits_n // 2) - 100)
    if diff < limite_fermat:
        alertas.append("CRITICO: |p - q| e muito pequeno; vulneravel a fatoracao de Fermat / Bhaskara.")

    if math.gcd(p - 1, q - 1) > 1024:
        alertas.append("AVISO: mdc(p-1, q-1) elevado reduz a ordem multiplicativa do grupo.")

    def _entropia_bits(val: int) -> float:
        b = bin(val)[2:]
        if not b:
            return 0.0
        p1 = b.count("1") / len(b)
        p0 = 1.0 - p1
        ent = 0.0
        if p1 > 0:
            ent -= p1 * math.log2(p1)
        if p0 > 0:
            ent -= p0 * math.log2(p0)
        return ent

    ent_p = _entropia_bits(p)
    ent_q = _entropia_bits(q)
    if ent_p < 0.90 or ent_q < 0.90:
        alertas.append(f"AVISO: Baixa entropia binaria detectada (p={ent_p:.4f}, q={ent_q:.4f}).")

    seguro = len(alertas) == 0
    return {
        "seguro": seguro,
        "status": "APROVADO (NIST FIPS 186-5)" if seguro else "REPROVADO / COM ALERTAS",
        "bits_modulo": bits_n,
        "bits_p": bits_p,
        "bits_q": bits_q,
        "p_primo": p_primo,
        "q_primo": q_primo,
        "entropia_p": round(ent_p, 6),
        "entropia_q": round(ent_q, 6),
        "diferenca_bits": abs(bits_p - bits_q),
        "alertas": alertas,
    }

# ==============================================================================
# 3. CLASSIFICADORES MODULARES
# ==============================================================================
def soma_digitos(n: int) -> int:
    return sum(int(d) for d in str(n))

def classificar_grupo_genetico(n: int) -> dict:
    res = n % 3
    if res == 0:
        return {"grupo": 0, "nome": "Grupo 0 (p ≡ 0 mod 3)", "observacao": "Apenas o primo 3"}
    elif res == 1:
        return {"grupo": 1, "nome": "Grupo 1 (p ≡ 1 mod 3)", "observacao": "Linhagem genérica"}
    else:
        return {"grupo": 2, "nome": "Grupo 2 (p ≡ 2 mod 3)", "observacao": "Cadeia de Cunningham tipo 1"}

def classificar_familia_mod4(n: int) -> str:
    if n == 2:
        return "2 (caso especial)"
    res = n % 4
    if res == 1:
        return "4k+1 (soma de dois quadrados)"
    return "4k+3 (nao e soma de dois quadrados)"

def classificar_familia_mod30(n: int) -> str:
    if n in (2, 3, 5):
        return f"Primo base ({n})"
    res = n % 30
    return f"30k+{res}"

# ==============================================================================
# 4. RASTREAMENTO REVERSO DE CADEIA DE CUNNINGHAM
# ==============================================================================
def rastrear_cascata_reversa(p: int, filtro: Optional[FiltroCompostosAltaDensidade] = None) -> list:
    if filtro is None:
        eh_p = eh_primo_simples
    else:
        eh_p = lambda x: eh_primo_v6(x, filtro)

    if not eh_p(p):
        return []
    cadeia = [p]
    atual = p
    while True:
        if (atual - 1) % 2 != 0:
            break
        anterior = (atual - 1) // 2
        if anterior < 2:
            break
        if eh_p(anterior):
            cadeia.append(anterior)
            atual = anterior
        else:
            break
    cadeia.reverse()
    return cadeia

def analisar_primo_completo(p: int, filtro: Optional[FiltroCompostosAltaDensidade] = None) -> dict:
    cadeia = rastrear_cascata_reversa(p, filtro)
    profundidade = len(cadeia) - 1
    gen = classificar_grupo_genetico(p)
    membros = []
    for membro in cadeia:
        g = classificar_grupo_genetico(membro)
        membros.append({
            "valor": str(membro),
            "bits": membro.bit_length(),
            "grupo": g["nome"],
            "mod4": classificar_familia_mod4(membro),
            "mod30": classificar_familia_mod30(membro),
            "soma_digitos": soma_digitos(membro),
        })
    return {
        "primo": str(p),
        "bits": p.bit_length(),
        "profundidade_cadeia": profundidade,
        "cadeia": [str(x) for x in cadeia],
        "membros": membros,
        "classificacao_topo": {
            "genetico": gen["nome"],
            "mod4": classificar_familia_mod4(p),
            "mod30": classificar_familia_mod30(p),
        },
    }

# ==============================================================================
# 5. MINERAÇÃO MULTI-CORE
# ==============================================================================
_FILTRO_GLOBAL = None

def _init_worker(limite_bloco: int):
    global _FILTRO_GLOBAL
    _FILTRO_GLOBAL = FiltroCompostosAltaDensidade(limite_bloco)

def _tarefa_minerar_bloco(args):
    bits, tentativas = args
    filtro = _FILTRO_GLOBAL
    barrados = 0
    for i in range(1, tentativas + 1):
        cand = secrets.randbits(bits) | (1 << (bits - 1)) | 1
        if not filtro.candidato_viavel(cand):
            barrados += 1
            continue
        if lei_16_quadratica(cand) and pow(2, cand - 1, cand) == 1:
            if filtro_lucas_selfridge(cand):
                return (cand, i, barrados)
    return (None, tentativas, barrados)

def minerar_primo_multicore(bits: int, workers=None):
    if workers is None:
        workers = max(1, os.cpu_count() or 1)
    t0 = time.perf_counter()
    total_testados = 0
    total_barrados = 0
    lote = max(250, bits // 2)
    with mp.Pool(processes=workers, initializer=_init_worker, initargs=(50_000,)) as pool:
        while True:
            tarefas = [(bits, lote) for _ in range(workers)]
            for primo, testados, barrados in pool.imap_unordered(_tarefa_minerar_bloco, tarefas):
                total_testados += testados
                total_barrados += barrados
                if primo is not None:
                    pool.terminate()
                    dt = time.perf_counter() - t0
                    return primo, {
                        "tempo_s": dt,
                        "workers": workers,
                        "testados": total_testados,
                        "barrados": total_barrados,
                        "taxa_rejeicao": (total_barrados / total_testados * 100) if total_testados else 0.0,
                    }

# ==============================================================================
# 6. HISTÓRICO PERSISTENTE (SQLite)
# ==============================================================================
class HistoricoOperacoes:
    def __init__(self, db_path='historico_primos.db'):
        self.db_path = db_path
        self._inicializar_banco()
    
    def _inicializar_banco(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS primos_minerados (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                primo TEXT NOT NULL,
                bits INTEGER NOT NULL,
                profundidade_cadeia INTEGER NOT NULL,
                grupo_genetico TEXT NOT NULL,
                familia_mod4 TEXT NOT NULL,
                familia_mod30 TEXT NOT NULL,
                tempo_mineracao REAL NOT NULL,
                candidatos_testados INTEGER NOT NULL,
                cadeia_completa TEXT NOT NULL
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS testes_primalidade (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                numero TEXT NOT NULL,
                resultado BOOLEAN NOT NULL,
                tempo_ms REAL NOT NULL
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS auditorias_rsa (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                primo_p TEXT NOT NULL,
                primo_q TEXT NOT NULL,
                bits_modulo INTEGER NOT NULL,
                seguro BOOLEAN NOT NULL,
                alertas TEXT
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def salvar_primo_minerado(self, analise: dict, stats: dict):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO primos_minerados 
            (timestamp, primo, bits, profundidade_cadeia, grupo_genetico, 
             familia_mod4, familia_mod30, tempo_mineracao, candidatos_testados, cadeia_completa)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            datetime.now().isoformat(),
            analise['primo'],
            analise['bits'],
            analise['profundidade_cadeia'],
            analise['classificacao_topo']['genetico'],
            analise['classificacao_topo']['mod4'],
            analise['classificacao_topo']['mod30'],
            stats['tempo_s'],
            stats['testados'],
            json.dumps(analise['cadeia'])
        ))
        
        conn.commit()
        conn.close()
    
    def salvar_teste_primalidade(self, numero: int, resultado: bool, tempo_ms: float):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO testes_primalidade (timestamp, numero, resultado, tempo_ms)
            VALUES (?, ?, ?, ?)
        ''', (
            datetime.now().isoformat(),
            str(numero),
            resultado,
            tempo_ms
        ))
        
        conn.commit()
        conn.close()
    
    def salvar_auditoria_rsa(self, p: int, q: int, relatorio: dict):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO auditorias_rsa 
            (timestamp, primo_p, primo_q, bits_modulo, seguro, alertas)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            datetime.now().isoformat(),
            str(p),
            str(q),
            relatorio['bits_modulo'],
            relatorio['seguro'],
            json.dumps(relatorio.get('alertas', []), ensure_ascii=False)
        ))
        
        conn.commit()
        conn.close()
    
    def consultar_ultimos_primos(self, limite=10):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT timestamp, primo, bits, profundidade_cadeia, grupo_genetico
            FROM primos_minerados
            ORDER BY id DESC
            LIMIT ?
        ''', (limite,))
        
        resultados = cursor.fetchall()
        conn.close()
        return resultados
    
    def estatisticas_gerais(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        stats = {}
        
        cursor.execute('SELECT COUNT(*) FROM primos_minerados')
        stats['total_primos'] = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM testes_primalidade')
        stats['total_testes'] = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM auditorias_rsa')
        stats['total_auditorias'] = cursor.fetchone()[0]

        cursor.execute('SELECT COUNT(*) FROM auditorias_rsa WHERE seguro = 1')
        stats['auditorias_aprovadas'] = cursor.fetchone()[0]
        
        cursor.execute('''
            SELECT grupo_genetico, COUNT(*) 
            FROM primos_minerados 
            GROUP BY grupo_genetico
        ''')
        stats['distribuicao_grupos'] = dict(cursor.fetchall())
        
        cursor.execute('''
            SELECT profundidade_cadeia, COUNT(*) 
            FROM primos_minerados 
            GROUP BY profundidade_cadeia
        ''')
        stats['distribuicao_profundidades'] = dict(cursor.fetchall())
        
        conn.close()
        return stats

# ==============================================================================
# 7. DASHBOARD DE ESTATÍSTICAS
# ==============================================================================
class DashboardEstatisticas:
    def __init__(self, historico: HistoricoOperacoes):
        self.historico = historico
    
    def gerar_grafico_cadeias(self):
        try:
            import matplotlib.pyplot as plt
            
            stats = self.historico.estatisticas_gerais()
            profundidades = stats['distribuicao_profundidades']
            
            if not profundidades:
                print("Nenhum dado disponível para gerar gráfico.")
                return
            
            profs = sorted([int(k) for k in profundidades.keys()])
            contagens = [profundidades[p] if p in profundidades else profundidades[str(p)] for p in profs]
            
            plt.figure(figsize=(10, 6))
            plt.bar(profs, contagens, color='steelblue')
            plt.xlabel('Profundidade da Cadeia (níveis)')
            plt.ylabel('Frequência')
            plt.title('Distribuição de Profundidades de Cadeias de Cunningham')
            plt.savefig('dashboard_cadeias.png')
            print("Gráfico salvo em: dashboard_cadeias.png")
            plt.show()
        except ImportError:
            print("matplotlib não instalado. Execute: pip install matplotlib")
    
    def gerar_grafico_grupos(self):
        try:
            import matplotlib.pyplot as plt
            
            stats = self.historico.estatisticas_gerais()
            grupos = stats['distribuicao_grupos']
            
            if not grupos:
                print("Nenhum dado disponível para gerar gráfico.")
                return
            
            labels = list(grupos.keys())
            contagens = list(grupos.values())
            
            plt.figure(figsize=(8, 8))
            plt.pie(contagens, labels=labels, autopct='%1.1f%%', startangle=90)
            plt.title('Distribuição de Grupos Genéticos (mod 3)')
            plt.savefig('dashboard_grupos.png')
            print("Gráfico salvo em: dashboard_grupos.png")
            plt.show()
        except ImportError:
            print("matplotlib não instalado. Execute: pip install matplotlib")
    
    def exportar_relatorio(self, arquivo='relatorio_estatisticas.txt'):
        stats = self.historico.estatisticas_gerais()
        
        with open(arquivo, 'w', encoding='utf-8') as f:
            f.write("=" * 70 + "\n")
            f.write("RELATÓRIO DE ESTATÍSTICAS - Sistema Heurístico v6.5\n")
            f.write("=" * 70 + "\n\n")
            
            f.write(f"Total de primos minerados: {stats['total_primos']}\n")
            f.write(f"Total de testes de primalidade: {stats['total_testes']}\n")
            f.write(f"Total de auditorias RSA: {stats['total_auditorias']} (Aprovadas: {stats['auditorias_aprovadas']})\n\n")
            
            f.write("Distribuição de Profundidades de Cadeia:\n")
            for prof in sorted(stats['distribuicao_profundidades'].keys(), key=int):
                f.write(f"  Profundidade {prof}: {stats['distribuicao_profundidades'][prof]}\n")
            
            f.write("\nDistribuição de Grupos Genéticos:\n")
            for grupo in sorted(stats['distribuicao_grupos'].keys()):
                f.write(f"  {grupo}: {stats['distribuicao_grupos'][grupo]}\n")
        
        print(f"Relatório salvo em: {arquivo}")

# ==============================================================================
# 8. API REST (Flask) - COM AUDITORIA RSA INTEGRADA
# ==============================================================================
def iniciar_api_server(porta=5000):
    try:
        from flask import Flask, request, jsonify
        
        app = Flask(__name__)
        filtro = FiltroCompostosAltaDensidade(50_000)
        historico = HistoricoOperacoes()
        
        @app.route('/api/minerar', methods=['POST'])
        def api_minerar():
            dados = request.get_json() or {}
            bits = int(dados.get('bits', 1024))
            if bits < 16:
                return jsonify({'sucesso': False, 'erro': 'Mínimo 16 bits'}), 400
            
            try:
                primo, stats = minerar_primo_multicore(bits)
                analise = analisar_primo_completo(primo, filtro)
                historico.salvar_primo_minerado(analise, stats)
                
                return jsonify({
                    'sucesso': True,
                    'primo': analise,
                    'stats': stats
                })
            except Exception as e:
                return jsonify({'sucesso': False, 'erro': str(e)}), 500
        
        @app.route('/api/testar_primalidade', methods=['POST'])
        def api_testar_primalidade():
            dados = request.get_json() or {}
            numero = dados.get('numero')
            
            if numero is None:
                return jsonify({'sucesso': False, 'erro': 'Número não fornecido'}), 400
            
            try:
                val = int(numero)
                t0 = time.perf_counter()
                resultado = eh_primo_v6(val, filtro)
                tempo_ms = (time.perf_counter() - t0) * 1000
                historico.salvar_teste_primalidade(val, resultado, tempo_ms)
                
                return jsonify({
                    'sucesso': True,
                    'numero': str(val),
                    'primo': resultado,
                    'tempo_ms': round(tempo_ms, 4)
                })
            except Exception as e:
                return jsonify({'sucesso': False, 'erro': str(e)}), 500
        
        @app.route('/api/analisar_primo', methods=['POST'])
        def api_analisar_primo():
            dados = request.get_json() or {}
            numero = dados.get('numero')
            
            if numero is None:
                return jsonify({'sucesso': False, 'erro': 'Número não fornecido'}), 400
            
            try:
                val = int(numero)
                if not eh_primo_v6(val, filtro):
                    return jsonify({'sucesso': False, 'erro': 'O número informado não é primo'}), 400
                analise = analisar_primo_completo(val, filtro)
                return jsonify({
                    'sucesso': True,
                    'analise': analise
                })
            except Exception as e:
                return jsonify({'sucesso': False, 'erro': str(e)}), 500

        @app.route('/api/auditar_rsa', methods=['POST'])
        def api_auditar_rsa():
            dados = request.get_json() or {}
            p_raw = dados.get('p')
            q_raw = dados.get('q')

            if p_raw is None or q_raw is None:
                return jsonify({'sucesso': False, 'erro': 'Os parâmetros "p" e "q" são obrigatórios.'}), 400

            try:
                p = int(p_raw)
                q = int(q_raw)
                if p < 2 or q < 2:
                    return jsonify({'sucesso': False, 'erro': 'p e q devem ser inteiros >= 2.'}), 400

                relatorio = auditar_par_rsa(p, q, filtro)
                historico.salvar_auditoria_rsa(p, q, relatorio)

                return jsonify({
                    'sucesso': True,
                    'auditoria': relatorio
                })
            except ValueError:
                return jsonify({'sucesso': False, 'erro': 'p e q devem ser inteiros válidos.'}), 400
            except Exception as e:
                return jsonify({'sucesso': False, 'erro': str(e)}), 500
        
        @app.route('/api/estatisticas', methods=['GET'])
        def api_estatisticas():
            try:
                stats = historico.estatisticas_gerais()
                return jsonify({
                    'sucesso': True,
                    'estatisticas': stats
                })
            except Exception as e:
                return jsonify({'sucesso': False, 'erro': str(e)}), 500
        
        @app.route('/api/health', methods=['GET'])
        def health_check():
            return jsonify({'status': 'ok', 'versao': '6.5'})
        
        print(f"\n[API REST] Servidor iniciando em http://localhost:{porta}")
        print("[API REST] Endpoints disponíveis:")
        print("  POST /api/minerar            - Minerar primo multi-core")
        print("  POST /api/testar_primalidade - Testar primalidade v6")
        print("  POST /api/analisar_primo     - Analisar primo existente")
        print("  POST /api/auditar_rsa        - Auditar par RSA (p, q) NIST FIPS 186-5")
        print("  GET  /api/estatisticas       - Estatísticas do histórico SQLite")
        print("  GET  /api/health             - Health check")
        print("[API REST] Pressione Ctrl+C para parar\n")
        
        app.run(host='0.0.0.0', port=porta, debug=False)
        
    except ImportError:
        print("Flask não instalado. Execute: pip install flask")

# ==============================================================================
# 9. MINERAÇÃO CONTÍNUA COM EXPORTAÇÃO
# ==============================================================================
def mineracao_continua(bits: int, max_primos: int = 0, diretorio_saida: str = "primos_minerados", workers=None, historico: HistoricoOperacoes = None):
    Path(diretorio_saida).mkdir(parents=True, exist_ok=True)
    filtro = FiltroCompostosAltaDensidade(50_000)
    contador = 0
    inicio_global = time.perf_counter()
    
    print(f"\n{'=' * 72}")
    print(f"  MINERAÇÃO CONTÍNUA v6.5")
    print(f"  Bits: {bits} | Meta: {'ilimitada' if max_primos == 0 else f'{max_primos} primos'}")
    print(f"  Saída: {diretorio_saida}/")
    print(f"  Parar: Ctrl+C")
    print(f"{'=' * 72}\n")
    
    try:
        while max_primos == 0 or contador < max_primos:
            contador += 1
            print(f"[{contador}] Minerando primo #{contador}...")
            primo, stats = minerar_primo_multicore(bits, workers)
            
            print(f"    Primo encontrado em {stats['tempo_s']:.3f}s")
            print(f"    Testados: {stats['testados']:,} | Barrados: {stats['barrados']:,}")
            
            print(f"    Rastreando cadeia reversa...")
            analise = analisar_primo_completo(primo, filtro)
            
            analise["timestamp"] = datetime.now().isoformat()
            analise["stats_mineracao"] = stats
            analise["sequencia"] = contador
            
            nome_arquivo = f"primo_{contador}_{primo.bit_length()}bits_{int(time.time())}.json"
            caminho = Path(diretorio_saida) / nome_arquivo
            with open(caminho, "w", encoding="utf-8") as f:
                json.dump(analise, f, indent=2, ensure_ascii=False)
            
            if historico:
                historico.salvar_primo_minerado(analise, stats)
            
            print(f"    Cadeia: profundidade {analise['profundidade_cadeia']} níveis")
            print(f"    Grupo genético: {analise['classificacao_topo']['genetico']}")
            print(f"    Família mod 4: {analise['classificacao_topo']['mod4']}")
            print(f"    Família mod 30: {analise['classificacao_topo']['mod30']}")
            print(f"    Salvo em: {caminho}")
            
            cadeia = analise["cadeia"]
            if len(cadeia) > 1:
                print(f"    Cadeia: {' → '.join(cadeia[-3:])} (... → topo)")
            else:
                print(f"    Primo isolado (sem ancestral primo via (p-1)/2)")
            
            print()
    
    except KeyboardInterrupt:
        print("\n[!] Mineração interrompida pelo usuário.")
    
    tempo_total = time.perf_counter() - inicio_global
    print(f"\n{'=' * 72}")
    print(f"  RESUMO FINAL")
    print(f"{'=' * 72}")
    print(f"  Primos minerados: {contador}")
    print(f"  Tempo total: {tempo_total:.1f}s")
    if contador > 0:
        print(f"  Média por primo: {tempo_total/contador:.3f}s")
    print(f"  Arquivos salvos em: {Path(diretorio_saida).resolve()}")
    print(f"  Histórico salvo em: {historico.db_path if historico else 'N/A'}")

# ==============================================================================
# 10. MENU INTERATIVO
# ==============================================================================
def menu_interativo():
    print("=" * 72)
    print("  SISTEMA HEURISTICO DE PRIMOS v6.5 - FULL STACK & RSA AUDIT")
    print("  Mineração + Auditoria RSA + Cadeias + Dashboard + API + SQLite")
    print("=" * 72)
    
    filtro = FiltroCompostosAltaDensidade(50_000)
    historico = HistoricoOperacoes()
    dashboard = DashboardEstatisticas(historico)
    
    while True:
        print("\nOpções:")
        print("  1. Minerar UM primo (multi-core)")
        print("  2. Minerar UM primo com rastreamento e classificação")
        print("  3. MINERAÇÃO CONTÍNUA (loop com exportação JSON + SQLite)")
        print("  4. Testar primalidade de um número")
        print("  5. Analisar primo existente (cadeia reversa + classificação)")
        print("  6. Auditar Par RSA (p, q) - NIST FIPS 186-5")
        print("  7. Dashboard de Estatísticas (gráficos)")
        print("  8. Histórico e Estatísticas (SQLite)")
        print("  9. Iniciar API REST (Flask)")
        print("  0. Sair")
        
        opcao = input("\nOpção > ").strip()
        
        if opcao == "0":
            print("Encerrando.")
            break
        elif opcao == "1":
            try:
                bits = int(input("Bits (ex: 1024, 2048, 4096): ").strip())
                if bits < 16:
                    print("Mínimo 16 bits.")
                    continue
                print(f"[*] Minerando primo de {bits} bits...")
                primo, stats = minerar_primo_multicore(bits)
                print(f"\n[+] Primo em {stats['tempo_s']:.3f}s ({stats['workers']} núcleos)")
                print(f"    Testados: {stats['testados']:,} | Barrados: {stats['barrados']:,}")
                s = str(primo)
                print(f"    Primo: {s[:60]}{'...' + s[-40:] if len(s) > 100 else ''} ({len(s)} dígitos)")
            except ValueError:
                print("Entrada inválida.")
        
        elif opcao == "2":
            try:
                bits = int(input("Bits (ex: 512, 1024, 2048): ").strip())
                if bits < 16:
                    print("Mínimo 16 bits.")
                    continue
                print(f"[*] Minerando primo de {bits} bits com rastreamento...")
                primo, stats = minerar_primo_multicore(bits)
                print(f"\n[+] Primo encontrado em {stats['tempo_s']:.3f}s")
                analise = analisar_primo_completo(primo, filtro)
                historico.salvar_primo_minerado(analise, stats)
                print(f"\n  Primo: {analise['primo']}")
                print(f"  Bits: {analise['bits']}")
                print(f"  Profundidade da cadeia: {analise['profundidade_cadeia']}")
                print(f"  Grupo genético: {analise['classificacao_topo']['genetico']}")
                print(f"  Família mod 4: {analise['classificacao_topo']['mod4']}")
                print(f"  Família mod 30: {analise['classificacao_topo']['mod30']}")
                print(f"\n  Cadeia completa (ancestral → topo):")
                for i, m in enumerate(analise["membros"]):
                    print(f"    Nível {i}: {m['valor']} ({m['bits']} bits, {m['grupo']})")
            except ValueError:
                print("Entrada inválida.")
        
        elif opcao == "3":
            try:
                bits = int(input("Bits por primo (ex: 512, 1024, 2048): ").strip())
                if bits < 16:
                    print("Mínimo 16 bits.")
                    continue
                meta_str = input("Quantos primos? (0 = ilimitado, Ctrl+C para parar): ").strip() or "0"
                max_primos = int(meta_str)
                diretorio = input("Diretório de saída (padrão: primos_minerados): ").strip() or "primos_minerados"
                mineracao_continua(bits, max_primos, diretorio, historico=historico)
            except ValueError:
                print("Entrada inválida.")
        
        elif opcao == "4":
            try:
                n = int(input("Número: ").strip())
                t0 = time.perf_counter()
                res = eh_primo_v6(n, filtro)
                dt = (time.perf_counter() - t0) * 1000
                historico.salvar_teste_primalidade(n, res, dt)
                print(f"Resultado: {'PRIMO PROVÁVEL' if res else 'COMPOSTO'} ({dt:.3f} ms)")
            except ValueError:
                print("Número inválido.")
        
        elif opcao == "5":
            try:
                p = int(input("Primo para analisar: ").strip())
                if not eh_primo_v6(p, filtro):
                    print("O número não é primo.")
                    continue
                analise = analisar_primo_completo(p, filtro)
                print(f"\n  Primo: {analise['primo']}")
                print(f"  Bits: {analise['bits']}")
                print(f"  Profundidade: {analise['profundidade_cadeia']}")
                print(f"  Grupo: {analise['classificacao_topo']['genetico']}")
                print(f"  Mod 4: {analise['classificacao_topo']['mod4']}")
                print(f"  Mod 30: {analise['classificacao_topo']['mod30']}")
                print(f"\n  Cadeia:")
                for i, m in enumerate(analise["membros"]):
                    print(f"    {i}: {m['valor']} ({m['grupo']}, {m['mod4']}, {m['mod30']})")
            except ValueError:
                print("Entrada inválida.")

        elif opcao == "6":
            try:
                p = int(input("Informe o primo p: ").strip())
                q = int(input("Informe o primo q: ").strip())
                relatorio = auditar_par_rsa(p, q, filtro)
                historico.salvar_auditoria_rsa(p, q, relatorio)
                print(f"\n  Status: {relatorio['status']}")
                print(f"  Módulo N: {relatorio['bits_modulo']} bits (p={relatorio['bits_p']} bits, q={relatorio['bits_q']} bits)")
                print(f"  Entropia: p={relatorio['entropia_p']} | q={relatorio['entropia_q']}")
                if relatorio['alertas']:
                    print("  Alertas encontrados:")
                    for a in relatorio['alertas']:
                        print(f"    - {a}")
                else:
                    print("  Nenhum alerta de segurança detectado.")
            except ValueError:
                print("Entrada inválida.")
        
        elif opcao == "7":
            print("\n[Dashboard de Estatísticas]")
            print("  1. Gerar gráfico de profundidades de cadeia")
            print("  2. Gerar gráfico de grupos genéticos")
            print("  3. Exportar relatório textual")
            sub_opcao = input("Escolha: ").strip()
            
            if sub_opcao == "1":
                dashboard.gerar_grafico_cadeias()
            elif sub_opcao == "2":
                dashboard.gerar_grafico_grupos()
            elif sub_opcao == "3":
                dashboard.exportar_relatorio()
        
        elif opcao == "8":
            print("\n[Histórico e Estatísticas]")
            print("  1. Ver últimos 10 primos minerados")
            print("  2. Ver estatísticas gerais")
            sub_opcao = input("Escolha: ").strip()
            
            if sub_opcao == "1":
                ultimos = historico.consultar_ultimos_primos(10)
                if not ultimos:
                    print("Nenhum primo minerado ainda.")
                else:
                    print("\nÚltimos 10 primos minerados:")
                    for row in ultimos:
                        print(f"  {row[0][:19]} | {row[1][:30]}... | {row[2]} bits | Prof: {row[3]} | {row[4]}")
            
            elif sub_opcao == "2":
                stats = historico.estatisticas_gerais()
                print("\nEstatísticas Gerais:")
                print(f"  Total de primos minerados: {stats['total_primos']}")
                print(f"  Total de testes de primalidade: {stats['total_testes']}")
                print(f"  Total de auditorias RSA: {stats['total_auditorias']} (Aprovadas: {stats['auditorias_aprovadas']})")
                print(f"\n  Distribuição de Grupos Genéticos:")
                for grupo, qtd in stats['distribuicao_grupos'].items():
                    print(f"    {grupo}: {qtd}")
                print(f"\n  Distribuição de Profundidades:")
                for prof, qtd in stats['distribuicao_profundidades'].items():
                    print(f"    Profundidade {prof}: {qtd}")
        
        elif opcao == "9":
            try:
                porta = int(input("Porta do servidor (padrão 5000): ").strip() or "5000")
                iniciar_api_server(porta)
            except ValueError:
                print("Porta inválida.")
        
        else:
            print("Opção inválida.")

if __name__ == "__main__":
    mp.freeze_support()
    parser = argparse.ArgumentParser(description="Sistema Heurístico de Primos v6.5")
    parser.add_argument("--continuo", type=int, help="Mineração contínua com N bits")
    parser.add_argument("--meta", type=int, default=0, help="Número de primos (0 = ilimitado)")
    parser.add_argument("--dir", type=str, default="primos_minerados", help="Diretório de saída")
    parser.add_argument("--api", action="store_true", help="Inicia servidor API REST")
    parser.add_argument("--porta", type=int, default=5000, help="Porta do servidor API")
    args = parser.parse_args()
    
    if args.api:
        iniciar_api_server(args.porta)
    elif args.continuo:
        historico = HistoricoOperacoes()
        mineracao_continua(args.continuo, args.meta, args.dir, historico=historico)
    else:
        menu_interativo()
