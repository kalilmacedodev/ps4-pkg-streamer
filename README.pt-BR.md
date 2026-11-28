# 🎮 PS4 PKG Streamer

🌐 **Idioma:** [English](README.md) | **Português (BR)** | [Español](README.es.md)

> Envie arquivos `.pkg` do seu PC diretamente para o **PlayStation 4** via rede local (HTTP Range Streaming) — **sem pendrive, sem HD externo e sem copiar arquivos duas vezes.**

---

## 📸 Foto da Interface

![PS4 PKG Streamer - Interface](Foto%20Demo.png)

---

## 🎬 Demonstração em Vídeo

> ▶ **[Clique aqui para assistir ao Vídeo de Demonstração (`Video Demo.mp4`)](Video%20Demo.mp4)**

*(Dica: no GitHub, você também pode baixar ou reproduzir diretamente clicando no link acima.)*

---

## ✨ O que a ferramenta faz

* **Streaming HTTP Range Otimizado:** Servidor HTTP local multithread em Python com buffer de `4 MB` zero-copy, `TCP_NODELAY` e suporte completo a `Range` (`206 Partial Content`).
* **Auto-descoberta na Rede:** Varre a rede local automaticamente nas portas `12801` e `12800` para encontrar o PS4 com o *Remote Package Installer* aberto (suporte a múltiplos consoles ou IP manual).
* **Leitura Automática de `param.sfo`:** Extrai o nome real do jogo, `Title ID` (`CUSAxxxxx`), versão e tipo (**Jogo**, **Update** ou **DLC**) diretamente do `.pkg`.
* **Fila Automática & Reordenação:** Adicione jogos com duplo clique, reordene por botões (`⏫`, `↑`, `↓`), arraste com o mouse ou ordene clicando nos cabeçalhos das colunas.
* **Sistema Anti-Repouso:** Envia pulsos a cada `10s` enquanto há transferência ativa para evitar que o PS4 entre em modo de espera.
* **Interface Moderna & Multilíngue:** Construída em `CustomTkinter` (tema escuro com cores estratégicas), **12 idiomas** disponíveis e efeitos sonoros nativos suaves (com opção de desativar em `⚙ Configs`).
* **Dados Organizados no Windows:** Salva preferências e biblioteca em `%APPDATA%\PS4PKGStreamer`, mantendo a pasta dos seus jogos limpa.

---

## 🚀 Como usar

### Opção 1: Pelo Executável (`.exe`)
1. Baixe a última versão na aba **[Releases](https://github.com/kalilmacedodev/ps4-pkg-streamer/releases)**.
2. No PS4, abra o aplicativo **Remote Package Installer**.
3. Abra o **PS4 PKG Streamer** no PC, selecione o idioma na primeira execução e clique em continuar.
4. O programa encontrará o PS4 automaticamente na rede.
5. Adicione seus `.pkg` (ou coloque o programa na mesma pasta dos jogos), dê **duplo clique** para enviar à fila e clique em **`▶ Enviar Jogos (F9)`**.

### Opção 2: Rodando pelo código-fonte (Python)
```powershell
git clone https://github.com/kalilmacedodev/ps4-pkg-streamer.git
cd ps4-pkg-streamer
pip install -r requirements.txt
python enviar_pkgs_ps4.py
```

---

## 📋 Requisitos

* **Console:** PlayStation 4 desbloqueado (GoldHEN / HEN) com o **Remote Package Installer** instalado e aberto na tela.
* **Rede:** PC e PS4 na mesma rede local (cabo Ethernet Gigabit recomendado para máxima velocidade).
* **PC:** Windows 10/11 (Python 3.10+ e `customtkinter>=5.2.0` se rodar pelo código-fonte).

---

### ⌨️ Atalhos Rápidos
| Atalho | Ação |
| :--- | :--- |
| `Duplo clique` | Adiciona jogo à Fila / Remove item pendente |
| `F9` ou `Ctrl + Enter` | Inicia ou para o envio da Fila |
| `Ctrl + Shift + Enter` | Enfileira todos os jogos válidos |
| `Ctrl + F` | Foca na barra de busca |
| `F2` | Renomeia jogo selecionado |
| `F5` / `Ctrl + R` | Atualiza lista de PKGs na pasta |
| `Ctrl + O` / `Ctrl + D` | Adiciona arquivo PKG / pasta de jogos |
| `Alt + ↑ / ↓` | Move item na fila |
| `Del` | Remove item selecionado |
| `F1` | Abre ajuda de atalhos |

---

## 🛠️ Como a ferramenta foi criada

O **PS4 PKG Streamer** foi desenvolvido em **Python** focado em desempenho, zero burocracia e experiência do usuário:
* **Motor de Streaming Próprio:** Servidor `ThreadingTCPServer` + `BaseHTTPRequestHandler` escrito apenas com a biblioteca padrão, mapeando URLs curtas (`/pkg_0.pkg`) para contornar bugs de espaços/acentos no *Remote Package Installer*.
* **Parser Binário de PKG:** Leitura direta do cabeçalho `\x7fCNT` e do `param.sfo` (`\x00PSF`) embutido nos primeiros 2 MB do arquivo.
* **Interface & Áudio:** Interface desenvolvida com [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter) e efeitos sonoros sintetizados em memória via `winsound` + `wave` (sem arquivos `.wav` externos).

---

## 👨‍💻 Sobre o Criador

Desenvolvido por **Kalil Macedo** ([@kalilmacedodev](https://github.com/kalilmacedodev)).

Se este projeto te ajudou, deixe uma ⭐ no repositório!

---

## 📄 Licença

Distribuído sob a licença **MIT**. Veja o arquivo [LICENSE](LICENSE) para mais detalhes.
