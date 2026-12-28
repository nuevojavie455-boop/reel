name: reel

on:
  workflow_dispatch:
    inputs:
      versiculo:
        description: "Versículo"
        type: choice
        options:
          - Salmos 30:5
          - Salmos 66:18-19
          - Jeremías 29:13
          - Mateo 7:7
          - 1 Juan 4:11
          - Marcos 11:25
      voz:
        description: "Voz"
        type: choice
        options:
          - es-CO-GonzaloNeural
          - es-CO-SalomeNeural

jobs:
  crear:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - name: Instalar herramientas
        run: |
          sudo apt-get update
          sudo apt-get install -y ffmpeg fonts-ebgaramond fonts-dejavu-core
          pip install edge-tts pillow numpy
      - name: Crear el Reel
        env:
          VERSICULO: ${{ inputs.versiculo }}
          VOZ: ${{ inputs.voz }}
        run: python reel.py
      - uses: actions/upload-artifact@v4
        with:
          name: reel-listo
          path: salida/
