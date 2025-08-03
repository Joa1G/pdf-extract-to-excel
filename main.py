# Nº Prontuário, Sexo, Idade, Natural De, Estado Civil, Escolaridade, Ocorrência da Palavra Covid.
import os
import PyPDF2
import pandas as pd
import re

def extrair_texto_do_pdf(caminho_pdf):
    """Extrai todo o texto de um arquivo PDF, garantindo quebras de linha."""
    try:
        with open(caminho_pdf, 'rb') as arquivo:
            leitor = PyPDF2.PdfReader(arquivo)
            texto_completo = ""
            for pagina in leitor.pages:
                texto = pagina.extract_text()
                if texto:
                    texto_completo += texto + "\n"
            return texto_completo
    except Exception as e:
        print(f"Erro ao ler o arquivo {caminho_pdf}: {e}")
        return ""

def buscar_dados(texto, padrao):
    """Busca um valor no texto usando um padrão regex."""
    match = re.search(padrao, texto, re.IGNORECASE | re.DOTALL)
    if match:
        # Pega o primeiro grupo capturado, que é o valor desejado
        return match.group(1).strip()
    return ""

def processar_pdfs_na_pasta(caminho_da_pasta):
    """
    Processa todos os PDFs em uma pasta, extrai os dados e retorna um DataFrame.
    """
    dados_extraidos = []
    arquivos_pdf = [f for f in os.listdir(caminho_da_pasta) if f.lower().endswith('.pdf')]

    print(f"Encontrados {len(arquivos_pdf)} arquivos PDF para processar...")
    
    # lista de todas as palavras/rótulos que podem DELIMITAR o fim de um campo.
    # Esta é a parte mais importante da nova lógica.
    STOP_WORDS = [
        "Idade:", "Natural de:", "Estado Civil:", "Escolaridade:",
        "Ocupação:", "Raça:", "Contatos", "Prontuário Antigo:", "CPF:", 
        "Tipo de Doc.:", "Documento:", "Órgão Emissor:", "Cartão SUS:",
        "Nome da Mãe:", "Nome do Pai:"
    ]
    
    # criação do padrão "lookahead". Ele diz ao Regex para parar ANTES de qualquer uma dessas palavras.
    # A expressão final se parece com: (?=Idade:|Natural de:|...)
    lookahead_stop_pattern = r"(?=\s*(?:{}))".format("|".join(re.escape(word) for word in STOP_WORDS) + r"|\n")

    for nome_arquivo in arquivos_pdf:
        caminho_completo = os.path.join(caminho_da_pasta, nome_arquivo)
        print(f"Processando: {nome_arquivo}")

        texto = extrair_texto_do_pdf(caminho_completo)
        if not texto:
            continue

        # 3. Definição dos padrões de busca, agora usando o "lookahead" para precisão.
        # A expressão (.*?) captura o texto de forma "não gulosa".
        padroes = {
            "Nº Prontuário": r"Prontuário:\s*(\d+)",
            "Data de Nascimento": r"Data de Nasc\.:\s*(\d{2}/\d{2}/\d{4})",
            "Sexo": r"Sexo:\s*(.*?)" + lookahead_stop_pattern,
            "Idade": r"Idade:\s*(.*?)" + lookahead_stop_pattern,
            "Natural De": r"Natural de:\s*(.*?)" + lookahead_stop_pattern,
            "Estado Civil": r"Estado Civil:\s*(.*?)" + lookahead_stop_pattern,
            "Escolaridade": r"Escolaridade:\s*(.*?)" + lookahead_stop_pattern
        }

        # --- Extração dos dados ---
        info = {campo: buscar_dados(texto, regex) for campo, regex in padroes.items()}

        # Contagem da palavra "Covid"
        contagem_covid = texto.lower().count('covid')
        info['Ocorrência da Palavra Covid'] = contagem_covid

        dados_extraidos.append(info)

    return pd.DataFrame(dados_extraidos)

if __name__ == "__main__":
    # O script vai procurar os PDFs na mesma pasta onde ele está localizado.
    pasta_dos_pdfs = "./Pdfs"

    df_final = processar_pdfs_na_pasta(pasta_dos_pdfs)

    if not df_final.empty:
        # Garante que as colunas fiquem na ordem que você pediu
        ordem_colunas = [
            "Nº Prontuário", "Data de Nascimento", "Sexo", "Idade", "Natural De",
            "Estado Civil", "Escolaridade", "Ocorrência da Palavra Covid"
        ]
        colunas_existentes = [col for col in ordem_colunas if col in df_final.columns]
        df_final = df_final.reindex(columns=colunas_existentes)

        # Salvando os dados em um arquivo Excel
        nome_arquivo_saida = "./Excel/pacientes_extraidos.xlsx"
        df_final.to_excel(nome_arquivo_saida, index=False)
        print(f"\n✅ Sucesso! Os dados foram salvos no arquivo: {nome_arquivo_saida}")
    else:
        print("\nNenhum dado foi extraído. Verifique se os PDFs estão na pasta correta.")

