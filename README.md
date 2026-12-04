# CIEBP Vision Player

<p align="center">
  Player desktop em Python para apresentacoes institucionais, com identidade visual CIEBP,
  overlays configuraveis e distribuicao simples para Windows.
</p>

<p align="center">
  <a href="https://github.com/juliovalera/ciebp-vision-player/releases/tag/v1.0.0">Release v1.0.0</a>
  | <a href="./LICENSE">Licenca MIT</a>
  | <a href="./LICENCA.md">Guia da licenca (PT-BR)</a>
</p>

## Sumario

- [Visao Geral](#visao-geral)
- [Recursos](#recursos)
- [Instalacao Rapida](#instalacao-rapida)
- [Como Usar](#como-usar)
- [Atalhos](#atalhos)
- [Distribuicao para Outros PCs](#distribuicao-para-outros-pcs)
- [Persistencia de Preferencias](#persistencia-de-preferencias)
- [Estrutura do Projeto](#estrutura-do-projeto)
- [FAQ](#faq)
- [Licenca](#licenca)

## Visao Geral

O `CIEBP Vision Player` foi desenvolvido para eventos, aulas e apresentacoes que precisam de:

- reproducao de video confiavel
- personalizacao visual durante a exibicao
- experiencia simples para quem opera

Tecnologias principais:

- `Python`
- `PySide6` (Qt)
- `PyInstaller` para gerar `.exe`

## Recursos

### Reproducao

- seek por clique e arraste na timeline
- controle de velocidade
- loop de reproducao (`Loop On/Off`)
- modo somente video (`F11`)

### Identidade Visual

- logo do CIEBP sobre o video
- posicao do logo: cantos, centro superior ou oculto
- tamanho do logo configuravel

### Relogio em Tempo Real

- relogio digital sobre o video (`HH:mm:ss`)
- controle de posicao, tamanho, cor e ocultacao

### Usabilidade

- historico de midias recentes
- drag-and-drop de arquivos
- tema claro/escuro
- volume em popup vertical (abre para cima)
- botoes compactos com icones e hints

## Instalacao Rapida

### Desenvolvimento

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

### Executavel (build)

Opcao recomendada:

```bash
build_exe.bat
```

Opcao manual:

```bash
pip install pyinstaller
pyinstaller --noconfirm --windowed --name "CIEBPVisionPlayer" --add-data "imagens;imagens" main.py
```

Executavel gerado em:

- `dist/CIEBPVisionPlayer/CIEBPVisionPlayer.exe`

## Como Usar

1. Abra um video (`Ctrl+O` ou botao de pasta).
2. Ajuste tema, logo e relogio nos seletores da barra inferior.
3. Use a timeline para navegar no ponto exato do video.
4. Ative `Loop` se quiser repeticao continua.
5. Pressione `F11` para modo somente video.

## Atalhos

| Acao | Atalho |
|---|---|
| Abrir video | `Ctrl+O` |
| Play/Pause | `Espaco` |
| Somente video | `F11` |
| Sair do somente video | `Esc` |
| Logo sup. esq | `Ctrl+1` |
| Logo sup. dir | `Ctrl+2` |
| Logo inf. esq | `Ctrl+3` |
| Logo inf. dir | `Ctrl+4` |
| Logo centro sup | `Ctrl+5` |
| Ocultar logo | `Ctrl+0` |

## Distribuicao para Outros PCs

Para evitar erro de inicializacao:

1. Compartilhe a pasta inteira `dist/CIEBPVisionPlayer/`.
2. Nao envie somente o arquivo `.exe`.
3. Se necessario, instale no PC destino:
   - `Microsoft Visual C++ Redistributable 2015-2022 (x64)`

O app possui diagnostico inicial para orientar quando houver falha de runtime Qt/VC++.

## Persistencia de Preferencias

O player salva automaticamente:

- tema
- volume
- loop
- configuracoes de logo
- configuracoes do relogio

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

### O video nao abre

- prefira `.mp4` H.264 para testes
- valide caminho/permissao do arquivo

### As preferencias nao persistem

- verifique permissao de escrita da pasta do app
- confira se `player_preferences.json` esta sendo criado

## Licenca

- Texto legal oficial: `LICENSE`
- Versao explicada em portugues: `LICENCA.md`
