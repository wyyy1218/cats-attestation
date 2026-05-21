import yaml
from pathlib import Path

CONFIG_PATH = Path(__file__).with_name("config.yaml")


def load_config():
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def main():
    cfg = load_config()
    print("Trusted Demo App")
    print(f"mode={cfg.get('mode')}")
    print(f"allowed_user={cfg.get('allowed_user')}")
    print(f"security_level={cfg.get('security_level')}")
    print(f"debug={cfg.get('debug')}")


if __name__ == "__main__":
    main()
