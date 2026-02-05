"""
Generic JSON/YAML configuration loader.
"""
import json
from pathlib import Path
from typing import Any, Optional, Union
import logging

logger = logging.getLogger(__name__)

# Default config directory
CONFIG_DIR = Path(__file__).parent.parent.parent.parent / "config"
CONFIG_DIR.mkdir(parents=True, exist_ok=True)


def load_json(path: Union[str, Path], default: Optional[Any] = None) -> Any:
    """
    Load JSON file with fallback to default.
    
    Args:
        path: Path to JSON file
        default: Default value if file doesn't exist or is invalid
    
    Returns:
        Parsed JSON or default value
    """
    path = Path(path)
    
    if not path.exists():
        logger.debug(f"Config file not found: {path}")
        return default if default is not None else {}
    
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except json.JSONDecodeError as e:
        logger.warning(f"Invalid JSON in {path}: {e}")
        return default if default is not None else {}
    except Exception as e:
        logger.error(f"Error loading {path}: {e}")
        return default if default is not None else {}


def save_json(path: Union[str, Path], data: Any, indent: int = 2) -> bool:
    """
    Save data to JSON file.
    
    Args:
        path: Path to save to
        data: Data to serialize
        indent: JSON indentation
    
    Returns:
        True if successful
    """
    path = Path(path)
    
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=indent, default=str)
        logger.debug(f"Saved config to {path}")
        return True
    except Exception as e:
        logger.error(f"Error saving {path}: {e}")
        return False


def get_config_path(filename: str) -> Path:
    """Get full path to a config file."""
    return CONFIG_DIR / filename
