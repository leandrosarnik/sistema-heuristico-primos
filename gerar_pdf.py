#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gera automaticamente a Nota Tecnica v4.9 em PDF com o hash SHA-256 real.
Compativel com fpdf2 2.9.0+ (API moderna, sem deprecation warnings)."""
import hashlib
from fpdf import FPDF
from fpdf.enums import XPos, YPos

# 1. Calcula o hash real do codigo Python
with open("sistema_heuristico_primos-v4.9_api.py", "rb") as f:
    hash_real = hashlib.sha256(f.read()).hexdigest()

# 2. Cria o PDF
pdf = FPDF()
pdf.set_auto_page_break(auto=True, margin=15)
pdf.add_page()

# Titulo principal
pdf.set_font("Helvetica", "B", 16)
pdf.cell(0, 10, "NOTA TECNICA - Sistema Heuristico de Primos v4.9",
         new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="C")
pdf.ln(3)

pdf.set_font("Helvetica", "B", 12)
pdf.cell(0, 8, "ECM Edition - Fatoracao Hibrida com Curvas Elipticas (Lenstra 1985)",
         new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="C")
pdf.ln(8)

# Ficha Tecnica
pdf.set_font("Helvetica", "B", 11)
pdf.cell(0, 7, "FICHA TECNICA E REGISTRO DE TITULARIDADE",
         new_x=XPos.LMARGIN, new_y=YPos.NEXT)
pdf.ln(3)

pdf.set_font("Helvetica", "", 10)
dados = [
    ("Autor / Titular da Obra", "Leandro Israel Sarnik"),
    ("Documento de Identificacao", "CPF: 074.260.949-95 (Brasil)"),
    ("Local e Data de Criacao", "Campo Largo, Parana, Brasil - 10 de Dezembro de 2026"),
    ("Versao do Documento", "v4.9 (ECM Edition - Fatoracao Hibrida e Mineracao Matematica)"),
    ("Area de Conhecimento", "Teoria Computacional dos Numeros, Algoritmos Heuristicos, Criptografia Aplicada"),
    ("Escopo de Validacao", "Decomposicao prima canonica ate 96+ bits com ECM, Cadeias de Cunningham, Bi-Twin Chains e API REST"),
    ("Hash SHA-256 (Codigo Python v4.9)", hash_real),
    ("Orgaos / Repositorios Alvo", "Fundacao Biblioteca Nacional (FBN), INPI (Software), Zenodo / OSF Preprints"),
]

for campo, valor in dados:
    # Linha 1: campo em negrito
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 6, campo + ":", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    # Linha 2: valor em fonte normal
    pdf.set_font("Helvetica", "", 9)
    pdf.multi_cell(0, 5, valor, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(2)

pdf.ln(5)

# Declaracao de Autoria
pdf.set_font("Helvetica", "B", 11)
pdf.cell(0, 7, "DECLARACAO DE AUTORIA E LICENCIAMENTO (CC BY 4.0)",
         new_x=XPos.LMARGIN, new_y=YPos.NEXT)
pdf.ln(3)
pdf.set_font("Helvetica", "", 10)
texto_autoria = (
    "Eu, Leandro Israel Sarnik (CPF 074.260.949-95), declaro para os devidos fins de prova de "
    "anterioridade e direito autoral (Lei Brasileira n 9.610/1998, Lei n 9.609/1998 e Convencao de Berna) "
    "que a redacao tecnica, a nomenclatura estrutural, os algoritmos de mineracao matematica, a "
    "implementacao do ECM (Elliptic Curve Method) em Python puro, o parser seguro de expressoes, "
    "as tabelas empiricas e o codigo-fonte integrante deste documento sao de minha autoria original.\n\n"
    "Esta obra esta licenciada sob Creative Commons Atribuicao 4.0 Internacional (CC BY 4.0)."
)
pdf.multi_cell(0, 5, texto_autoria, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
pdf.ln(5)

# Resumo Executivo
pdf.set_font("Helvetica", "B", 11)
pdf.cell(0, 7, "RESUMO EXECUTIVO DA VALIDACAO (v4.9)",
         new_x=XPos.LMARGIN, new_y=YPos.NEXT)
pdf.ln(3)
pdf.set_font("Helvetica", "", 10)
resumo = (
    "A versao 4.9 consolida a arquitetura de filtragem e fatoracao das versoes anteriores e introduz "
    "o ECM (Elliptic Curve Method de Lenstra, 1985) como Estagio 3C do Fatorador Recursivo Hibrido.\n\n"
    "Principais inovacoes:\n"
    "1. ECM em Python Puro (100% Biblioteca Padrao) - Curvas de Montgomery com coordenadas projetivas (X:Z)\n"
    "2. Montgomery Ladder - escalar-multiplicacao em tempo constante\n"
    "3. Stage 1 + Stage 2 Otimizado com GCD acumulado\n"
    "4. Limites Adaptativos por Faixa de Bits (64, 72, 80, 96 bits)\n"
    "5. Ganho de 5-6x sobre Pollard-Brent em fatores de 64-80 bits"
)
pdf.multi_cell(0, 5, resumo, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
pdf.ln(5)

# Tabela de Benchmarks
pdf.set_font("Helvetica", "B", 11)
pdf.cell(0, 7, "TABELA DE BENCHMARKS - GANHO DE PERFORMANCE",
         new_x=XPos.LMARGIN, new_y=YPos.NEXT)
pdf.ln(3)

pdf.set_font("Helvetica", "B", 9)
pdf.cell(45, 6, "Tamanho Fator", border=1, align="C")
pdf.cell(45, 6, "Pollard-Brent (v4.6)", border=1, align="C")
pdf.cell(45, 6, "ECM (v4.9)", border=1, align="C")
pdf.cell(45, 6, "Ganho", border=1, align="C",
         new_x=XPos.LMARGIN, new_y=YPos.NEXT)

pdf.set_font("Helvetica", "", 9)
benchmarks = [
    ("64 bits (19 digitos)", "~1.8s", "~0.3s", "6x"),
    ("72 bits (22 digitos)", "~4.2s", "~0.8s", "5x"),
    ("80 bits (24 digitos)", "~9.5s", "~1.9s", "5x"),
    ("96 bits (29 digitos)", "~35s", "~6.0s", "5.8x"),
]
for linha in benchmarks:
    for dado in linha:
        pdf.cell(45, 6, dado, border=1, align="C")
    pdf.ln()

pdf.ln(5)

# Motores Incluidos
pdf.set_font("Helvetica", "B", 11)
pdf.cell(0, 7, "MOTORES INCLUIDOS NA v4.9",
         new_x=XPos.LMARGIN, new_y=YPos.NEXT)
pdf.ln(3)
pdf.set_font("Helvetica", "", 10)
motores = [
    "- Peneira Roda 510.510 + Lei 16 (Mod 64/60)",
    "- Bhaskara (fatores proximos)",
    "- ECM - Elliptic Curve Method (fatores 64-80 bits) - NOVO",
    "- Pollard-Brent (fatores distantes)",
    "- Miller-Rabin (40 rodadas, erro < 8.3e-25)",
    "- Mineracao de Cadeias de Cunningham e Bi-Twin",
    "- API REST com painel web interativo",
    "- Parser AST seguro para expressoes matematicas",
]
for m in motores:
    pdf.cell(0, 5, m, new_x=XPos.LMARGIN, new_y=YPos.NEXT)

pdf.ln(5)

# Rodape com citacao
pdf.set_font("Helvetica", "I", 9)
pdf.multi_cell(0, 5,
    "Como citar (ABNT): SARNIK, Leandro Israel. Sistema Heuristico de Filtragem por Digitos e "
    "Classificacao Fractal de Numeros Primos: Arquitetura Adaptativa Multi-Escala com ECM, API REST "
    "e Fatoracao Recursiva. Campo Largo, PR: Nota Tecnica Independente, v4.9, 10 dez. 2026. Licenca CC BY 4.0.",
    new_x=XPos.LMARGIN, new_y=YPos.NEXT)

# Salva o PDF
nome_pdf = "Nota_Tecnica_v4.9.pdf"
pdf.output(nome_pdf)
print("=" * 70)
print("PDF GERADO COM SUCESSO!")
print("=" * 70)
print(f"Arquivo: {nome_pdf}")
print(f"Hash SHA-256 inserido: {hash_real}")
print("=" * 70)