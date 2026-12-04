# CIEBP Vision Player

Player de video em Python com interface moderna e overlay animado do logo do CIEBP durante a reproducao.

## Recursos
- Overlay do logo em `imagens/` com animacao suave (movimento + pulso de opacidade)
- Interface criativa com tema customizado
- Controles de play/pause, volume, seek e velocidade
- Drag-and-drop de arquivos de video para reproducao rapida
- Atalhos: `Ctrl+O` para abrir arquivo e `Espaco` para play/pause

## Requisitos
- Python 3.10+
- Windows 10/11 recomendado

## Como executar
```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

## Estrutura esperada
```text
player/
  main.py
  requirements.txt
  imagens/
    Logo-colorido.png
```

## Build para distribuicao (EXE)
1. Instale o PyInstaller:
```bash
pip install pyinstaller
```

2. Gere o executavel na raiz do projeto:
```bash
pyinstaller --noconfirm --windowed --name "CIEBPVisionPlayer" --add-data "imagens;imagens" main.py
```

3. O app final ficara em:
- `dist/CIEBPVisionPlayer/CIEBPVisionPlayer.exe`

## Importante para distribuir em outros PCs
- Envie a pasta inteira `dist/CIEBPVisionPlayer/` (nao apenas o `.exe`).
- Se aparecer erro de "Qt platform plugin" no PC de destino, instale o
  "Microsoft Visual C++ Redistributable 2015-2022 (x64)" e execute novamente.

## Dica de uso em apresentacoes
Use videos institucionais curtos, com velocidade em `1.25x` em trechos de abertura, para uma experiencia mais dinamica.
