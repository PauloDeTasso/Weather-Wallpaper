"""
Weather API — Open-Meteo
Sem API key. Gratuito. Retry automático.
"""

import requests
import logging
import time

logger = logging.getLogger(__name__)

BASE_URL     = "https://api.open-meteo.com/v1/forecast"
MAX_RETRIES  = 3
RETRY_DELAY  = 5  # segundos


def fetch_weather(latitude: float, longitude: float) -> dict | None:
    """
    Consulta a API Open-Meteo e retorna os dados de clima atual.
    Retorna None em caso de falha total (todos os retries esgotados).
    """
    params = {
        "latitude":        latitude,
        "longitude":       longitude,
        # Substitui o legado current_weather=true: inclui camadas de nuvem
        # (low/mid/high) para distinguir cirrus alto (céu parece limpo)
        # de nuvens baixas reais.
        "current":         ",".join([
            "temperature_2m", "relative_humidity_2m", "apparent_temperature",
            "is_day", "precipitation", "weather_code",
            "cloud_cover", "cloud_cover_low", "cloud_cover_mid",
            "cloud_cover_high", "wind_speed_10m", "wind_direction_10m",
        ]),
        "timezone":        "auto",
    }

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            logger.info(f"[API] Tentativa {attempt}/{MAX_RETRIES}  lat={latitude}  lon={longitude}")
            resp = requests.get(
                BASE_URL, params=params, timeout=10,
                headers={"User-Agent": "WeatherWallpaper/1.0"},
            )
            resp.raise_for_status()
            data = resp.json()

            cur = data.get("current", {})
            if not cur and "current_weather" in data:
                # Fallback legado (sem camadas de nuvem)
                cw = data.get("current_weather", {})
                if not cw:
                    logger.warning("[API] Resposta sem 'current_weather'.")
                    return None
                result = {
                    "weathercode":  int(cw.get("weathercode", 0)),
                    "is_day":       int(cw.get("is_day", 1)),
                    "temperature":  float(cw.get("temperature", 20.0)),
                    "windspeed":    float(cw.get("windspeed", 0.0)),
                    "winddirection":float(cw.get("winddirection", 0)),
                    "time":         cw.get("time", ""),
                    # Campos ausentes no formato legado ficam como None;
                    # o mapper usa fallback heurístico para a sensação térmica.
                    "apparent_temperature": None,
                    "humidity":     None,
                    "precipitation": None,
                }
                logger.info(f"[API] OK (legado) → {result}")
                return result

            if not cur:
                logger.warning("[API] Resposta sem 'current'.")
                return None

            result = {
                "weathercode":  int(cur.get("weather_code", 0)),
                "is_day":       int(cur.get("is_day", 1)),
                "temperature":  float(cur.get("temperature_2m", 20.0)),
                "windspeed":    float(cur.get("wind_speed_10m", 0.0)),
                "winddirection":float(cur.get("wind_direction_10m", 0)),
                "time":         cur.get("time", ""),
                "apparent_temperature": float(
                    cur.get("apparent_temperature", cur.get("temperature_2m", 20.0))
                ),
                "humidity":     float(cur.get("relative_humidity_2m", 0.0)),
                "precipitation":float(cur.get("precipitation", 0.0)),
                "cloud_cover":  float(cur.get("cloud_cover", 0.0)),
                "cloud_low":    float(cur.get("cloud_cover_low", 0.0)),
                "cloud_mid":    float(cur.get("cloud_cover_mid", 0.0)),
                "cloud_high":   float(cur.get("cloud_cover_high", 0.0)),
            }
            logger.info(f"[API] OK → {result}")
            return result

        except requests.exceptions.ConnectionError:
            logger.warning(f"[API] Erro de conexão (tentativa {attempt}).")
        except requests.exceptions.Timeout:
            logger.warning(f"[API] Timeout (tentativa {attempt}).")
        except requests.exceptions.HTTPError as e:
            status = getattr(e.response, "status_code", None)
            logger.error(f"[API] HTTP error ({status}): {e}")
            # 5xx / 429 são transitórios → tenta de novo.
            # 4xx (exceto 429) indica requisição inválida → não adianta repetir.
            if status is not None and 400 <= status < 500 and status != 429:
                return None
        except Exception as e:
            logger.error(f"[API] Erro inesperado: {e}")
            return None

        if attempt < MAX_RETRIES:
            logger.info(f"[API] Aguardando {RETRY_DELAY}s antes de nova tentativa...")
            time.sleep(RETRY_DELAY)

    logger.error("[API] Todas as tentativas falharam.")
    return None
