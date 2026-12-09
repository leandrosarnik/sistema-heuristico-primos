# Sistema Heurístico de Filtragem por Dígitos e Classificação Fractal de Números Primos (v3.8)
### *Heuristic System for Digit Filtering and Fractal Classification of Prime Numbers*

[![Version](https://shields.io)](https://github.com)
[![License: CC BY 4.0](https://shields.io)](https://creativecommons.org)
[![Python 3](https://shields.io)](https://python.org)

> **Autor / Author:** Leandro Israel Sarnik  
> **Local / Location:** Campo Largo, Paraná, Brasil  
> **Licença / License:** Creative Commons Attribution 4.0 International (CC BY 4.0)  
> **SHA-256 (`sistema_heuristico_primos-v3.8.py`):** `5c6fcebc50d7db8def6fc63fc18d6951ef5778089c7e6b4cb84bd081d9b9b4ec`

---

## 📌 Visão Geral (Português)

A **versão 3.8** consolida uma arquitetura híbrida multi-escala para filtragem e classificação de números primos, combinando:
* **Peneira Primorial Avançada (Roda 510.510):** Filtros aritméticos baseados na manipulação de dígitos (Leis 0 a 15) que descartam múltiplos até o primo `23`, repdigits e simetrias pares.
* **Malha de Quadrados (Lei 16):** Eliminação instantânea de quadrados perfeitos via `math.isqrt` em C antes da certificação probabilística.
* **Seletor Criptográfico Adaptativo ($\ge 2^{64}$):** Otimização de desempenho que desativa o *Trial Division* global para números menores que $2^{64}$ (evitando sobrecarga de laços no interpretador Python) e o ativa exclusivamente para chaves criptográficas (ex.: 256 bits).
* **Módulo Geométrico-Combinatório & Escala do Infinito (Leis 17 e 18):** Expansão matricial $3 \times 3$ (triângulo retângulo inferior + combinações $C(6,3)$) e filtros geradores de compostos para indexação recursiva profunda $p(p(p(\dots)))$.

### 📊 Resultados Empíricos (Benchmark v3.8)
* **Remoção de Compostos (Estágio 1):** `90,14%` (`83.637 / 92.784` compostos barrados antes do Miller-Rabin) com **0% de perda de primos reais**.
* **Ganho de Performance (Lote de 100.000 números na faixa de $10^6$):** `~1,25s` (ganho de **~34,7%** em relação à versão com Trial Division global).
* **Escala Criptográfica (5.000 candidatos de 256 bits):** `27 / 27` primos certificados em `~0,24s`.

---

## ⚙️ Arquitetura em 4 Estágios

1. **Estágio 1 — Peneira de Dígitos & Malhas (Roda 510.510 + Leis 0 a 16):** Filtragem determinística de alta velocidade.
2. **Estágio 2 — Trial Division Condicional ($\ge 2^{64}$):** Varredura de primos de `29` a `7993` ativada apenas para magnitude criptográfica.
3. **Estágio 3 — Certificação Probabilística (Miller-Rabin 40x):** Certificação com margem de erro $< 4^{-40} \approx 8,3 \times 10^{-25}$.
4. **Estágio 4 — Classificadores Especiais:** Etiquetagem automática de **Primos de Mersenne** ($2^p - 1$), **Primos de Fermat** ($2^{2^n} + 1$) e **Primos Seguros / Sophie Germain** ($2k + 1$).

---

## 🚀 Como Executar

O código utiliza **100% a Biblioteca Padrão do Python 3** (sem dependências externas):

```bash
git clone https://github.com
cd sistema-heuristico-primos-v3.4
python3 sistema_heuristico_primos-v3.8.py
```

---

## 🌐 English Summary

**Version 3.8** introduces an adaptive multi-scale architecture for prime number filtering and fractal classification:
* **Primorial Wheel Sieve (510,510):** Digit-manipulation rules (Laws 0–15) filtering multiples up to prime `23`, repdigits, and even-length palindromes.
* **Square Mesh (Law 16):** Instant removal of perfect squares using `math.isqrt`.
* **Adaptive Cryptographic Selector ($\ge 2^{64}$):** Bypasses Python-level trial division for numbers below $2^{64}$, yielding a **~34.7% speed improvement** (`~1.25s` per 100k integers around $10^6$) while preserving cryptographic-grade filtering for 256-bit integers.
* **Geometric-Combinatorial Module & Infinity Scale (Laws 17–18):** $3 \times 3$ lower-triangle $C(6,3)$ sum generation and recursive prime-index composite filters.

---

## 📚 Como Citar / How to Cite (ABNT)

> SARNIK, Leandro Israel. *Sistema Heurístico de Filtragem por Dígitos e Classificação Fractal de Números Primos: Arquitetura Adaptativa Multi-Escala com Malha Geométrica e Escala do Infinito*. Campo Largo, PR: Nota Técnica Independente, v3.8, 09 dez. 2026. Licença CC BY 4.0.
