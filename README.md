# CIEBP Vision Player

<p align="center">
  Player desktop em Python para apresentações institucionais, com identidade visual CIEBP,
  overlays configuráveis e distribuição simples para Windows.
</p>

<p align="center">
  <a href="https://github.com/juliovalera/ciebp-vision-player/releases/tag/v1.0.0">Release v1.0.0</a>
  | <a href="./LICENSE">Licença MIT</a>
  | <a href="./LICENCA.md">Guia da licença (PT-BR)</a>
</p>

## Sumário

- [Visão Geral](#visão-geral)
- [Recursos](#recursos)
- [Instalação Rápida](#instalação-rápida)
- [Como Usar](#como-usar)
- [Atalhos](#atalhos)
- [Distribuição para Outros PCs](#distribuição-para-outros-pcs)
- [Persistência de Preferências](#persistência-de-preferências)
- [Estrutura do Projeto](#estrutura-do-projeto)
- [FAQ](#faq)
- [Licença](#licença)

## Visão Geral

O `CIEBP Vision Player` foi desenvolvido para eventos, aulas e apresentações que precisam de:

- reprodução de vídeo confiável
- personalização visual durante a exibição
- experiência simples para quem opera

Tecnologias principais:

- `Python`
- `PySide6` (Qt)
- `PyInstaller` para gerar `.exe`

## Recursos

### Reprodução

- seek por clique e arraste na timeline
- controle de velocidade
- loop de reprodução (`Loop On/Off`)
- modo somente vídeo (`F11`)

### Identidade Visual

- logo do CIEBP sobre o vídeo
- posição do logo: cantos, centro superior ou oculto
- tamanho do logo configurável

### Relógio em Tempo Real

- relógio digital sobre o vídeo (`HH:mm:ss`)
- controle de posição, tamanho, cor e ocultação

### Usabilidade

- histórico de mídias recentes
- drag-and-drop de arquivos
- tema claro/escuro
- volume em popup vertical (abre para cima)
- botões compactos com ícones e hints

## Instalação Rápida

### Desenvolvimento

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

### Executável (build)

Opção recomendada:

```bash
build_exe.bat
```

Opção manual:

```bash
pip install pyinstaller
pyinstaller --noconfirm --windowed --name "CIEBPVisionPlayer" --add-data "imagens;imagens" main.py
```

Executável gerado em:

- `dist/CIEBPVisionPlayer/CIEBPVisionPlayer.exe`

## Como Usar

1. Abra um vídeo (`Ctrl+O` ou botão de pasta).
2. Ajuste tema, logo e relógio nos seletores da barra inferior.
3. Use a timeline para navegar no ponto exato do vídeo.
4. Ative `Loop` se quiser repetição contínua.
5. Pressione `F11` para modo somente vídeo.

## Atalhos

| Ação | Atalho |
|---|---|
| Abrir vídeo | `Ctrl+O` |
| Play/Pause | `Espaço` |
| Somente vídeo | `F11` |
| Sair do somente vídeo | `Esc` |
| Logo sup. esq | `Ctrl+1` |
| Logo sup. dir | `Ctrl+2` |
| Logo inf. esq | `Ctrl+3` |
| Logo inf. dir | `Ctrl+4` |
| Logo centro sup | `Ctrl+5` |
| Ocultar logo | `Ctrl+0` |

## Distribuição para Outros PCs

Para evitar erro de inicialização:

1. Compartilhe a pasta inteira `dist/CIEBPVisionPlayer/`.
2. Não envie somente o arquivo `.exe`.
3. Se necessário, instale no PC destino:
   - `Microsoft Visual C++ Redistributable 2015-2022 (x64)`

O app possui diagnóstico inicial para orientar quando houver falha de runtime Qt/VC++.

## Persistência de Preferências

O player salva automaticamente:

- tema
- volume
- loop
- configurações de logo
- configurações do relógio

Arquivos locais:

- `player_preferences.json`
- `recent_media.json`

## Estrutura do Projeto

```text
player/
  imagens/
    Logo-colorido.png
  main.py
  requirements.txt
  build_exe.bat
  README.md
  LICENSE
  LICENCA.md
```

## FAQ

### Erro de "Qt platform plugin"

- confira se a pasta `_internal` foi enviada junto do `.exe`
- instale o Visual C++ Redistributable x64

### O vídeo não abre

- prefira `.mp4` H.264 para testes
- valide caminho/permissão do arquivo

### As preferências não persistem

- verifique permissão de escrita da pasta do app
- confira se `player_preferences.json` está sendo criado

## Licença

- Texto legal oficial: `LICENSE`
- Versão explicada em português: `LICENCA.md`
