"""
Configuration Manager — config.json
Compatível com PyInstaller (--onefile):
  - Lê o config padrão de dentro do .exe (resource_path)
  - Salva alterações do usuário em APPDATA/WeatherWallpaper/config.json
"""

import json
import os
import logging
import threading

logger = logging.getLogger(__name__)

CONDITIONS = [
    "clear", "partly_cloudy", "cloudy", "rain",
    "storm", "post_rain", "fog", "snow", "windy", "cold", "hot"
]
PERIODS = ["dawn", "morning", "afternoon", "dusk", "night", "midnight"]


def _build_default_map() -> dict:
    # Novo padrão canônico: images/<condition>/<period>.jpg
    # (o sync corrige a extensão real .png/.jpg na primeira carga)
    return {f"{c}_{p}": os.path.join("images", c, f"{p}.jpg")
            for c in CONDITIONS for p in PERIODS}


DEFAULT_CONFIG = {
    "latitude": -7.952,
    "longitude": -37.172,
    "auto_detect_location": True,
    "update_interval_minutes": 10,
    "auto_mode": True,
    "start_with_windows": False,
    "wallpaper_map": _build_default_map(),
    "last_image_dir": "",
    "last_weather": None,
    "last_wallpaper": None,
}


def _user_config_path() -> str:
    """
    Caminho gravável em %APPDATA%/WeatherWallpaper/config.json.

    main.py publica builtins.APP_USER_DATA_DIR; se o módulo for usado
    isoladamente, cai no APPDATA do usuário (nunca grava em utils/).
    """
    import builtins
    base = getattr(builtins, "APP_USER_DATA_DIR", "")
    if not base:
        appdata = os.environ.get("APPDATA") or os.path.expanduser("~")
        base = os.path.join(appdata, "WeatherWallpaper")
    return os.path.join(base, "config.json")


def _bundled_config_path() -> str:
    """config.json empacotado dentro do .exe (somente leitura)"""
    import builtins
    rp = getattr(builtins, "APP_RESOURCE_PATH", lambda x: x)
    return rp("config.json")


