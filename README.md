<div align="center">

<img src="https://readme-typing-svg.demolab.com?font=Fira+Code&size=13&pause=1000&color=58A6FF&center=true&vCenter=true&width=560&lines=Weather+Dynamic+Wallpaper+App;Windows+11+%7C+Python+%7C+CustomTkinter;Real-time+climate+%C3%97+Visual+experience" alt="Typing SVG" />

# 🌤 Weather Dynamic Wallpaper

**Seu desktop respira o clima real — em tempo real.**

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://python.org)
[![Versão](https://img.shields.io/badge/vers%C3%A3o-1.2.0-blue?style=flat-square)](CHANGELOG.md)
[![CustomTkinter](https://img.shields.io/badge/UI-CustomTkinter-1f6feb?style=flat-square)](https://github.com/TomSchimansky/CustomTkinter)
[![API](https://img.shields.io/badge/API-Open--Meteo-00b4d8?style=flat-square)](https://open-meteo.com)
[![Platform](https://img.shields.io/badge/Windows-11-0078D4?style=flat-square&logo=windows&logoColor=white)](https://www.microsoft.com/windows)
[![License](https://img.shields.io/badge/License-MIT-22c55e?style=flat-square)](LICENSE)
[![Stars](https://img.shields.io/github/stars/PauloDeTasso/Weather-Wallpaper?style=flat-square&color=f5c518)](https://github.com/PauloDeTasso/Weather-Wallpaper/stargazers)
[![Issues](https://img.shields.io/github/issues/PauloDeTasso/Weather-Wallpaper?style=flat-square)](https://github.com/PauloDeTasso/Weather-Wallpaper/issues)

<br/>

<img src="docs/screenshot.png" alt="Dashboard do Weather Dynamic Wallpaper" width="860" />

<sub>Painel de clima + wallpaper ativo + controles (tema escuro, CustomTkinter)</sub>

</div>

---

## 📌 Sobre o projeto

O **Weather Dynamic Wallpaper** é um aplicativo desktop para **Windows 11** que consulta o clima em tempo real na API [Open‑Meteo](https://open-meteo.com) e troca automaticamente o papel de parede de acordo com:

- a **condição climática** atual (céu limpo, chuva, tempestade, neblina, neve…);
- o **período do dia** (amanhecer, manhã, tarde, anoitecer, noite, madrugada).

São **48 slots de imagem** (8 condições × 6 períodos). O app resolve a combinação sozinho, com fallback inteligente quando falta alguma foto, e roda em segundo plano com ícone na bandeja do Windows.

> Projeto de vitrine de **Paulo de Tasso**, estudante de Engenharia de Software na **Estácio — Rio de Janeiro**, demonstrando integração com API REST, arquitetura em camadas, concorrência com threads e interface moderna com Python.

### 🆕 Versão atual: 1.2.0

- Condições reduzidas para **8** (`clear`, `partly_cloudy`, `cloudy`, `rain`, `storm`, `post_rain`, `fog`, `snow`) — removidas as condições extras de vento forte, frio e calor extremo.
- Exportação `.zip` agora inclui **somente uma imagem registrada por slot**, sem variantes antigas, arquivos soltos ou `_extras/`.
- Build Windows atualizado e entrada de inicialização do Windows 11 revisada.

---

## 📑 Índice

- [Como funciona](#-como-funciona)
- [Funcionalidades](#-funcionalidades)
- [Períodos e condições](#-períodos-e-condições)
- [Instalação](#-instalação)
- [Gerar o executável (.exe)](#-gerar-o-executável-exe)
- [Como usar](#-como-usar)
- [Imagens por convenção de pastas](#-imagens-por-convenção-de-pastas)
- [Transferir imagens entre PCs (.zip)](#-transferir-imagens-entre-pcs-zip)
- [Painel de dados da API](#-painel-de-dados-da-api)
- [Estrutura do projeto](#-estrutura-do-projeto)
- [Solução de problemas](#-solução-de-problemas)
- [Conceitos técnicos](#-conceitos-técnicos)
- [Roadmap](#-roadmap)
- [Contribuição](#-contribuição)
- [Autor e licença](#-autor-e-licença)

---

## ⚙️ Como funciona

```mermaid
flowchart LR
    A[⏱️ Scheduler<br/>a cada N minutos] --> B[🌐 Open-Meteo<br/>clima atual]
    B --> C[🧠 Weather Mapper<br/>condição + período]
    C --> D{Imagem do slot<br/>existe?}
    D -- Sim --> E[🖼️ Aplica wallpaper<br/>SystemParametersInfoW]
    D -- Não --> F[🔁 Fallback<br/>outro período → condição parecida]
    F --> E
    E --> G[🖥️ Desktop + 🧾 Tray<br/>status atualizado]
```

1. O **scheduler** consulta a Open‑Meteo (com 3 tentativas e timeout).
2. O **mapper** converte o código WMO em uma condição e calcula o período do dia pelo horário local.
3. O **image store** procura a foto em `images/<condição>/<período>.<ext>`.
4. Se o slot estiver vazio, entra o **fallback**: outro período da mesma condição → condição parecida → `clear_morning`.
5. O **wallpaper controller** aplica a imagem via Win32 API, sem reiniciar o Explorer.
6. A **interface** e o **tray** refletem o status em tempo real.

> **Pós‑chuva inteligente:** quando a condição anterior era `rain`/`storm` e a nova é `clear`/`partly_cloudy`, o app usa automaticamente o slot `post_rain_*`.

> **Correção de nuvens altas:** o código WMO pode indicar “nublado” por causa de cirrus finos. O app olha a cobertura de nuvens **baixas + médias**: menos de 20% → céu limpo; menos de 50% → parcialmente nublado.

---

## ✨ Funcionalidades

| Funcionalidade | Descrição |
|---|---|
| 🌐 **Open‑Meteo** | Clima atual gratuito, sem chave de API |
| 🕐 **6 períodos do dia** | Amanhecer, manhã, tarde, anoitecer, noite e madrugada |
| 🌦️ **8 condições** | Limpo, parcialmente nublado, nublado, chuva, tempestade, pós‑chuva, neblina e neve |
| 🖼️ **48 slots** | Uma imagem para cada combinação condição × período |
| 🧠 **Pós‑chuva automático** | Detecta a transição chuva → céu aberto |
| 🪄 **Correção de nuvens** | Usa camadas baixa/média para não confundir cirrus com céu nublado |
| 📂 **Seleção por slot** | Botão **📂 Escolher** copia a foto para `images/<condição>/<período>` |
| 🧭 **Última pasta lembrada** | O seletor reabre na pasta da última imagem escolhida, sem navegar de novo a cada slot |
| 📦 **Exportar / importar .zip** | Leva imagens + mapa dos 48 slots de um PC para outro |
| 📊 **Painel de dados** | Temperatura, sensação térmica, umidade, chuva, vento, nebulosidade e mais |
| ⏱️ **Contador regressivo** | Mostra o tempo até a próxima atualização |
| 📍 **Geolocalização por IP** | Detecta a cidade automaticamente (com *snap* para cidade conhecida) |
| 🖥️ **Bandeja do Windows** | Continua rodando em segundo plano |
| 🚀 **Iniciar com o Windows** | Registro em `HKCU\...\Run` |
| 🔁 **Resiliência** | Retry automático, fallback em cascata e cache do último wallpaper |
| 💾 **Config atômica** | Escrita com `.tmp` + `os.replace`, sem risco de corromper o JSON |

---

## 🕐 Períodos e condições

### Períodos do dia

| Chave | Nome | Faixa horária |
|---|---|---|
| `dawn` | 🌅 Amanhecer | 05:00 – 07:00 |
| `morning` | 🌄 Manhã | 07:00 – 12:00 |
| `afternoon` | ☀️ Tarde | 12:00 – 17:00 |
| `dusk` | 🌇 Anoitecer | 17:00 – 18:00 |
| `night` | 🌃 Noite | 18:00 – 00:00 |
| `midnight` | 🌌 Madrugada | 00:00 – 05:00 |

### Condições climáticas

| Chave | Condição | Regra |
|---|---|---|
| `clear` | ☀️ Céu limpo | WMO 0–1 |
| `partly_cloudy` | ⛅ Parcialmente nublado | WMO 2 |
| `cloudy` | ☁️ Nublado | WMO 3 |
| `rain` | 🌧️ Chuva | WMO 51–67, 80–82 |
| `storm` | ⛈️ Tempestade | WMO 95–99 |
| `post_rain` | 🌈 Pós‑chuva | Transição chuva/tempestade → limpo/parcial |
| `fog` | 🌫️ Neblina | WMO 45–48 |
| `snow` | ❄️ Neve | WMO 71–77, 85–86 |

A chave final do slot é `{condição}_{período}` — por exemplo, `rain_morning`.

---

## 🚀 Instalação

> **Pré‑requisitos:** [Python 3.10+](https://www.python.org/downloads/) no Windows 11.
> Durante a instalação, marque **“Add Python to PATH”**.

```bash
# 1. Clone o repositório
git clone https://github.com/PauloDeTasso/Weather-Wallpaper.git
cd Weather-Wallpaper

# 2. Crie e ative um ambiente virtual (recomendado)
py -m venv venv
venv\Scripts\activate

# 3. Instale as dependências
pip install -r requirements.txt

# 4. Rode em modo desenvolvimento
python main.py
```

### Dependências

| Pacote | Para quê |
|---|---|
| `customtkinter >= 5.2` | Interface gráfica moderna |
| `Pillow >= 10.0` | Preview das imagens e ícone do tray |
| `requests >= 2.31` | Chamadas à Open‑Meteo e geolocalização |
| `pystray >= 0.19` | Ícone na bandeja do sistema |
| `pyinstaller >= 6.0` | Apenas para gerar o `.exe` (ver `requirements-dev.txt`) |

---

## 📦 Gerar o executável (.exe)

O script `package.py` automatiza tudo: build com PyInstaller + cópia das imagens para `dist/`.

```bash
# instala também o PyInstaller
pip install -r requirements-dev.txt

# build + sincronização de images/ → dist/images/
python package.py
```

Saída esperada:

```text
dist/
├── WeatherWallpaper.exe   ← executável (sem console)
└── images/                ← fonte oficial das fotos (lado a lado)
    ├── clear/
    ├── rain/
    └── ...
```

> A instalação são **dois itens que andam juntos**: `WeatherWallpaper.exe` + `images/`.
> Copie os dois para qualquer pasta — o app funciona sem Python instalado.
> Para apenas sincronizar imagens já existentes, use `python package.py --no-build`.

Se você mover o `.exe` e a inicialização automática ficar apontando para o caminho antigo, rode:

```bash
python fix_registry.py
```

---

## 🖱️ Como usar

1. Execute `WeatherWallpaper.exe` (ou `python main.py` em desenvolvimento).
2. Em **⚙️ Configurações**, informe latitude e longitude — ou clique em **📡 Detectar Minha Localização**.
3. Em **🖼️ Imagens por Condição**, clique em **📂 Escolher** nos slots que quiser personalizar.
   O seletor abre na **última pasta usada** (salva em `config.json`), então você escolhe várias fotos do mesmo diretório sem navegar de novo.
4. Clique em **▶ Iniciar**. O app passa a monitorar o clima e troca o wallpaper sozinho.
5. Feche a janela pelo **X**: o app vai para a **bandeja do Windows** e continua ativo.
6. Use o menu do tray para **Abrir Painel**, **Atualizar Agora**, **Pausar/Retomar** ou **Sair**.

> **✖ Limpar** remove o override manual do slot. Se a imagem estiver dentro de `images/`,
> a cópia é apagada (com confirmação); o arquivo original escolhido fora de `images/` nunca é tocado.

### Onde ficam os arquivos do usuário

```text
%APPDATA%\WeatherWallpaper\
├── config.json            ← configurações e mapa dos slots
└── weather_wallpaper.log  ← log de execução (útil para diagnosticar)
```

O `config.json` da raiz do projeto é apenas o **padrão empacotado**; ele nunca é alterado em tempo de execução.

---

## 🖼️ Imagens por convenção de pastas

A fonte oficial é a pasta `images/` ao lado do executável (ou a raiz do projeto em modo dev):

```text
images/
├── clear/
│   ├── dawn.png
│   ├── morning.png
│   ├── afternoon.png
│   ├── dusk.png
│   ├── night.jpg
│   └── midnight.png
├── rain/
│   └── morning.jpg
├── storm/
│   └── night.png
├── _extras/               ← sobressalentes (ignoradas no scan e fora do ZIP)
└── ...
```

Regras:

- **1 arquivo por slot.** Se houver mais de uma extensão, vale a prioridade
  `.jpg > .jpeg > .png > .bmp`.
- Extensões aceitas: `.jpg .jpeg .png .bmp`.
- Basta copiar a foto com o nome do período e clicar em **🔄 Re-escanear** (ou aguardar a próxima atualização).
- A pasta `assets/` ainda é aceita como **fallback legado** (menor prioridade).
- Dentro do `.exe`, o app também procura no bundle e em `%APPDATA%\WeatherWallpaper\images\`.

---

## 📦 Transferir imagens entre PCs (.zip)

### Exportar (PC de origem)

1. Abra **🖼️ Imagens por Condição**.
2. Clique em **📤 Exportar .zip**.
3. Escolha pasta e nome (padrão `weather-wallpaper-images-AAAAMMDD-HHMM.zip`).

### Importar (PC de destino)

1. Copie o `.zip` para o outro PC.
2. Abra **🖼️ Imagens por Condição** → **📥 Importar .zip**.
3. Confirme: as imagens dos slots presentes no arquivo substituem as locais; slots ausentes permanecem como estão.
4. A tela se atualiza sozinha (ou use **🔄 Re-escanear**).

### Conteúdo do ZIP

```text
weather-wallpaper-images-AAAAMMDD-HHMM.zip
├── manifest.json          ← versão do formato, data e contagens
├── wallpaper_map.json     ← mapa dos slots (caminhos relativos)
└── images/
    ├── clear/morning.png
    └── rain/night.jpg
```

> O ZIP contém **somente as imagens atualmente registradas** — uma por slot.
> Variantes antigas (`.jpg` + `.png` do mesmo slot) e arquivos soltos não entram.

**Garantias do formato:**

- Caminhos **relativos** (`images/...`) — funciona em qualquer PC.
- Validação contra *zip slip* (`../`): nada é gravado fora de `images/`.
- Foto manual externa é incluída no caminho canônico do slot, sem alterar o original.
- Exportação grava primeiro um `.part` e só renomeia no final — ZIP interrompido não fica corrompido.
- Formato PKZIP aberto: inspecionável com 7‑Zip, WinRAR etc.

---

## 📊 Painel de dados da API

| Campo | Como é exibido |
|---|---|
| `weather_code` | Código WMO + descrição oficial em PT‑BR |
| `temperature_2m` | Temperatura atual |
| `apparent_temperature` | Sensação térmica oficial da API |
| `relative_humidity_2m` | Umidade relativa (%) |
| `precipitation` | Precipitação (mm) |
| `cloud_cover` | Nebulosidade total (%) |
| `wind_speed_10m` | Velocidade + intensidade (Calmo / Fraco / Moderado / Forte…) |
| `wind_direction_10m` | Graus + rosa dos ventos (Norte, Nordeste, Sul…) |
| `is_day` | ☀️ Dia ou 🌙 Noite |
| `time` | Horário exato da última leitura |
| *(calculado)* | Período do dia (hora local do sistema) |
| *(calculado)* | Chave do wallpaper ativo |

---

## 🏗️ Estrutura do projeto

```text
Weather-Wallpaper/
│
├── main.py                     ← ponto de entrada (logging + %APPDATA%)
├── config.json                 ← configuração padrão empacotada
├── WeatherWallpaper.spec       ← spec oficial do PyInstaller
├── package.py                  ← build + sincronização de images/ → dist/
├── fix_registry.py             ← corrige a entrada de inicialização do Windows
├── requirements.txt            ← dependências de execução
├── requirements-dev.txt        ← dependências de build
├── docs/screenshot.png         ← captura usada no README
│
├── core/
│   ├── weather_api.py          ← Open-Meteo (retry, timeout, camadas de nuvem)
│   ├── weather_mapper.py       ← clima → condição + período + dados formatados
│   ├── wallpaper_controller.py ← SystemParametersInfoW (Win32)
│   └── scheduler.py            ← loop em thread própria + fallback + pós-chuva
│
├── ui/
│   ├── dashboard.py            ← interface CustomTkinter (3 abas)
│   └── tray.py                 ← ícone e menu da bandeja
│
├── utils/
│   ├── config_manager.py       ← config atômica + auto-scan de imagens
│   ├── image_store.py          ← resolve images/<cond>/<período>
│   ├── image_transfer.py       ← copiar slot + exportar/importar .zip
│   ├── location_helper.py      ← geolocalização por IP + snap de cidade
│   └── startup_manager.py      ← registro do Windows (iniciar com o sistema)
│
├── images/                     ← wallpapers do usuário (fonte oficial)
└── assets/                     ← fallback legado
```

---

## 🧰 Solução de problemas

| Sintoma | O que fazer |
|---|---|
| **O app não abre** | Rode `python main.py` no terminal para ver o erro; confira `%APPDATA%\WeatherWallpaper\weather_wallpaper.log` |
| **Wallpaper não muda** | Verifique se o modo automático está ligado, se há imagem para o slot e se o intervalo é > 0 |
| **“Nenhuma imagem mapeada”** | Coloque a foto em `images/<condição>/<período>.<ext>` e clique em **🔄 Re-escanear** |
| **Clima errado** | Confira lat/lon na aba Configurações e use **🔍 Testar Conexão** |
| **Ícone do tray não aparece** | Verifique `pystray` instalado; no Windows 11 ele pode ficar no menu “^” da bandeja |
| **Iniciar com Windows não funciona** | A entrada fica em `HKCU\Software\Microsoft\Windows\CurrentVersion\Run`; após mover o `.exe`, rode `python fix_registry.py` |
| **Quero saber se estou na versão atual** | No log, procure a linha `=== Weather Dynamic Wallpaper App v1.2.0 iniciado ===` e `frozen = True`; se a versão for antiga, gere o `.exe` novamente com `python package.py` e rode `python fix_registry.py` |
| **SmartScreen bloqueia o .exe** | Normal para executável sem assinatura: **Mais informações → Executar assim mesmo** |
| **API fora do ar** | O app mantém o último wallpaper válido e tenta novamente no próximo ciclo |

---

## 🔬 Conceitos técnicos demonstrados

- **API REST** — consumo, parsing, timeout, retry e tratamento de erros HTTP.
- **Programação concorrente** — scheduler, tray e UI em threads separadas; UI atualizada via `after()`.
- **Arquitetura em camadas** — `core`, `ui` e `utils` com responsabilidades claras.
- **Persistência de estado** — JSON com merge de defaults, sanitização e escrita atômica.
- **Interoperabilidade com o SO** — Win32 via `ctypes` e registro do Windows via `winreg`.
- **Empacotamento** — PyInstaller onefile, `resource_path()` e dados do usuário em `%APPDATA%`.
- **Portabilidade de estado** — mapa relativo + exportação/importação `.zip` com proteção contra *zip slip*.
- **UI moderna** — dark mode, badges, tabview e frames roláveis com CustomTkinter.
- **Resiliência** — retry, fallback em cascata e cache do último wallpaper.

---

## 🗺️ Roadmap

- [ ] Suporte a múltiplos monitores
- [ ] Cache local da previsão para uso offline
- [ ] Mais temas de interface (claro/escuro)
- [ ] Internacionalização PT‑BR / EN
- [ ] Testes automatizados do mapper e do image store
- [ ] Instalador (`.msi`/Inno Setup) com atalho no menu Iniciar

---

## 🤝 Contribuição

1. Faça um fork do projeto.
2. Crie uma branch: `git checkout -b feat/minha-melhoria`.
3. Commit suas mudanças: `git commit -m "feat: minha melhoria"`.
4. Envie: `git push origin feat/minha-melhoria`.
5. Abra um Pull Request.

Encontrou um bug ou tem uma ideia? Abra uma [issue](https://github.com/PauloDeTasso/Weather-Wallpaper/issues).

---

## 👨‍💻 Autor e licença

<div align="center">

### Paulo de Tasso
**Engenharia de Software — 7º período**
Estácio · Rio de Janeiro, RJ — Brasil

*“Transformando dados climáticos em experiências visuais.”*

[![GitHub](https://img.shields.io/badge/GitHub-PauloDeTasso-181717?style=flat-square&logo=github&logoColor=white)](https://github.com/PauloDeTasso)

</div>

Distribuído sob a licença **MIT**. Veja [`LICENSE`](LICENSE).

> As imagens de wallpaper incluídas são fornecidas pelo autor/usuário do repositório
> e podem ter licenças próprias — verifique antes de redistribuí-las.

---

<div align="center">

**⭐ Se este projeto foi útil, deixe uma estrela — ajuda muito!**

*Feito com ☕ e Python no Rio de Janeiro*

</div>
