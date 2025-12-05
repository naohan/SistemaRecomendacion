"""
Cargador de Tokens desde Variables de Entorno
==============================================
Carga tokens desde variables de entorno o archivo .env
"""

import os
from dotenv import load_dotenv

def load_environment_tokens():
    """
    Carga tokens desde archivo .env si existe, o desde variables de entorno.
    """
    # Intentar cargar desde .env
    env_file = ".env"
    if os.path.exists(env_file):
        try:
            # Intentar cargar con encoding UTF-8
            load_dotenv(env_file, encoding='utf-8')
            print(f"[OK] Tokens cargados desde {env_file}")
        except UnicodeDecodeError:
            print(f"[ADVERTENCIA] Error de encoding en {env_file}")
            print("  Intentando con encoding alternativo...")
            try:
                # Intentar con encoding latin-1 o cp1252 (Windows)
                load_dotenv(env_file, encoding='latin-1')
                print(f"[OK] Tokens cargados desde {env_file} (encoding alternativo)")
            except Exception as e:
                print(f"[ERROR] No se pudo cargar {env_file}: {e}")
                print("  Usando variables de entorno del sistema")
        except Exception as e:
            print(f"[ERROR] Error cargando {env_file}: {e}")
            print("  Usando variables de entorno del sistema")
    else:
        print("[ADVERTENCIA] Archivo .env no encontrado, usando variables de entorno del sistema")
    
    # Verificar tokens críticos
    tokens_status = {
        "OPENWEATHER_API_KEY": os.getenv("OPENWEATHER_API_KEY"),
        "TWITTER_ACCESS_TOKEN": os.getenv("TWITTER_ACCESS_TOKEN"),
        "TWITTER_ACCESS_SECRET": os.getenv("TWITTER_ACCESS_SECRET"),
        "EVENTBRITE_API_KEY": os.getenv("EVENTBRITE_API_KEY"),
        "EVENTBRITE_PRIVATE_TOKEN": os.getenv("EVENTBRITE_PRIVATE_TOKEN")
    }
    
    print("\nEstado de tokens:")
    for key, value in tokens_status.items():
        if value:
            print(f"  [OK] {key}: Configurado")
        else:
            print(f"  [FALTA] {key}: No configurado")
    
    return tokens_status

if __name__ == "__main__":
    load_environment_tokens()