class ConfigManager:
    def __init__(self):
        self._data = {}
        self._save_lock = threading.Lock()
        self._save_path = _user_config_path()
        self.load()
        # Auto-scan: assume fotos novas copiadas p/ images/<cond>/<periodo>
        try:
            rep = self.sync_auto_images()
            logger.info(f"[Config] imagens: {rep['auto']} auto + {rep['manual']} manual, "
                        f"{rep['missing']} faltantes de {rep['total']}.")
        except Exception as e:
            logger.warning(f"[Config] sync_auto_images falhou: {e}")

    def _merge(self, loaded) -> dict:
        """Mescla um JSON carregado com os defaults, validando os tipos."""
        if not isinstance(loaded, dict):
            raise ValueError("config.json deve conter um objeto JSON")
        data = {**DEFAULT_CONFIG, **loaded}
        # Sanitiza tipos: um config editado à mão não pode derrubar o app.
        for key in ("latitude", "longitude"):
            try:
                data[key] = float(data[key])
            except (TypeError, ValueError):
                data[key] = DEFAULT_CONFIG[key]
        try:
            data["update_interval_minutes"] = max(1, int(data["update_interval_minutes"]))
        except (TypeError, ValueError):
            data["update_interval_minutes"] = DEFAULT_CONFIG["update_interval_minutes"]
        for key in ("auto_mode", "auto_detect_location", "start_with_windows"):
            data[key] = bool(data[key])
        if not isinstance(data.get("last_image_dir"), str):
            data["last_image_dir"] = ""
        raw_map = loaded.get("wallpaper_map")
        data["wallpaper_map"] = {**_build_default_map()}
        if isinstance(raw_map, dict):
            valid = {f"{c}_{p}" for c in CONDITIONS for p in PERIODS}
            data["wallpaper_map"].update(
                {k: v for k, v in raw_map.items()
                 if k in valid and isinstance(v, str)}
            )
        return data

    def load(self):
        # 1. Tenta carregar do %APPDATA% (config do usuário)
        if os.path.exists(self._save_path):
            try:
                with open(self._save_path, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                self._data = self._merge(loaded)
                logger.info(f"Config carregado de {self._save_path}")
                return
            except Exception as e:
                logger.warning(f"Erro ao ler config do usuário: {e}")

        # 2. Tenta carregar o config padrão empacotado no .exe
        bundled = _bundled_config_path()
        if os.path.exists(bundled):
            try:
                with open(bundled, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                self._data = self._merge(loaded)
                logger.info(f"Config padrão carregado de {bundled}")
                self.save()  # copia para %APPDATA% para edições futuras
                return
            except Exception as e:
                logger.warning(f"Erro ao ler config empacotado: {e}")

        # 3. Fallback total: usa defaults hardcoded
        self._data = {**DEFAULT_CONFIG, "wallpaper_map": _build_default_map()}
        logger.info("Usando configuração padrão hardcoded.")
        self.save()

    def save(self):
        """
        Grava de forma atômica (arquivo .tmp + os.replace): uma queda de
        energia no meio da escrita não corrompe o config.json do usuário.
        """
        tmp_path = self._save_path + ".tmp"
        # Scheduler e UI podem salvar ao mesmo tempo — serializa a escrita.
        with self._save_lock:
            try:
                os.makedirs(os.path.dirname(self._save_path), exist_ok=True)
                with open(tmp_path, "w", encoding="utf-8") as f:
                    json.dump(self._data, f, indent=2, ensure_ascii=False)
                    f.flush()
                    os.fsync(f.fileno())
                os.replace(tmp_path, self._save_path)
            except Exception as e:
                logger.error(f"Erro ao salvar config: {e}")
                if os.path.exists(tmp_path):
                    try:
                        os.remove(tmp_path)
                    except OSError:
                        pass

    def get(self, key, default=None):
        return self._data.get(key, default)

    def set(self, key, value):
        self._data[key] = value
        self.save()

    def get_wallpaper_map(self) -> dict:
        return self._data.get("wallpaper_map", {})

    def set_wallpaper_key(self, key: str, path: str):
        self._data["wallpaper_map"][key] = path
        self.save()

    def set_wallpaper_map(self, mapping: dict) -> None:
        """Atualiza vários slots de uma vez (um único save)."""
        if not mapping:
            return
        self._data.setdefault("wallpaper_map", {}).update(mapping)
        self.save()

    def sync_auto_images(self) -> dict:
        """
        Preenche o wallpaper_map com as fotos encontradas por convenção
        images/<condition>/<period>.<ext> — SEM sobrescrever overrides manuais.

        Regra por slot:
          - se o valor atual está vazio / arquivo não existe / é default antigo
            'assets/...' inexistente → assume o auto (se houver)
          - se o valor atual existe e é diferente do auto → mantém (manual)
        Retorna o coverage_report do image_store.
        """
        try:
            from utils.image_store import scan_all, resolve_existing_path, storable_path
        except ImportError:
            from image_store import scan_all, resolve_existing_path, storable_path  # fallback

        wallpaper_map = self._data.get("wallpaper_map", {})
        scanned = scan_all(wallpaper_map)

        changed = 0
        for key, info in scanned.items():
            if info["source"] == "auto" and info["path"]:
                current = (wallpaper_map.get(key) or "").strip()
                current_abs = resolve_existing_path(current)
                # normaliza p/ comparação (aceita paths relativos portáteis)
                same = bool(current_abs) and os.path.abspath(current_abs) == os.path.abspath(info["path"])
                if not same:
                    # só sobrescreve se atual for vazio / inexistente / default
                    # legado / temp obsoleta de bundle antigo (_MEI...)
                    upper = current.upper()
                    if (not current
                            or "_MEI" in upper
                            or not current_abs
                            or current.replace("\\", "/").startswith("assets/")):
                        # guarda relativo quando possível → transferível entre PCs
                        wallpaper_map[key] = storable_path(info["path"])
                        changed += 1
        self._data["wallpaper_map"] = wallpaper_map
        if changed:
            self.save()
            logger.info(f"[Config] sync_auto_images: {changed} slots atualizados do disco.")
        try:
            from utils.image_store import coverage_report
        except ImportError:
            from image_store import coverage_report
        return coverage_report(wallpaper_map)

    @property
    def latitude(self):
        return self._data.get("latitude", -7.952)

    @latitude.setter
    def latitude(self, v):
        self._data["latitude"] = v; self.save()

    @property
    def longitude(self):
        return self._data.get("longitude", -37.172)

    @longitude.setter
    def longitude(self, v):
        self._data["longitude"] = v; self.save()

    @property
    def update_interval_minutes(self):
        return self._data.get("update_interval_minutes", 10)

    @update_interval_minutes.setter
    def update_interval_minutes(self, v):
        self._data["update_interval_minutes"] = v; self.save()

    @property
    def auto_mode(self):
        return self._data.get("auto_mode", True)

    @auto_mode.setter
    def auto_mode(self, v):
        self._data["auto_mode"] = v; self.save()

    @property
    def start_with_windows(self):
        return self._data.get("start_with_windows", False)

    @start_with_windows.setter
    def start_with_windows(self, v):
        self._data["start_with_windows"] = v; self.save()

    @property
    def last_image_dir(self) -> str:
        """Última pasta usada em «📂 Escolher» (persistida entre sessões)."""
        return (self._data.get("last_image_dir") or "").strip()

    @last_image_dir.setter
    def last_image_dir(self, value):
        value = (value or "").strip()
        if value and value != self._data.get("last_image_dir"):
            self._data["last_image_dir"] = value
            self.save()

    @property
    def auto_detect_location(self):
        return self._data.get("auto_detect_location", True)

    @auto_detect_location.setter
    def auto_detect_location(self, v):
        self._data["auto_detect_location"] = bool(v); self.save()

    def maybe_auto_detect_location(self, force: bool = False) -> bool:
        """
        Detecta (lat, lon) via IP e persiste em %APPDATA%/config.json.

        - Só executa se auto_detect_location=True (ou force=True).
        - Retorna True se as coordenadas foram atualizadas e salvas.
        - Nunca apaga coordenadas válidas em caso de falha de rede.
        """
        if not force and not self._data.get("auto_detect_location", True):
            logger.info("[Config] auto-detect de localização desativado — mantendo "
                        f"({self.latitude}, {self.longitude}).")
            return False
        try:
            try:
                from utils.location_helper import get_location_detail
            except ImportError:
                from location_helper import get_location_detail  # fallback
            detail = get_location_detail()
        except Exception as e:
            logger.warning(f"[Config] auto-detect falhou: {e}")
            return False
        if not detail:
            logger.warning("[Config] auto-detect sem resposta — mantendo coordenadas atuais.")
            return False
        lat, lon = detail["latitude"], detail["longitude"]
        city = detail.get("city", "")
        dist = detail.get("distance_km", 0.0)
        # Evita regravação desnecessária (tolerância ~100m)
        try:
            if (abs(float(lat) - float(self.latitude)) < 0.001
                    and abs(float(lon) - float(self.longitude)) < 0.001):
                logger.info(f"[Config] localização inalterada ({lat}, {lon}) — nada a salvar.")
                return False
        except Exception:
            pass
        self._data["latitude"] = float(lat)
        self._data["longitude"] = float(lon)
        self.save()
        tag = f" ({city} a {dist} km do IP)" if detail.get("snapped") else (f" ({city})" if city else "")
        logger.info(f"[Config] localização auto-detectada e persistida: ({lat}, {lon}){tag}")
        return True
