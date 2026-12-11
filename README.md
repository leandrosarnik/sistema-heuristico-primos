# Sistema Heurístico de Primos — v6.5 (Full Stack & RSA Audit Edition)

**Autor:** Leandro Israel Sarnik  
**Versão:** 6.5 (Versão Final Consolidada)  
**Data:** Dezembro de 2026  

---

## Visão Geral

O **Sistema Heurístico de Primos v6.5** é uma suíte matemática e computacional em Python projetada para mineração multi-core de números primos de alta precisão (1024 a 8192+ bits), validação determinística/probabilística, auditoria criptográfica RSA (NIST FIPS 186-5), rastreamento genealógico de cadeias de Cunningham, persistência de dados em banco SQLite, visualização gráfica e integração via API REST.

### Novidades da Versão 6.5 (Full Stack & RSA Audit Edition)
* **Auditoria Criptográfica RSA (NIST FIPS 186-5):** Validação completa de pares $(p, q)$ via menu (opção 6) e API (`POST /api/auditar_rsa`), verificando primalidade, tamanho mínimo de 2048 bits, balanceamento entre fatores, distância de Fermat/Bhaskara ($|p-q|$), $\gcd(p-1, q-1)$ e entropia binária.
* **Histórico Persistente (SQLite):** Armazenamento automático de primos minerados, testes de primalidade e auditorias RSA no arquivo `historico_primos.db`.
* **Rastreamento Reverso de Cadeias de Cunningham:** Mapeamento da linhagem ancestral via transformação reversa $(p - 1)/2$ com suporte a inteiros de qualquer tamanho.
* **Classificação Modular:** Categorização automática em Grupos Genéticos ($mod 3$), Famílias $mod 4$ ($4k+1$ vs $4k+3$) e Classes $mod 30$.
* **Dashboard Analítico:** Geração de gráficos de barras (profundidade de cadeias) e setores (distribuição de grupos genéticos) via `matplotlib`, além de exportação de relatório textual.
* **API REST Integrada (Flask):** 6 endpoints HTTP para mineração remota, teste de primalidade, análise estrutural, auditoria RSA e consulta de estatísticas.
* **Mineração Contínua:** Operação em lote com exportação individual em `.json` e registro simultâneo no banco SQLite.

---

## Arquitetura Matemática do Pipeline

1. **Roda Primorial $P_6\# = 30030$:** Descarta $81,82\%$ dos candidatos em $O(1)$ utilizando `frozenset` com os $5.760$ resíduos coprimos a $30030$.
2. **MDC em Bloco (Product Tree GCD):** Verifica divisibilidade simultânea pelos $5.127$ primos ímpares até $50.000$ em uma única operação nativa (`math.gcd`), elevando a rejeição pré-exponenciação para **~97,6%**.
3. **Barreira Quadrática (Lei 16):** Elimina quadrados perfeitos ímpares ($n \equiv 1 \pmod 8$) antes de testes modulares pesados.
4. **Baillie-PSW (Fermat Base 2 + Lucas-Selfridge):** Teste composto de primalidade sem contraexemplos conhecidos na literatura matemática.

---

## Instalação e Dependências

O núcleo matemático funciona apenas com a biblioteca padrão do Python 3.8+. Para habilitar os gráficos, a API REST e a compilação em `.exe`, instale as dependências listadas em `requirements.txt`:

```bash
pip install -r requirements.txt
```

No Windows, você também pode usar o gerenciador automático **`gerenciar_v6.5.bat`**.

---

## Modos de Uso

### 1. Menu Interativo
```bash
python sistema_heuristico_primos-v6.5.py
```

### 2. Linha de Comando (CLI)
```bash
# Mineração contínua de 10 primos de 1024 bits
python sistema_heuristico_primos-v6.5.py --continuo 1024 --meta 10

# Iniciar servidor API REST na porta 8080
python sistema_heuristico_primos-v6.5.py --api --porta 8080
```

### 3. Endpoints da API REST

| Método | Endpoint | Payload / Descrição |
| :--- | :--- | :--- |
| `POST` | `/api/minerar` | `{"bits": 1024}` — Minera um primo, analisa a cadeia e salva no SQLite. |
| `POST` | `/api/testar_primalidade` | `{"numero": 104729}` — Executa o pipeline v6 e registra o tempo em ms. |
| `POST` | `/api/analisar_primo` | `{"numero": 104729}` — Retorna cadeia de Cunningham e classes modulares. |
| `POST` | `/api/auditar_rsa` | `{"p": "...", "q": "..."}` — Audita par RSA (NIST FIPS 186-5) e salva no SQLite. |
| `GET` | `/api/estatisticas` | Retorna contadores totais, auditorias aprovadas e distribuições do SQLite. |
| `GET` | `/api/health` | Verifica status e versão da API (`{"status": "ok", "versao": "6.5"}`). |

#### Exemplos com `curl`
```bash
curl -X POST http://localhost:5000/api/minerar -H "Content-Type: application/json" -d '{"bits": 1024}'
curl -X POST http://localhost:5000/api/auditar_rsa -H "Content-Type: application/json" -d '{"p": 104729, "q": 104743}'
curl http://localhost:5000/api/estatisticas
```

---

## Estrutura de Arquivos do Pacote
* `sistema_heuristico_primos-v6.5.py`: Código-fonte principal completo.
* `gerenciar_v6.5.bat`: Instalador, executor e compilador PyInstaller para Windows.
* `requirements.txt`: Dependências opcionais do projeto.
* `CITATION.cff`: Metadados de citação acadêmica (GitHub / Zenodo).
* `Sistema_Heuristico_Primos_v6.5_Documentacao.pdf`: Nota técnica e manual consolidado.

---

## Escopo e Limites Criptográficos
A arquitetura otimiza a geração de primos grandes (1024 a 8192+ bits), a auditoria preventiva de parâmetros RSA e a análise estrutural de cadeias de Cunningham. A alta eficiência na geração de primos não implica quebra de semiprimos RSA modernos com fatores aleatórios e balanceados.
