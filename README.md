# CIEBP Vision Player

Aplicativo desktop para reproducao de video com foco em apresentacoes institucionais:

- identidade visual CIEBP dentro do video
- controle fino da experiencia em tempo real
- distribuicao simples para outros computadores Windows

## Visao Geral

O `CIEBP Vision Player` foi desenvolvido em Python com `PySide6` para entregar uma experiencia robusta de exibicao:

- player responsivo
- overlays configuraveis (logo + relogio digital)
- tema claro/escuro
- persistencia de preferencias
- pacote distribuivel em `.exe`

## Recursos Principais

- Overlay do logo do CIEBP com:
  - posicao (cantos, centro superior ou oculto)
  - tamanho configuravel
- Relogio digital em tempo real sobre o video com:
  - posicao configuravel
  - tamanho configuravel
  - cor configuravel
  - opcao de ocultar
- Timeline com seek por clique e arraste
- Volume em popup vertical (abre para cima)
- Loop de reproducao (`Loop On` / `Loop Off`)
- Modo somente video (`F11`)
- Historico de midias recentes
- Arrastar e soltar arquivo de video na janela

## Interface e UX

- Barra de controle compacta com icones e hints
- Destaque de acessibilidade com contrastes melhores
- Tema persistente entre sessoes
- Feedback de `Preferencias salvas`

## Controles e Atalhos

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

## Requisitos

- Python 3.10+
- Windows 10/11

## Executar em Desenvolvimento

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

## Estrutura do Projeto

```text
player/
  imagens/
    Logo-colorido.png
  main.py
  requirements.txt
  README.md
  build_exe.bat
```

## Build para Distribuicao

### Opcao 1: Script pronto

```bash
build_exe.bat
```

### Opcao 2: Comando manual

```bash
pip install pyinstaller
pyinstaller --noconfirm --windowed --name "CIEBPVisionPlayer" --add-data "imagens;imagens" main.py
```

Saida:

- `dist/CIEBPVisionPlayer/CIEBPVisionPlayer.exe`

## Publicacao para Outros Computadores

Para evitar falhas de inicializacao:

1. Envie a pasta inteira `dist/CIEBPVisionPlayer/`.
2. Nao envie apenas o `.exe` isolado.
3. Se houver erro de runtime no PC destino, instale:
   - `Microsoft Visual C++ Redistributable 2015-2022 (x64)`

O app possui diagnostico inicial para orientar quando houver problema de runtime Qt/VC++.

## Persistencia

Arquivos locais gerados automaticamente:

- `player_preferences.json` (tema, volume, loop, overlays etc.)
- `recent_media.json` (historico de videos)

## Troubleshooting Rapido

### Erro de "Qt platform plugin"

- confirme que a pasta `_internal` acompanha o `.exe`
- instale o VC++ Redistributable x64

### Video nao abre

- teste com `.mp4` H.264
- valide permissao/caminho do arquivo

### Preferencias nao mudam

- feche e abra novamente para validar persistencia
- confira se `player_preferences.json` pode ser gravado

## Roadmap Sugerido

- Release automatica no GitHub
- Pacote instalador (`.msi` ou `Inno Setup`)
- Playlist e organizacao por colecoes

## Licenca

Este projeto esta sob licenca MIT. Veja `LICENSE`.
