# sistema-heuristico-primos-v3.4
• Sistema Heurístico de Filtragem por Dígitos e Classificação Fractal de Números Primos (v3.4)
# Sistema Heurístico de Filtragem por Dígitos e Classificação Fractal de Números Primos (v3.4)

# Sistema Heurístico de Filtragem por Dígitos e Classificação Fractal de Números Primos (v3.4)

[![DOI](https://zenodo.org)](https://doi.org)
[![License: CC BY 4.0](https://shields.io)](https://creativecommons.org)
[![Python 3.8+](https://shields.io)](https://python.org)
[![Version](https://shields.io)](https://github.com)


doi: "10.5281/zenodo.25017774"
date-released: 2026-12-09


Especificação algorítmica e implementação de referência em **Python 3** (zero dependências externas) de uma arquitetura híbrida em **4 estágios** voltada à filtragem determinística baseada em operações de dígitos, extração recursiva de super-primos e certificação probabilística de primalidade.

---

## 🏗️ Arquitetura do Pipeline (4 Estágios)

O sistema processa candidatos de forma sequencial e adaptativa de acordo com a ordem de grandeza do número:

1. **Estágio 1 — Peneira de Dígitos (Roda de Base 30.030):**
   Aplicação progressiva das leis estruturais de dígitos para descarte rápido de compostos múltiplos de `2, 3, 5, 7, 11 e 13`:
   * **Lei 0:** Paridade (Muro Básico — descarte de pares $> 2$).
   * **Lei 1:** Terminação Decimal (Escada de Camadas — descarte de múltiplos de $5 > 5$).
   * **Lei 2:** Soma dos Dígitos (Casamento — descarte de múltiplos de $3 > 3$).
   * **Lei S1:** Repetição Uniforme (repdigits $> 11$).
   * **Leis 10, 11 e 12:** Filtros estruturais de dígitos para múltiplos de `7`, `11` e `13`.
2. **Estágio 2 — Extrator Positivo via Lei 4 Sincronizada ($P_{k+1}$):**
   Isolamento de super-primos recursivos sincronizados por faixa decimal $[10^k, 10^{k+1})$.
3. **Estágio 3 — Classificadores Especiais (Leis 6 e 7):**
   Etiquetagem exata de **Primos de Mersenne** ($2^p - 1$), **Primos de Fermat** ($2^{2^n} + 1$) e **Primos Seguros / Sophie Germain** ($p = 2k + 1$).
4. **Estágio 4 — Certificação Probabilística (Miller-Rabin):**
   Aplicação de **40 rodadas** do teste de Miller-Rabin (`random.seed(42)`) aos candidatos sobreviventes com magnitude $n \ge 100.000$, garantindo probabilidade de erro inferior a $4^{-40} \approx 8{,}3 \times 10^{-25}$.

---

## 📊 Resultados Empíricos (Intervalo $[2, 10.000.000]$)

| Métrica | Resultado Auditado |
| :--- | :--- |
| **Preservação de Primos Reais** | `664.579 / 664.579` (**0% de perda**) |
| **Compostos Eliminados no Estágio 1** | `7.979.485 / 9.335.420` (**85,48%** de redução de ruído) |
| **Super-Primos Extraídos (Lei 4)** | `15` super-primos ($k = 0$ a $k = 3$) |
| **Subconjuntos Especiais (Leis 6 e 7)** | `7` Mersenne · `5` Fermat · `30.657` Primos Seguros |

---

## 🚀 Como Executar

Não há necessidade de instalar bibliotecas externas. Basta ter o **Python 3** instalado:

```bash
python3 sistema_heuristico_primos-v3.4.py
```

---

## 📚 Como Citar

Se utilizar este algoritmo ou código em pesquisas ou benchmarks, cite:

> SARNIK, Leandro Israel. **Sistema Heurístico de Filtragem por Dígitos e Classificação Fractal de Números Primos (v3.4)**. Campo Largo, PR: Nota Técnica Independente, 09 dez. 2026. Licença CC BY 4.0.

---

## 📄 Licença

Este projeto está licenciado sob a **Creative Commons Attribution 4.0 International (CC BY 4.0)**. Consulte o arquivo `LICENSE` para mais detalhes.
