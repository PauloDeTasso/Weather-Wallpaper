"""
Scheduler - Loop de atualização em background
"""

import threading
import time
import logging
from typing import Callable

logger = logging.getLogger(__name__)


class Scheduler:
    def __init__(self, config):
        self.config = config
        self._thread: threading.Thread | None = None
        self._stop_event = threading.Event()
        self._running = False
        self._callbacks: list[Callable] = []
        self._update_lock = threading.Lock()  # evita updates simultâneos

        self.last_weather: dict | None = None
        self.last_weather_data: dict | None = None  # formatted card data
        self.last_key: str | None = None
        self.last_image: str | None = None
        self.last_source: str = ""  # 'auto' | 'manual' | 'fallback:...' | ''
        self.last_error: str | None = None
        self.last_update_ts: float = 0.0
        self.next_update_ts: float = 0.0  # lido pela UI (contador regressivo)
        self.status: str = "Parado"
        self._prev_condition: str | None = None  # para detectar pós-chuva

    def add_callback(self, fn: Callable):
        self._callbacks.append(fn)

    def _notify(self):
        for fn in self._callbacks:
            try:
                fn()
            except Exception as e:
                logger.warning(f"Callback error: {e}")

    def _run_update(self):
        # Nunca roda duas buscas ao mesmo tempo (loop + "Atualizar Agora").
        if not self._update_lock.acquire(blocking=False):
            logger.info("Atualização já em andamento — chamada concorrente ignorada.")
            return
        try:
            self._do_update()
        finally:
            self._update_lock.release()

    def _do_update(self):
        from core.weather_api import fetch_weather
        from core.weather_mapper import get_weather_card_data, get_condition_key
        from core.wallpaper_controller import set_wallpaper

        lat = self.config.latitude
        lon = self.config.longitude

        self.status = "🔄 Buscando dados do clima..."
        self._notify()

        weather = fetch_weather(lat, lon)

        if weather is None:
            self.last_error = "Falha ao buscar clima. Usando último wallpaper (cache)."
            self.status = "❌ Erro na API — usando cache"
            logger.warning(self.last_error)
            self._notify()
            return

        self.last_weather = weather
        self.last_error = None
        self.last_update_ts = time.time()

        # Detect post_rain: if previous condition was rain/storm and now is clear/partly
        current_cond = get_condition_key(weather)
        if self._prev_condition in ("rain", "storm") and current_cond in ("clear", "partly_cloudy"):
            weather["_override_condition"] = "post_rain"
            logger.info("Condição pós-chuva detectada.")
        self._prev_condition = current_cond

        # Dados formatados para a UI (já respeitam o override de pós-chuva).
        card = get_weather_card_data(weather)
        self.last_weather_data = card
        key = card["wallpaper_key"]
        self.last_key = key

        import os as _os
        from utils.image_store import resolve_image

        wallpaper_map = self.config.get_wallpaper_map()
        image_path, source = resolve_image(key, wallpaper_map.get(key, ""))
        used_key = key

        # Fallback chain: tenta outros slots (auto ou manual) até achar arquivo real
        if not image_path:
            fallback_keys = self._fallback_chain(key, wallpaper_map)
            for fb in fallback_keys:
                fp, fs = resolve_image(fb, wallpaper_map.get(fb, ""))
                if fp and _os.path.isfile(fp):
                    image_path = fp
                    source = f"fallback:{fb}"
                    used_key = fb
                    logger.warning(f"Fallback: '{key}' → '{fb}' ({fs})")
                    break

        if image_path and _os.path.isfile(image_path):
            self.last_image = image_path
            self.last_source = source
            self.last_key = used_key if source.startswith("fallback:") else key
            self.config.set("last_wallpaper", image_path)
            self.config.set("last_weather", weather)
            set_wallpaper(image_path)
            tag = "AUTO" if source == "auto" else ("MANUAL" if source == "manual" else source.upper())
            self.status = f"✅ Ativo [{tag}]"
        else:
            self.status = "⚠️ Nenhuma imagem mapeada para esta condição"
            logger.warning(f"No valid image for key: {key}")

        self._notify()

    def _fallback_chain(self, key: str, wallpaper_map: dict) -> list[str]:
        """Gera lista de chaves alternativas para fallback."""
        parts = key.rsplit("_", 1)
        if len(parts) != 2:
            return ["clear_morning"]
        cond, period = parts

        # period fallback order
        period_order = ["morning", "afternoon", "night", "dawn", "dusk", "midnight"]
        chain = []
        for p in period_order:
            if p != period:
                chain.append(f"{cond}_{p}")

        # condition fallback
        cond_fallbacks = {
            "storm": "rain", "post_rain": "clear", "fog": "cloudy",
            "snow": "cloudy", "windy": "clear", "hot": "clear", "cold": "clear"
        }
        if cond in cond_fallbacks:
            fb_cond = cond_fallbacks[cond]
            chain.append(f"{fb_cond}_{period}")
            for p in period_order:
                chain.append(f"{fb_cond}_{p}")

        chain.append("clear_morning")
        return chain

    def _loop(self):
        self._running = True
        logger.info("Scheduler iniciado.")
        while not self._stop_event.is_set():
            try:
                interval = max(1, int(self.config.update_interval_minutes)) * 60
                self.next_update_ts = time.time() + interval
                if self.config.auto_mode:
                    self._run_update()
                for _ in range(interval):
                    if self._stop_event.is_set():
                        break
                    time.sleep(1)
            except Exception as e:
                logger.error(f"Erro no loop: {e}")
                time.sleep(30)
        self._running = False
        self.next_update_ts = 0.0
        self.status = "⏹ Parado"
        self._notify()

    def start(self):
        """
        Inicia o loop. Se uma parada anterior ainda estiver terminando,
        aguarda a thread antiga sair antes de criar outra (evita 2 loops).
        """
        if self._thread and self._thread.is_alive():
            if not self._stop_event.is_set():
                return  # já está rodando
            self._thread.join(timeout=3)
            if self._thread.is_alive():
                logger.warning("Thread anterior ainda ativa — start() ignorado.")
                return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._loop, daemon=True, name="WeatherScheduler")
        self._thread.start()

    def stop(self):
        self._stop_event.set()
        self.status = "⏹ Parando..."
        self._notify()

    def update_now(self):
        t = threading.Thread(target=self._run_update, daemon=True, name="WeatherUpdate")
        t.start()

    @property
    def is_running(self):
        return self._running
