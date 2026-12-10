# Sistema Heurístico de Filtragem por Dígitos e Classificação Fractal de Números Primos (v4.9)
### *Heuristic System for Digit Filtering and Fractal Classification of Prime Numbers*

> **Autor / Author:** Leandro Israel Sarnik (CPF: 074.260.949-95)  
> **Local / Location:** Campo Largo, Paraná, Brasil  
> **Versão / Version:** v4.9 (consolidando o histórico desde a v3.4, v3.8 e v3.9)  
> **Licença / License:** Creative Commons Attribution 4.0 International (CC BY 4.0)  
> **SHA-256 (`sistema_heuristico_primos-v4.9.py`):** `975f1379f88c9e3416f44c5c18a1e7dd15b069b2633e0a13e5908d62b70785f6`

[![Version](https://shields.io)](https://github.com)
[![License: CC BY 4.0](https://shields.io)](https://creativecommons.org)
[![Python 3](https://shields.io)](https://python.org)
---

## Visão Geral

Arquitetura híbrida e adaptativa multi-escala em **Python 3 puro** (100% biblioteca padrão, sem dependências externas) para filtragem de candidatos a primos, classificação fractal e de subconjuntos especiais, fatoração recursiva híbrida (**Lei 16 + Bhaskara + ECM + Pollard-Brent**), mineração de cadeias primitivas e exposição via **API REST** com painel web embarcado.

---

## Histórico de Evolução das Versões

Este repositório reúne a linha evolutiva do projeto, preservando os marcos anteriores junto à versão vigente **v4.9**:

### v3.4 — Base Consolidada em 4 Estágios (Roda 30.030 + Lei 4 + Classificadores + Miller-Rabin)
- **Estágio 1 — Peneira de Dígitos (Roda de Base 30.030):** Pipeline dinâmico por magnitude aplicando as **Leis 0, 1, 2, S1, 10, 11 e 12** (paridade, terminação decimal em `{1, 3, 7, 9}`, soma de dígitos não múltipla de 3, *repdigits* e filtros de divisibilidade por 7, 11 e 13), alcançando na auditoria em `[2, 10.000.000]` **85,48%** de eliminação de compostos (**7.979.485 de 9.335.420**) com **0% de perda** dos **664.579** primos reais.
- **Estágio 2 — Extrator Positivo de Super-Primos (Lei 4 Sincronizada $P_{k+1}$):** Isola super-primos recursivos por ordem decimal $[10^k, 10^{k+1})$, extraindo **15 super-primos** até $10^7$ nas camadas $P_1$, $P_p$, $P_{pp}$ e $P_{ppp}$.
- **Estágio 3 — Classificadores Especiais (Leis 6 e 7):** Identifica primos de **Mersenne** ($2^p - 1$), primos de **Fermat** ($2^{2^n} + 1$) e **Primos Seguros / Sophie Germain** ($p = 2k + 1$).
- **Estágio 4 — Certificação Probabilística (Miller-Rabin):** 40 rodadas com semente fixa (`random.seed(42)`), reduzindo a probabilidade de erro para $< 4^{-40} \approx 8,3 \times 10^{-25}$.

### v3.8 — Malha Geométrica, Seletor Criptográfico ($\ge 2^{64}$) e Expansão da Peneira
- Evoluiu a malha de filtragem e o seletor adaptativo (`>= 2^64`) para evitar *trial division* desnecessária em faixas menores e preparar o pipeline para inteiros de maior magnitude.

### v3.9 — Inversão Quadrática com Bhaskara + Lei 16
- Introduziu o **Módulo 5** modelando semiprimos $N = x_1 \cdot x_2$ na equação quadrática $x^2 - Sx + N = 0$ com filtro de resíduos modulares (**Lei 16**) e congruência de $S \pmod 4$ (reduzindo o espaço de busca de candidatos $S$ com passo 4) para extrair raízes primas $(x_1, x_2)$ validadas pelo pipeline de primalidade.

### v4.9 — ECM em Python Puro + Fatoração Recursiva Híbrida + API REST
- Incorpora o **ECM (*Elliptic Curve Method*, Lenstra 1985)** como **Estágio 3C** do fatorador recursivo híbrido, posicionado entre a busca quadrática/Bhaskara e o *fallback* **Pollard-Brent**.
- Implementação 100% em Python puro (biblioteca padrão) usando **curvas de Montgomery** $By^2 \equiv x^3 + Ax^2 + x \pmod N$ em **coordenadas projetivas `(X:Z)`**, **Montgomery Ladder**, **Stage 1 + Stage 2** com acúmulo de `math.gcd` a cada 100 passos, limites adaptativos (`B1`, `B2` e número de curvas) para faixas de 64, 72, 80 e 96 bits e detecção precoce de fatores via `math.gcd`.

---

## Arquitetura Operacional em 7 Módulos (v4.9)

- **Módulos 1 a 4 — Núcleo de Primalidade e Classificação:** Peneira rápida (`estagio_1_peneira_fast`) com malha quadrática da Lei 16, *trial division* condicional (`>= 2^64`), certificação via Miller-Rabin (40 rodadas) e classificadores especiais (*Mersenne*, *Fermat* e *Primo Seguro*).
- **Módulo 5 — Fatorador Recursivo Híbrido (`FatoradorRecursivoV49`):** Decomposição com pilha de execução e certificação de cada sub-ramo em quatro estágios:
  - **Estágio 3A:** Quadrados perfeitos via `math.isqrt` / malha quadrática.
  - **Estágio 3B:** Busca quadrática estilo Bhaskara com filtros de resíduos modulares (`mod 64` e `mod 60`).
  - **Estágio 3C:** **ECM (Elliptic Curve Method)** para fatores médios.
  - **Estágio 3D:** **Pollard-Brent** com acúmulo em lote (`m = 128`).
- **Módulo 6 — Mineração de Cadeias Primitivas:** Funções `buscar_cadeia_cunningham`, `buscar_bi_twin_chain` e `procurar_bi_twin_chain`.
- **Módulo 7 — Parser AST Seguro, Painel Web e API REST:** Avaliador seguro de expressões inteiras (`avaliar_expressao_inteira`) bloqueando chamadas arbitrárias, atributos e *floats*, painel web HTML embarcado e servidor `ThreadingHTTPServer`.

---

## Benchmarks e Resultados de Referência

### Fatoração de Semiprimos e Decomposição (v4.9 vs. v4.6)

| Cenário | Pollard-Brent (v4.6) | ECM (v4.9) | Ganho / Observação |
| :--- | :---: | :---: | :--- |
| 88 bits (44+44 bits) | 1.81s | 0.32s | **5.7×** |
| 92 bits (46+46 bits) | 1.67s | 0.38s | **4.4×** |
| 96 bits (48+48 bits) | 1.66s | 0.45s | **3.7×** |
| 256 bits (fatores próximos) | 0.0035s | 0.0035s | Bhaskara (empate) |

- **Integridade na faixa `[1.000.000..1.100.000)`:** **7.216 / 7.216 primos** (~1.24s).

### Exemplos Clássicos do Módulo 5 (Bhaskara + Lei 16 — v3.9+)

| Semiprimo Alvo ($N$) | $N \bmod 16$ | Soma $S = x_1 + x_2$ | Raízes Primas $(x_1, x_2)$ |
| :--- | :---: | :---: | :---: |
| `221` | `13` | `30` | `13`, `17` |
| `323` | `3` | `36` | `17`, `19` |
| `10.403` | `3` | `204` | `101`, `103` |
| `100.160.063` | `15` | `20.016` | `10.007`, `10.009` |
| `1.000.036.000.099` | `3` | `2.000.036` | `1.000.003`, `1.000.033` |

---

## Como Executar

O código utiliza **100% a Biblioteca Padrão do Python 3** (sem dependências externas).

### Clonar o repositório

```bash
git clone https://github.com/leandrosarnik/sistema-heuristico-primos-v3.4.git
cd sistema-heuristico-primos-v3.4
```

### Executar auditoria e benchmark (v4.9)

```bash
python3 sistema_heuristico_primos-v4.9.py --auditoria
```

### Iniciar servidor API REST e Painel Web (v4.9)

```bash
python3 sistema_heuristico_primos-v4.9.py --host 127.0.0.1 --port 8000
```

Acesse `http://127.0.0.1:8000/` no navegador. Endpoints principais:
- `GET /health`
- `GET /fatorar?n=...` e `POST /fatorar` (`{"n": "1000000007 * 1000000009"}`)
- `POST /lote` (`{"numeros": ["2147483647", "1018081"]}`)
- `GET /cunningham?start=2&comp=5&tipo=1` e `POST /cunningham`
- `GET /bitwin?comp=3&nmax=100000` e `POST /bitwin`

---

## 🌐 English Summary

**Version 4.9** consolidates the multi-stage prime filtering, fractal classification, and hybrid factorization architecture built across versions **v3.4**, **v3.8**, and **v3.9**, adding pure-Python **ECM (*Elliptic Curve Method*, Lenstra 1985)** as Stage 3C:
- **Montgomery Curves in Projective Coordinates `(X:Z)`:** Pure Python standard library implementation with a Montgomery Ladder, Stage 1 + Stage 2 with batched `math.gcd`, bit-range adaptive limits (`B1`, `B2`, curve counts), and early factor detection.
- **Hybrid Recursive Factorization:** Combines perfect-square checks, Bhaskara + modular residue filters (`mod 64` / `mod 60`), ECM, and Pollard-Brent fallback.
- **Primitive Chains, Safe AST Parser & REST API:** Includes Cunningham and Bi-Twin chain searchers, safe integer AST evaluation, an embedded web UI, and a `ThreadingHTTPServer` REST API.

---

## 📚 Como Citar / How to Cite (ABNT & BibTeX)

> SARNIK, Leandro Israel. *Sistema Heurístico de Filtragem por Dígitos e Classificação Fractal de Números Primos: Arquitetura Adaptativa Multi-Escala com ECM, API REST e Fatoração Recursiva*. Campo Largo, PR: Nota Técnica Independente, v4.9, 2026. Licença CC BY 4.0.

```bibtex
@misc{sarnik2026v49,
  author       = {Sarnik, Leandro Israel},
  title        = {Sistema Heur{\'i}stico de Filtragem por D{\'i}gitos e Classifica{\c{c}}{\~a}o Fractal de N{\'u}meros Primos: Arquitetura Adaptativa Multi-Escala com ECM, API REST e Fatora{\c{c}}{\~a}o Recursiva (v4.9)},
  year         = {2026},
  note         = {Nota T{\'e}cnica Independente, v4.9. Licen{\c{c}}a CC BY 4.0}
}
```
