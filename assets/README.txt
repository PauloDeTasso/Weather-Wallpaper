# 🖼️ Pasta de Imagens (fallback legado)

> Weather Wallpaper App — versão 1.2.0

A pasta oficial de trabalho é **`images/`** (ao lado do `.exe`).
Esta pasta `assets/` é mantida apenas como fallback de compatibilidade.

Estrutura canônica:

```
images/<condição>/<período>.<ext>
```

- Condições: `clear`, `partly_cloudy`, `cloudy`, `rain`, `storm`, `post_rain`,
  `fog`, `snow`
- Períodos: `dawn`, `morning`, `afternoon`, `dusk`, `night`, `midnight`
- Extensões: `.jpg .jpeg .png .bmp`

## Como mapear

1. **Automático:** copie a foto para `images/<condição>/<período>.<ext>`
   e use **🔄 Re-escanear pastas**.
2. **Manual:** aba *Imagens por Condição* → **📂 Escolher**.
   A foto é copiada para o slot oficial (o original não é alterado).
   O seletor reabre na última pasta usada (lembrada no `config.json`).
   **✖** remove o override e a cópia, com confirmação.

## Transferir imagens entre PCs

- **📤 Exportar .zip** — as imagens registradas dos slots + `wallpaper_map.json`
  com caminhos relativos.
- **📥 Importar .zip** — no outro PC, substitui as imagens dos slots presentes
  e atualiza o mapa automaticamente.

Formato ZIP é um padrão aberto (PKZIP), compatível com 7-Zip/WinRAR.

> Guia completo: `images/LEIA-ME.txt` e a seção
> "Transferir imagens entre PCs" no `README.md`.

## Nomes legados ainda aceitos (menor prioridade)

`assets/<condição>_<período>.<ext>` — ex.: `assets/clear_morning.jpg`
